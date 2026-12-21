"""Schema-grounded extraction. Neither extraction path accepts candidate SQL."""

import re
import json
import httpx
from pydantic import BaseModel
from app.config import settings


class Filter(BaseModel):
    column: str
    operator: str
    value: str
    fragment: str
    inferred: bool = False


class IntentContract(BaseModel):
    question: str
    entities: list[str] = []
    tables: list[str] = []
    attributes: list[str] = []
    metric: str | None = None
    aggregation: str | None = None
    filters: list[Filter] = []
    grouping: list[str] = []
    sort: str | None = None
    direction: str | None = None
    ranking: str | None = None
    limit: int | None = None
    distinct: bool = False
    joins: list[tuple[str, str]] = []
    shape: str = "rows"
    ambiguities: list[str] = []
    unresolved: list[str] = []
    evidence: dict[str, str] = {}
    inferred: list[str] = []
    method: str = "offline"
    complete: bool = False


# Synonyms only apply if the target exists on a resolved table.
ALIASES = {
    "attendance_percentage": ["attendance"],
    "avg_pass_pct": ["pass percentage"],
    "tutor_name": ["tutor"],
    "price": ["expensive", "cheapest"],
    "cgpa": ["gpa"],
    "dept_name": ["department"],
    "total_amount": ["amount"],
}
OPS = {
    "at least": ">=",
    "at most": "<=",
    "no more than": "<=",
    "greater than": ">",
    "more than": ">",
    "above": ">",
    "over": ">",
    "below": "<",
    "less than": "<",
    "under": "<",
    "before": "<",
    "after": ">",
    "since": ">=",
    "equals": "=",
    "is": "=",
    **{k: k for k in (">=", "<=", "!=", ">", "<", "=")},
}


def catalog(schema):
    return {t["name"].lower(): {c["name"]: c for c in t["columns"]} for t in schema["tables"]}


def near_word(left, right):
    """Accept one edit or adjacent transposition in longer words."""
    left, right = left.casefold(), right.casefold()
    if left == right:
        return True
    if min(len(left), len(right)) < 4 or abs(len(left) - len(right)) > 1:
        return False
    if len(left) < len(right):
        left, right = right, left
    index = next((i for i, pair in enumerate(zip(left, right)) if pair[0] != pair[1]), len(right))
    if len(left) != len(right):
        return left[index + 1:] == right[index:]
    return (left[index + 1:] == right[index + 1:] or
            (left[index:index + 2][::-1] == right[index:index + 2] and left[index + 2:] == right[index + 2:]))


def category_key(column, value):
    key = value.strip().casefold()
    label = column.lower().replace("_", "").replace(" ", "")
    if label in ("bloodgroup", "bloodtype", "rhgroup"):
        group = re.fullmatch(r"(ab|a|b|o)\s*(positive|negative|[+-]\s*(?:ve)?)", key)
        if group:
            return group[1] + ("+" if group[2].startswith(("+", "p")) else "-")
    if label in ("gender", "sex"):
        return {"female": "f", "male": "m"}.get(key, key)
    return key


def category_values(schema, table, column, requested):
    from app.core.database_manager import db_manager
    from sqlglot import exp

    field = exp.column(column, quoted=True)
    source = exp.Table(this=exp.to_identifier(table["name"], quoted=True))
    query = exp.select(field).distinct().from_(source).where(field.is_(exp.Null()).not_())
    values = db_manager.execute_query(schema["database_id"], query.sql(dialect="sqlite"))["rows"]
    if len(values) >= settings.max_query_rows:
        return None
    categories = {}
    for row in values:
        value = str(row[column])
        categories.setdefault(category_key(column, value), []).append(value)
    key = category_key(column, requested)
    if key in categories:
        return sorted(categories[key])
    if column.lower().replace("_", "") in ("bloodgroup", "bloodtype", "gender", "sex"):
        return []
    similar = [k for k in categories if near_word(k, key)]
    return sorted(categories[similar[0]]) if len(similar) == 1 else []


def csv_filter_contract(question, schema):
    """Bind complete equality requests on a single uploaded table, or ask for clarification."""
    if not schema.get("database_id", "").startswith("csv_") or len(schema["tables"]) != 1:
        return None
    table = schema["tables"][0]
    name = table["name"].lower()
    text = question.strip().rstrip("?.").strip()
    columns = {col["name"]: col for col in table["columns"]}
    contract = IntentContract(question=question, tables=[name], entities=[name])

    def clarify():
        contract.ambiguities.append("Please specify the CSV column and exact value, for example 'Show rows where Status is Active'.")
        return contract

    def resolve_label(label):
        key = re.sub(r"[ _]+", " ", label.strip().casefold())
        labels = {re.sub(r"[ _]+", " ", col.casefold()): col for col in columns}
        if key in labels:
            return labels[key]
        for synonyms in ({"gender", "sex"}, {"blood group", "blood type", "bloodgroup"},
                         {"roll no", "roll number"}, {"department", "dept"}):
            if key in synonyms:
                choices = synonyms.intersection(labels)
                return labels[next(iter(choices))] if len(choices) == 1 else None
        choices = [col for title, col in labels.items() if near_word(title, key)]
        return choices[0] if len(choices) == 1 else None

    def bind_part(part):
        part = re.sub(r"^(?:in\s+)?(?:the\s+)?(?:column\s+)?", "", part, flags=re.I)
        tokens = part.split()
        for boundary in range(len(tokens)-1, 0, -1):
            column = resolve_label(" ".join(tokens[:boundary]))
            if column:
                rest = " ".join(tokens[boundary:])
                rest = re.sub(r"^(?:column\s+)?(?:(?:is|equals|=)\s+)?", "", rest, flags=re.I)
                return column + " " + rest
        return part

    if re.match(r"^(among|of|within)\s+(them|those|these)\b", text, re.I):
        return clarify()
    text = re.sub(r"^(?:please\s+)?(?:show me|give me|only|just)\s+", "show ", text, flags=re.I)
    text = re.sub(r"\s+are there$", "", text, flags=re.I)
    ordering = re.search(r"(?:^|\s+)(?:sort(?:ed)?|order(?:ed)?)\s+by\s+(.+?)(?:\s+(asc(?:ending)?|desc(?:ending)?))?$", text, re.I)
    if ordering:
        column = resolve_label(ordering[1])
        if not column:
            return clarify()
        contract.sort = name + "." + column
        contract.direction = "DESC" if (ordering[2] or "").lower().startswith("desc") else "ASC"
        text = text[:ordering.start()] or "show rows"
    grouping = re.search(r"(?:^|\s+)(?:group(?:ed)?\s+by|per|by)\s+(.+)$", text, re.I)
    if grouping:
        column = resolve_label(grouping[1])
        if not column:
            return clarify()
        contract.grouping = [name + "." + column]
        contract.aggregation = "COUNT"
        contract.shape = "groups"
        text = text[:grouping.start()] or "count rows"
        if contract.sort and contract.sort not in contract.grouping:
            return clarify()
    # A bare field and value can also follow an operation, e.g. "count status open".
    prefix = re.match(r"^(how many|count|show|display|list|find|get)\s+(.+)$", text, re.I)
    if prefix and (resolve_label(prefix[2].split()[0]) or bind_part(prefix[2]) != prefix[2]):
        if not re.search(r"\b(?:who|where|have|has|with|from|having)\b", prefix[2], re.I):
            text = prefix[1] + " rows where " + prefix[2]
    if not re.match(r"^(?:how many|count|show|display|list|find|get|average|maximum|minimum|sum of)\b", text, re.I):
        if re.match(r"^(?:male|female)\b", text, re.I):
            text = "show " + text
        elif bind_part(text) != text or resolve_label(text.split(" ")[0]):
            text = "show rows where " + text
    explicit = contract.sort or contract.grouping or re.search(r"\b(with|where|whose|having|have|has|who|from|is|equals|only|male|female|filter|in)\b|[=<>]", text, re.I)
    words = text.split()
    vocabulary = {"show", "list", "count", "students", "records", "female", "male", "where", "with", "having", "many", "display"}
    for index, word in enumerate(words[:4]):
        if word.lower() in {"with", "where", "from", "have", "has", "having", "whose", "in"}:
            break
        if word.lower() not in vocabulary:
            options = [v for v in vocabulary if near_word(word, v)]
            if len(options) == 1:
                words[index] = options[0]
    text = " ".join(words)
    plain = re.fullmatch(r"(?:show|find|get|display|list|how many|count)\s+(?:(?:the|all)\s+)?\w+(?: are there)?", text, re.I)
    if plain and not explicit and words[0].lower() not in ("female", "male"):
        return None
    if not explicit and not re.search(r"\bblood[ _]*group\b", text, re.I):
        if len(words) == 1:
            return None
    if re.fullmatch(r"(average|maximum|minimum|sum of) \w+ (in|from|of) " + re.escape(name), text, re.I):
        return None
    match = re.fullmatch(
        r"(show|list|find|get|display|how many|count)\s+(?:(?:all|the)\s+)?"
        r"(?:(female|male)\s+)?([\w]+)(?:\s+(?:who\s+)?(?:have|has|with|where|whose|from|in|having)\s+(.+))?",
        text, re.I)
    if not match:
        return clarify()
    verb, gender, entity, conditions = match.groups()
    if entity.lower() not in {name, "students", "student", "records", "rows", "people", "employees", "customers", "products", "items", "orders", "users", "staff", "patients"}:
        return clarify()
    if verb.lower() in ("how many", "count"):
        contract.aggregation = "COUNT"
        contract.shape = "groups" if contract.grouping else "scalar"
    parts = re.split(r"\s+and\s+", conditions, flags=re.I) if conditions else []
    if gender:
        parts.insert(0, "gender " + gender)
    if not parts and not (contract.sort or contract.grouping):
        return clarify()
    for part in parts:
        original_part = part
        part = bind_part(part)
        part = re.sub(r"^bloodgroup\b", "blood group", part, flags=re.I) if "blood_group" in columns else part
        matches = []
        for column in columns:
            pattern = r"[ _]+".join(map(re.escape, re.split(r"[ _]+", column)))
            found = re.fullmatch(pattern + r"(?:\s*=\s*|\s+(?:(?:is|equals)\s+)?)(.+)", part, re.I)
            if found:
                matches.append((column, found[1]))
        if not matches:
            tokens = re.split(r"[ _]+", part)
            for column in columns:
                labels = re.split(r"[ _]+", column)
                size = len(labels)
                if len(tokens) > size and all(near_word(a, b) for a, b in zip(labels, tokens)):
                    rest = " ".join(tokens[size:])
                    matches.append((column, re.sub(r"^(?:is|equals|=)\s+", "", rest, flags=re.I)))
        if len(matches) != 1:
            return clarify()
        column, value = matches[0]
        comparison = re.fullmatch(r"(above|below|at least|at most|greater than|less than)\s+(-?\d+(?:\.\d+)?)", value, re.I)
        if comparison and columns[column]["type"].upper() in ("INTEGER", "REAL"):
            contract.filters.append(Filter(column=name + "." + column, operator=OPS[comparison[1].lower()],
                                           value=comparison[2], fragment=part))
            continue
        if not re.fullmatch(r"[\w +.-]+|'[\w +.-]+'|\"[\w +.-]+\"", value):
            return clarify()
        value = value.strip("'\"")
        operator = "="
        if columns[column]["type"].upper() == "TEXT":
            values = category_values(schema, table, column, value)
            if values is None:
                return clarify()
            if len(values) > 1:
                operator = "IN"
                value = json.dumps(values)
            elif values:
                value = values[0]
            elif " " in value or category_key(column, value) != value.casefold():
                return clarify()
        elif not re.fullmatch(r"-?\d+(?:\.\d+)?", value):
            return clarify()
        key = name + "." + column
        if any(f.column == key for f in contract.filters):
            return clarify()
        fragment = gender if gender and original_part == "gender " + gender else original_part
        contract.filters.append(Filter(column=key, operator=operator, value=value, fragment=fragment))
        contract.evidence[key] = part
    contract.complete = True
    return contract


def extract_contract(question, schema, hints=None):
    csv_contract = csv_filter_contract(question, schema)
    if csv_contract is not None:
        return csv_contract
    db = catalog(schema)
    c = IntentContract(question=question)
    q = question.lower().replace("_", " ")

    def find(pattern):
        return re.search(r"\b(?:" + pattern + r")\b", q)

    def record(key, value, fragment, inferred=False):
        setattr(c, key, value)
        c.evidence[key] = fragment
        if inferred:
            c.inferred.append(key)

    def add(table, fragment, inferred=False):
        if table not in c.tables:
            c.tables.append(table)
            c.evidence[table] = fragment
            if inferred:
                c.inferred.append(table)
            else:
                c.entities.append(table)

    for t in db:
        label = t.lower().replace("_", " ")
        singular = (
            label[:-3] + "y" if label.endswith("ies") else label.removesuffix("s")
        )
        match = find(re.escape(label) + "|" + re.escape(singular))
        if match:
            if (
                t == "orders"
                and (find("alphabetical order|order by") or ("order_items" in db and find("order items") and len(re.findall(r"\border\b",q)) == 1))
                and not find("orders")
            ):
                continue
            if t == "faculty" and find("section"):
                continue
            add(t, match.group())
    if (
        "attendance" in c.tables
        and find("who")
        and "students" in db
        and "student_id" in db["attendance"]
        and "name" in db["students"]
    ):
        add("students", "who", True)
    if not c.tables and len(db) == 1:
        add(next(iter(db)), "Only table in schema", True)
    if not c.tables:
        hits = [
            t for t in db if any(find(re.escape(k.replace("_", " "))) for k in db[t])
        ]
        if len(hits) == 1:
            add(hits[0], "Unique column match", True)
    if not c.tables:
        c.unresolved.append("Which table or entity should be used?")
    if hints:
        for fragment, ref in hints.items():
            if re.search(r"\b" + re.escape(fragment.lower()) + r"\b", q) and ref in [
                f"{t}.{k}" for t in c.tables for k in db[t]
            ]:
                c.evidence[ref] = fragment
                c.attributes.append(ref)
                c.inferred.append(ref)
                c.method = "offline+ollama"
    for t in c.tables:
        for k, meta in db[t].items():
            ref = f"{t}.{k}"
            fk = meta.get("foreign_key")
            if fk and fk.split(".")[0] in c.tables:
                c.joins.append((ref, fk))
                c.evidence[ref + " join"] = "Declared foreign key to " + fk
                c.inferred.append(ref + " join")
            labels = [k.replace("_", " ")] + ALIASES.get(k, [])
            if k == "name":
                labels += ["names"]
            if k.endswith("_date"):
                labels += ["date"]
            match = find("|".join(map(re.escape, labels)))
            if match and ref not in c.attributes:
                c.attributes.append(ref)
                c.evidence[ref] = match.group()
    if len(c.tables) > 1 and len(c.joins) < len(c.tables) - 1:
        c.unresolved.append("No direct schema relationship for these entities.")
    if find("recent|recently|latest") and not find(r"\d{4}-\d\d-\d\d"):
        c.ambiguities.append("Which time window should be used?")
    if find("revenue") and not any(k.endswith(".revenue") for k in c.attributes):
        c.ambiguities.append(
            "Which amount column and business definition represent revenue?"
        )
    if find("distinct|unique"):
        record("distinct", True, find("distinct|unique").group())
    for fn, pattern in {
        "COUNT": "count|how many|number of",
        "AVG": "average|mean|avg",
        "SUM": "sum|total(?! amount| assets| spent)",
        "MIN": "minimum|min",
        "MAX": "maximum|max",
    }.items():
        m = find(pattern)
        if m:
            if c.aggregation:
                c.unresolved.append("Multiple aggregate functions requested")
            record("aggregation", fn, m.group())
    if (
        not c.aggregation
        and find("total amount|total spent|total assets")
        and not find("show|list|where|above|below|over|under|highest|lowest|top|bottom")
    ):
        record(
            "aggregation",
            "SUM",
            find("total amount|total spent|total assets").group(),
            True,
        )
    for ref in c.attributes:
        label = c.evidence[ref]
        if (
            find(r"(?:per|for each|grouped by|group by)\s+" + re.escape(label))
            or c.aggregation
            and find("by " + re.escape(label))
            and not find(r"(?:order|sort|rank)(?:ed)? by " + re.escape(label))
        ):
            c.grouping.append(ref)
            c.evidence["group:" + ref] = "by/per " + label
    if (
        find("ai department")
        and "departments" in c.tables
        and "dept_name" in db["departments"]
    ):
        c.grouping.append("departments.dept_name")
        c.inferred.append("group:departments.dept_name")
        c.evidence["group:departments.dept_name"] = "AI department"
        c.filters.append(
            Filter(
                column="departments.dept_name",
                operator="LIKE",
                value="Artificial Intelligence%",
                fragment="AI department",
                inferred=True,
            )
        )
    if (
        "sections" in c.tables
        and "section" in db["sections"]
        and (m := find("section [a-z]"))
    ):
        c.filters.append(
            Filter(
                column="sections.section",
                operator="=",
                value=m.group()[-1].upper(),
                fragment=m.group(),
            )
        )
        if (m := find(r"\w+ faculty")) and not any(
            a.endswith("_faculty") for a in c.attributes
        ):
            c.unresolved.append(m.group())
    if year := find(r"in ((?:19|20)\d\d)"):
        dates = [f"{t}.{k}" for t in c.tables for k in db[t] if k.endswith("date")]
        if len(dates) == 1:
            for op, y in ((">=", int(year[1])), ("<", int(year[1]) + 1)):
                c.filters.append(
                    Filter(
                        column=dates[0],
                        operator=op,
                        value=f"{y}-01-01",
                        fragment=year.group(),
                        inferred=True,
                    )
                )
        else:
            c.unresolved.append(year.group())
    op_regex = "|".join(map(re.escape, sorted(OPS, key=len, reverse=True)))
    for m in re.finditer(
        r"(?<!\w)(" + op_regex + r")\s*(-?\d{4}-\d\d-\d\d|-?\d+(?:\.\d+)?)", q
    ):
        prior = [
            (q.rfind(c.evidence[a].lower(), 0, m.start()), a) for a in c.attributes
        ]
        date = "-" in m[2][1:]
        candidates = [f"{t}.{k}" for t in c.tables for k in db[t] if k.endswith("date")]
        ref = (
            candidates[0]
            if date and len(candidates) == 1
            else max(prior)[1] if prior and max(prior)[0] >= 0 else None
        )
        if ref:
            c.filters.append(
                Filter(column=ref, operator=OPS[m[1]], value=m[2], fragment=m.group())
            )
        else:
            c.unresolved.append(m.group())
    if m := find(
        r"(?:between|from) (\d{4}-\d\d-\d\d|\d+(?:\.\d+)?) (?:and|to) (\d{4}-\d\d-\d\d|\d+(?:\.\d+)?)"
    ):
        candidates = (
            [f"{t}.{k}" for t in c.tables for k in db[t] if k.endswith("date")]
            if "-" in m[1]
            else c.attributes
        )
        if len(candidates) == 1:
            for op, value in zip((">=", "<="), m.groups()):
                c.filters.append(
                    Filter(
                        column=candidates[0],
                        operator=op,
                        value=value,
                        fragment=m.group(),
                    )
                )
        else:
            c.unresolved.append(m.group())
    for t in c.tables:
        for k in db[t]:
            label = k.replace("_", " ")
            m = re.search(
                r"\b"
                + re.escape(label)
                + r"\s*(?:is\b|=|equals\b)\s*['\"]?([a-z][\w-]*)",
                q,
            )
            if k == "name" and not m:
                m = re.search(
                    r"\b(?:named|name of|for "
                    + re.escape(t.removesuffix("s"))
                    + r")\s+['\"]?([a-z]+)\b",
                    q,
                )
            if k.endswith("status") and not m:
                m = find(
                    "(pending|completed|cancelled|shipped|delivered|active|inactive|approved|paid|unpaid|open|closed)"
                )
            if m:
                value = question[m.start(1) : m.end(1)]
                if k.endswith("status") and value.islower():
                    samples = {
                        str(r.get(k))
                        for table in schema["tables"]
                        if table["name"] == t
                        for r in table.get("sample_rows", [])
                    }
                    value = next((v for v in samples if v.lower() == value), value)
                if (
                    k == "name"
                    and sum(
                        str(r.get(k, "")).lower() == value.lower()
                        for table in schema["tables"]
                        if table["name"] == t
                        for r in table.get("sample_rows", [])
                    )
                    > 1
                ):
                    c.ambiguities.append(
                        f"Which {value} do you mean? Specify an identifier."
                    )
                c.filters.append(
                    Filter(
                        column=f"{t}.{k}", operator="=", value=value, fragment=m.group()
                    )
                )
    if m := find(r"(?:top|bottom|first|limit(?: to)?|last) (\d+)"):
        record("limit", int(m[1]), m.group())
    rank = find(
        "top|bottom|highest|lowest|most expensive|cheapest|best|worst|descending|ascending|alphabetical|order by|sort by|rank"
    )
    measures = [
        a
        for a in c.attributes
        if a not in c.grouping
        and a.split(".")[1] not in ("name", "section", "status", "dept_name")
        and not a.endswith(("_date", "_id"))
    ]
    if c.aggregation != "COUNT" and measures:
        record("metric", measures[0], c.evidence[measures[0]])
    elif c.aggregation == "COUNT" and c.distinct and c.attributes:
        record("metric", c.attributes[0], c.evidence[c.attributes[0]])
    if len(measures) > 1 and (rank or c.aggregation):
        unfiltered = [a for a in measures if not any(f.column == a for f in c.filters)]
        if len(unfiltered) == 1:
            record("metric", unfiltered[0], c.evidence[unfiltered[0]])
        else:
            c.ambiguities.append(
                "Which of the requested metrics should drive the calculation?"
            )
    if c.aggregation and c.aggregation != "COUNT" and not c.metric:
        c.unresolved.append("Which metric should be aggregated?")
    if find("last") and c.limit:
        c.unresolved.append("Which field defines the last records?")
    if rank:
        record("ranking", rank.group(), rank.group())
        if emphasis := find("highest|lowest|most expensive|cheapest"):
            c.evidence["ranking_modifier"] = emphasis.group()
        key = c.metric
        if find("alphabetical"):
            key = next((f"{t}.name" for t in c.tables if "name" in db[t]), None)
        elif find("sort by|order by|ascending|descending"):
            key = next(
                (
                    ref
                    for ref in c.attributes
                    if find(
                        r"(?:by "
                        + re.escape(c.evidence[ref])
                        + r"|"
                        + re.escape(c.evidence[ref])
                        + r" (?:ascending|descending))"
                    )
                ),
                key,
            )
        if not key:
            c.ambiguities.append("Which metric should determine the ranking?")
        else:
            record("sort", key, rank.group(), True)
            direction = find(
                "bottom|lowest|cheapest|ascending|alphabetical|worst|highest|top|descending|most expensive|best"
            )
            if not direction:
                c.ambiguities.append("Should the order be ascending or descending?")
            else:
                record(
                    "direction",
                    (
                        "ASC"
                        if direction.group()
                        in (
                            "bottom",
                            "lowest",
                            "cheapest",
                            "ascending",
                            "alphabetical",
                            "worst",
                        )
                        else "DESC"
                    ),
                    direction.group(),
                )
            if not c.limit and find(
                "highest|lowest|most expensive|cheapest|best|worst"
            ):
                record("limit", 1, rank.group(), True)
    if (
        find("who")
        and "students" in c.tables
        and "name" in db["students"]
        and "students.name" not in c.attributes
    ):
        c.attributes.append("students.name")
        c.evidence["students.name"] = "who"
        c.inferred.append("students.name")
    if find(
        r"in (?!alphabetical|the ai|the list|ascending|descending)([a-z]+)"
    ) or find(
        "last week|previous|without|not|greater than or equal|less than or equal"
    ):
        c.unresolved.append(
            "Location, negation or time constraint needs clarification."
        )
    if find(
        "yesterday|today|last month|last week|last year|or|excluding|except|starting with"
    ):
        c.unresolved.append(
            "Time, disjunction or exclusion needs further interpretation."
        )
    # Do not silently discard a modifier simply because its entity matched.
    residual = q
    fragments = list(c.evidence.values()) + [f.fragment for f in c.filters]
    for phrase in sorted(fragments, key=len, reverse=True):
        residual = re.sub(r"\b" + re.escape(phrase.lower()) + r"\b", " ", residual)
    grammar = set(
        (
            "a an all and are as at by calculate display each for from get give has have "
            "in is list me of on order per please records return select show sorted sort the "
            "their to what where which who with grouped group data rows details find "
            "how many named there"
        ).split()
    )
    for word in re.findall(r"[\w]+", residual):
        if word not in grammar and word not in c.unresolved:
            c.unresolved.append(word)
    record(
        "shape",
        (
            "groups"
            if c.grouping
            else "scalar" if c.aggregation else "ranked" if rank else "rows"
        ),
        "Derived from grouping, aggregation and ranking",
        True,
    )
    c.complete = bool(
        c.tables
        and (c.entities or c.attributes or c.filters or c.aggregation)
        and not c.ambiguities
        and not c.unresolved
    )
    return c


async def extract_intent(question, schema, use_ollama=False):
    contract = extract_contract(question, schema)
    from app.config import PUBLIC_DEMO

    if PUBLIC_DEMO or not use_ollama:
        return contract
    # The provider proposes column bindings only. Rebuild all operators and values locally.
    try:
        fields = [f"{t}.{k}" for t, cols in catalog(schema).items() for k in cols]
        async with httpx.AsyncClient(timeout=8) as client:
            response = await client.post(
                settings.ollama_url.rstrip("/") + "/api/generate",
                json={
                    "model": settings.model_name,
                    "stream": False,
                    "format": "json",
                    "prompt": "Return JSON mapping exact question phrases to table.column references only. "
                    + json.dumps({"question": question, "fields": fields}),
                },
            )
            hints = json.loads(response.json()["response"])
            if isinstance(hints, dict) and all(
                isinstance(v, str) and k.strip() and len(k) > 2
                for k, v in hints.items()
            ):
                return extract_contract(question, schema, hints)
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        pass
    contract.method = "offline (Ollama unavailable)"
    return contract

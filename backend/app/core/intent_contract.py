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


def extract_contract(question, schema, hints=None):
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

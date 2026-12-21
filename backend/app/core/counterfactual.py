"""Finite differential tests. Fixtures and the Python oracle use only contract and schema."""

import json
import operator
import sqlite3
import math
from collections import defaultdict
from contextlib import closing
from datetime import date, timedelta
from time import perf_counter

from sqlglot import exp, parse_one
from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.merge_subqueries import merge_subqueries

from app.config import settings
from app.core.intent_contract import catalog
from app.core.query_validator import QueryValidator

OPS = {
    "=": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
}
WORLDS = ("boundary", "permutation", "duplicates", "empty")


class Unsupported(Exception):
    pass


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def affinity(meta):
    t = meta.get("type", "").upper()
    if "INT" in t:
        return "INTEGER"
    if any(part in t for part in ("REAL", "NUM", "DEC", "FLOAT", "DOUBLE")):
        return "REAL"
    return "TEXT"


def threshold(value, kind):
    if kind == "TEXT":
        return value
    return float(value)


def fixtures(c, db, world):
    """Generate the same challenges for every candidate for a given contract."""
    count = max(12, (c.limit or 0) + 4)
    if world == "holdout":
        count += 5
    if world == "empty":
        count = 0
    filters = defaultdict(list)
    for f in c.filters:
        filters[f.column].append(f)
    tables = {}
    for t in c.tables:
        rows = []
        for i in range(count):
            j = count - i - 1 if world == "permutation" else i
            row = {}
            for pos, (k, meta) in enumerate(db[t].items()):
                ref = t + "." + k
                kind = affinity(meta)
                pk = meta.get("is_primary_key")
                n = j if pk else (j * (count - 1) + pos * 3) % count
                if not pk and (
                    ref in c.grouping
                    or c.distinct
                    or (world == "duplicates" and ref != c.sort)
                ):
                    n %= 3
                val = (
                    n + 1
                    if kind == "INTEGER"
                    else n + 1.125 if kind == "REAL" else f"v{pos}_{n:03}"
                )
                if world == "holdout" and not pk and ref not in filters:
                    if kind == "REAL":
                        val = (n + 3) ** 2 + 0.375 + (0.01 if j == 0 else 0)
                    elif kind == "INTEGER":
                        val = n * 3 + 7
                    else:
                        val = f"extra_{pos}_{n:03}"
                if ref in filters:
                    fs = filters[ref]
                    f = fs[(j // 3) % len(fs)]
                    base = threshold(f.value, kind)
                    delta = (j % 3) - 1
                    # Vary different filters independently as well as together.
                    if (
                        len(filters) > 1
                        and j >= 6
                        and list(filters).index(ref) != j % len(filters)
                    ):
                        delta = {">": 1, "<": -1, "!=": 1}.get(f.operator, 0)
                    if pk and count > 3:
                        raise Unsupported(
                            "Key-range fixtures require unique boundary values."
                        )
                    if kind != "TEXT":
                        val = base + delta
                        if kind == "INTEGER" and not val.is_integer():
                            val = math.floor(val) if delta <= 0 else math.ceil(val)
                    elif (
                        f.operator == "LIKE"
                        and base.endswith("%")
                        and "%" not in base[:-1]
                        and "_" not in base
                    ):
                        val = base[:-1] + " Test" if not delta else "Other"
                    elif f.operator == "IN":
                        choices = json.loads(f.value)
                        val = choices[j % len(choices)] if not delta else "Other" + str(j)
                    elif f.operator in ("=", "!="):
                        val = base if not delta else "Other" + str(j)
                    elif f.operator in OPS:
                        val = (
                            date.fromisoformat(base) + timedelta(days=delta)
                        ).isoformat()
                    else:
                        raise Unsupported("Unsupported text predicate.")
                row[ref] = val
            rows.append(row)
        tables[t] = rows
    for child, parent in c.joins:
        if child in filters or parent in filters:
            raise Unsupported("Filtered relationship keys need specialized fixtures.")
        parents = tables[parent.split(".")[0]]
        for i, row in enumerate(tables[child.split(".")[0]]):
            row[child] = parents[(i + 2) % len(parents)][parent]
    return tables


def matches(row, c, db):
    for f in c.filters:
        t, k = f.column.split(".", 1)
        target = threshold(f.value, affinity(db[t][k]))
        value = row[f.column]
        if f.operator == "IN":
            if value not in json.loads(f.value):
                return False
        elif f.operator == "LIKE":
            if not value.startswith(target[:-1]):
                return False
        elif not OPS[f.operator](value, target):
            return False
    return True


def oracle(c, db, tables, projection):
    rows = tables[c.tables[0]]
    if c.joins:
        left, right = c.joins[0]
        rows = [
            a | b
            for a in rows
            for b in tables[c.tables[1]]
            if (a | b)[left] == (a | b)[right]
        ]
    rows = [r for r in rows if matches(r, c, db)]
    if c.aggregation:
        groups = defaultdict(list)
        if not c.grouping:
            groups[()] = rows
        else:
            for row in rows:
                groups[tuple(row[k] for k in c.grouping)].append(row)
        rows = []
        for key, group in groups.items():
            values = [r[c.metric] for r in group] if c.metric else group
            if c.distinct:
                if not c.metric:
                    raise Unsupported("Distinct aggregate requires a metric.")
                values = list(set(values))
            fn = {
                "SUM": sum,
                "COUNT": len,
                "AVG": lambda x: sum(x) / len(x),
                "MIN": min,
                "MAX": max,
            }[c.aggregation]
            result = fn(values) if values or c.aggregation == "COUNT" else None
            rows.append(dict(zip(c.grouping, key)) | {"@aggregate": result})
    if c.sort:
        keys = [r[c.sort] for r in rows]
        if len(set(keys)) != len(keys):
            raise Unsupported("Sorting ties require an explicit tie breaker.")
        rows.sort(key=lambda r: r[c.sort], reverse=c.direction == "DESC")
    out = [tuple(r[k] for k in projection) for r in rows]
    if c.distinct and not c.aggregation:
        out = list(dict.fromkeys(out))
    return out[: c.limit]


def bind_projection(sql, c, db):
    """Bind output positions only. Never infer predicates, ranking or reducers from SQL."""
    tree = parse_one(sql, read="sqlite")
    if not isinstance(tree, exp.Select) or tree.find(
        exp.Window, exp.SetOperation, exp.Offset, exp.Having
    ):
        raise Unsupported("Unsupported result shape.")
    schema = {t: {k: affinity(m) for k, m in db[t].items()} for t in c.tables}
    root = merge_subqueries(
        qualify(tree, schema=schema, dialect="sqlite", quote_identifiers=False)
    )
    sources = {t.alias_or_name: t.name for t in root.find_all(exp.Table)}
    if sorted(sources.values()) != sorted(c.tables) or root.find(exp.Subquery, exp.CTE):
        raise Unsupported("Candidate tables or nested scopes cannot be paired.")
    keys = []
    for item in root.selects:
        item = item.unalias()
        # Compare aggregate values before presentation rounding: no precision
        # tolerance was requested by the contract beyond floating point noise.
        if isinstance(item, exp.Round) and isinstance(item.this, exp.AggFunc):
            item = item.this
        if isinstance(item, exp.Column):
            keys.append(sources[item.table] + "." + item.name)
        elif isinstance(item, exp.AggFunc) and c.aggregation:
            keys.append("@aggregate")
        else:
            raise Unsupported(
                "Only direct fields and simple aggregates are comparable."
            )
    if c.aggregation and (
        keys.count("@aggregate") != 1 or set(keys) != {"@aggregate", *c.grouping}
    ):
        raise Unsupported("Aggregate shape differs from the requested groups.")
    if not c.aggregation:
        required = set(c.attributes) - {f.column for f in c.filters}
        if not required.issubset(keys):
            raise Unsupported("Requested fields are missing from the candidate output.")
    return keys


def run_world(sql, db, tables, deadline):
    with closing(sqlite3.connect(":memory:")) as conn:
        if hasattr(conn, "setlimit"):
            conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
        for t, rows in tables.items():
            columns = db[t]
            ddl = ", ".join(
                quote(k) + " " + affinity(meta) for k, meta in columns.items()
            )
            conn.execute(f"CREATE TABLE {quote(t)} ({ddl})")
            markers = ",".join("?" for _ in columns)
            conn.executemany(
                f"INSERT INTO {quote(t)} VALUES ({markers})",
                ([r[t + "." + k] for k in columns] for r in rows),
            )
        conn.commit()
        conn.execute("PRAGMA query_only=ON")
        conn.execute("PRAGMA trusted_schema=OFF")

        def authorize(action, arg, fn, database, source):
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if (
                action == sqlite3.SQLITE_READ
                and arg in tables
                and database in (None, "main")
            ):
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and fn.lower() in {
                "count",
                "avg",
                "sum",
                "min",
                "max",
                "like",
                "lower",
                "upper",
                "round",
                "abs",
                "coalesce",
            }:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        conn.set_authorizer(authorize)
        conn.set_progress_handler(lambda: perf_counter() > deadline, 250)
        return conn.execute(sql).fetchmany(101)


def normalize(rows, ordered):
    result = [
        tuple(round(v, 8) if isinstance(v, float) else v for v in row) for row in rows
    ]
    return (
        result
        if ordered
        else sorted(result, key=lambda r: tuple((v is not None, v) for v in r))
    )


class SQLiteCounterfactualVerifier:
    def evaluate(self, contract, validated_sql, audit, schema, *, holdout=False, expires=None):
        start = perf_counter()
        c = contract
        tests = []

        def report(status, reason):
            return dict(
                status=status,
                reason=reason,
                tests=tests,
                executed=len(tests),
                latency_ms=round((perf_counter() - start) * 1000, 3),
            )

        if not validated_sql or not c.complete or c.ambiguities:
            return report(
                "SKIPPED", "A complete contract and validated candidate are required."
            )
        if audit.verdict not in ("ALIGNED", "MISMATCH"):
            return report("SKIPPED", "Semantic scope is unresolved.")
        if (
            len(c.tables) not in (1, 2)
            or len(c.joins) != len(c.tables) - 1
            or (c.limit is not None and not c.sort)
        ):
            return report(
                "SKIPPED",
                "Requires one table or one direct relationship and deterministic limits.",
            )
        if (c.limit or 0) > 48 or settings.max_query_rows < max(12, (c.limit or 0) + 4):
            return report(
                "SKIPPED", "Challenge size exceeds the bounded fixture budget."
            )
        try:
            db = catalog(schema)
            ok, sql, _ = QueryValidator.sanitize_and_validate(validated_sql, tables=db)
            if not ok:
                return report("SKIPPED", "SQL policy rejected the candidate.")
            if any(len(db[t]) > 100 for t in c.tables):
                raise Unsupported("Schema exceeds the fixture budget.")
            projection = bind_projection(sql, c, db)
            deadline = start + min(0.5, settings.query_timeout_seconds)
            if expires is not None:
                deadline = min(deadline, expires)
            for world in WORLDS + (("holdout",) if holdout else ()):
                if perf_counter() >= deadline:
                    raise Unsupported("Synthetic execution deadline reached.")
                tables = fixtures(c, db, world)
                expected = oracle(c, db, tables, projection)
                if len(expected) > settings.max_query_rows:
                    raise Unsupported("Fixture exceeds the configured row limit.")
                actual = run_world(sql, db, tables, deadline)
                left, right = (normalize(r, bool(c.sort)) for r in (expected, actual))
                passed = left == right
                tests.append(
                    dict(
                        world=world,
                        status="PASS" if passed else "FAIL",
                        expected_count=len(left),
                        observed_count=len(right),
                    )
                )
                if not passed:
                    index = next(
                        (i for i, (a, b) in enumerate(zip(left, right)) if a != b),
                        min(len(left), len(right)),
                    )
                    tests[-1]["witness"] = dict(
                        columns=projection,
                        index=index,
                        synthetic_inputs={
                            name: rows[:12] for name, rows in tables.items()
                        },
                        expected=left[index] if index < len(left) else None,
                        observed=right[index] if index < len(right) else None,
                    )
                    return report(
                        "COUNTEREXAMPLE",
                        "Candidate output differs from the independent contract calculation.",
                    )
            if not any(t["expected_count"] for t in tests):
                return report("INCONCLUSIVE", "No positive examples were generated.")
            return report(
                "PASSED", "No counterexample found in these synthetic datasets."
            )
        except Unsupported as exc:
            return report("INCONCLUSIVE", str(exc))
        except Exception:
            return report(
                "INCONCLUSIVE",
                "Synthetic execution or comparison could not be completed.",
            )


counterfactual = SQLiteCounterfactualVerifier()

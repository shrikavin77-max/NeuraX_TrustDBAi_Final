"""Bounded SQLGlot audit of a validated SQLite SELECT. No SQL execution."""

import json
from decimal import Decimal, InvalidOperation
from time import perf_counter
from typing import Protocol, Literal
from pydantic import BaseModel
from sqlglot import exp, parse_one
from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.merge_subqueries import merge_subqueries
from app.core.intent_contract import IntentContract, catalog
from app.config import settings


class Check(BaseModel):
    id: str
    name: str
    status: Literal["PASS", "FAIL", "WARNING", "SKIPPED", "INCONCLUSIVE"]
    expected: str
    observed: str
    explanation: str
    fragment: str
    severity: str
    category: str | None = None
    recommendation: str | None = None


class Audit(BaseModel):
    verdict: Literal["ALIGNED", "MISMATCH", "INCONCLUSIVE", "CLARIFICATION_REQUIRED"]
    checks: list[Check]
    latency_ms: float


class CounterfactualVerifier(Protocol):
    def evaluate(
        self, contract: IntentContract, validated_sql: str, audit: Audit, schema: dict
    ) -> dict: ...


def number(value):
    try:
        return Decimal(value)
    except InvalidOperation:
        return value


def audit_sql(
    contract: IntentContract, sql: str, schema: dict, cap=None, candidate=None
):
    start = perf_counter()
    cap = cap or settings.max_query_rows
    c = contract
    checks = []

    def check(
        key, expected, observed, category, fragment="", status=None, explanation=None
    ):
        status = status or ("PASS" if expected == observed else "FAIL")
        failed = status == "FAIL"
        checks.append(
            Check(
                id=key,
                name=key.replace("_", " ").title(),
                status=status,
                expected=str(expected),
                observed=str(observed),
                fragment=str(fragment),
                category=category if status not in ("PASS", "SKIPPED") else None,
                explanation=explanation
                or (
                    f"Expected {expected}, found {observed}."
                    if failed
                    else (
                        "Matches the contract."
                        if status == "PASS"
                        else "No applicable requirement."
                    )
                ),
                severity=(
                    "critical"
                    if failed
                    else "info" if status in ("PASS", "SKIPPED") else "warning"
                ),
                recommendation=(
                    f"Review {key.replace('_',' ')} against {expected}."
                    if failed
                    else None
                ),
            )
        )

    def finish():
        states = {x.status for x in checks}
        verdict = (
            "CLARIFICATION_REQUIRED"
            if c.ambiguities
            else (
                "INCONCLUSIVE"
                if not c.complete or "INCONCLUSIVE" in states
                else "MISMATCH" if "FAIL" in states else "ALIGNED"
            )
        )
        return Audit(
            verdict=verdict,
            checks=checks,
            latency_ms=round((perf_counter() - start) * 1000, 3),
        )

    def unsupported(reason):
        check(
            "structure",
            "Supported SELECT",
            reason,
            "UNSUPPORTED_SQL_STRUCTURE",
            sql,
            "INCONCLUSIVE",
            reason,
        )
        return finish()

    if c.ambiguities or not c.complete:
        check(
            "intent",
            "Resolved question",
            c.ambiguities or c.unresolved,
            "AMBIGUOUS_INTENT",
            status="INCONCLUSIVE",
            explanation=" ".join(c.ambiguities or c.unresolved),
        )
        return finish()
    if not sql:
        check("candidate", "Validated SQL", "No SQL generated", None, status="SKIPPED")
        return unsupported("No candidate SQL available.")
    db = catalog(schema)
    try:
        tree = parse_one(sql, read="sqlite")
        if not isinstance(tree, exp.Select) or tree.find(
            exp.Window,
            exp.SetOperation,
            exp.Having,
            exp.Offset,
            exp.Or,
            exp.Not,
            exp.Case,
            exp.Filter,
            exp.Exists,
            exp.Qualify,
        ):
            return unsupported(
                "Set operations, complex predicates or advanced clauses need review."
            )
        tables = {t.name.lower() for t in tree.find_all(exp.Table)}
        missing = set(c.tables) - tables
        if missing:
            check("tables", sorted(c.tables), sorted(tables), "WRONG_TABLE", sql)
            return finish()
        types = {t: {k: "UNKNOWN" for k in cols} for t, cols in db.items()}
        root = merge_subqueries(
            qualify(tree, dialect="sqlite", schema=types, quote_identifiers=False)
        )
        if len(list(root.find_all(exp.Select))) != 1 or root.find(
            exp.Subquery, exp.CTE
        ):
            return unsupported("Nested scope could not be safely flattened.")
        sources = {t.alias_or_name: t.name for t in root.find_all(exp.Table)}
        if len(set(sources.values())) != len(sources):
            return unsupported("Repeated table roles require separate entity bindings.")
        aliases = {s.alias: s.this for s in root.selects if isinstance(s, exp.Alias)}

        def unwrap(e):
            while isinstance(e, (exp.Alias, exp.Paren)):
                e = e.this
            if isinstance(e, exp.Column) and not e.table and e.name in aliases:
                return aliases[e.name]
            return e

        def col(e):
            e = unwrap(e)
            if not isinstance(e, exp.Column) or e.table not in sources:
                raise ValueError
            return sources[e.table] + "." + e.name

        check(
            "tables",
            sorted(c.tables),
            sorted(set(sources.values())),
            "WRONG_TABLE",
            root.args.get("from_"),
            "PASS" if set(c.tables) <= set(sources.values()) else "FAIL",
        )
        edges = []
        extra = set(sources.values()) - set(c.tables)
        for j in root.args.get("joins", []):
            on = j.args.get("on")
            if j.kind == "CROSS":
                check(
                    "join_relationship",
                    c.joins,
                    "Cartesian product",
                    "JOIN_MISMATCH",
                    j,
                )
                continue
            if not isinstance(on, exp.EQ) or j.side not in ("", "LEFT"):
                return unsupported("Only simple equality joins are covered.")
            edge = sorted([col(on.left), col(on.right)])
            # An optional FK lookup may supply an additional display label.
            lookup = sources[j.this.alias_or_name]
            if (
                lookup in extra
                and j.side == "LEFT"
                and any(
                    db[t][k].get("foreign_key") == target
                    and target.startswith(lookup + ".")
                    for a, target in (edge, edge[::-1])
                    for t, k in [a.split(".", 1)]
                )
            ):
                extra.remove(lookup)
                continue
            edges.append(edge)
            if j.side:
                return unsupported("Outer join null preservation requires review.")
        check(
            "joins",
            sorted(sorted(e) for e in c.joins),
            sorted(edges),
            "JOIN_MISMATCH",
            " ".join(str(j) for j in root.args.get("joins", [])),
        )
        if extra:
            check("additional_tables", [], sorted(extra), "WRONG_TABLE", root)
        selected = set()
        aggregates = []
        distinct = bool(root.args.get("distinct"))
        for item in root.selects:
            value = unwrap(item)
            if isinstance(value, exp.Round):
                value = value.this
                if not isinstance(value, exp.AggFunc):
                    return unsupported(
                        "Rounding a non-aggregate projection changes its value."
                    )
            if isinstance(value, exp.AggFunc):
                arg = value.this
                if isinstance(arg, exp.Distinct):
                    distinct = True
                    if len(arg.expressions) != 1:
                        return unsupported("Compound distinct aggregate.")
                    arg = arg.expressions[0]
                metric = (
                    None
                    if isinstance(arg, exp.Star)
                    or (
                        isinstance(value, exp.Count)
                        and isinstance(arg, exp.Literal)
                        and arg.is_number
                    )
                    else col(arg)
                )
                if metric:
                    selected.add(metric)
                aggregates.append((value.key.upper(), metric))
            elif isinstance(value, exp.Column):
                selected.add(col(value))
            elif not isinstance(value, exp.Literal):
                return unsupported("Computed projection lacks a direct column binding.")
        if len(aggregates) > 1:
            return unsupported("Multiple aggregate expressions.")
        fn, metric = aggregates[0] if aggregates else (None, None)
        projection = ", ".join(str(s) for s in root.selects)
        expected = set(c.attributes) - {f.column for f in c.filters}
        if (
            c.metric
            and not c.aggregation
            and (c.sort or not any(f.column == c.metric for f in c.filters))
        ):
            expected.add(c.metric)
        if c.aggregation:
            expected = set(c.grouping)
        if c.distinct and not fn and expected and selected != expected:
            check(
                "distinct_keys",
                sorted(expected),
                sorted(selected),
                "DISTINCT_MISMATCH",
                projection,
            )
        if not expected and not fn and not selected:
            check(
                "projection", "Entity fields", "Constants", "WRONG_METRIC", projection
            )
        else:
            check(
                "projection",
                sorted(expected),
                sorted(selected),
                "WRONG_METRIC",
                projection,
                "PASS" if expected <= selected else "FAIL",
            )
        check("aggregation", c.aggregation, fn, "WRONG_AGGREGATION", projection)
        if (
            fn
            and not c.grouping
            and any(isinstance(unwrap(i), exp.Column) for i in root.selects)
            and not root.args.get("group")
        ):
            return unsupported("An ungrouped column accompanies a scalar aggregate.")
        if fn == "COUNT" and metric and not distinct:
            t, k = metric.split(".", 1)
            if db[t][k].get("is_primary_key"):
                metric = None
        if c.aggregation:
            check("metric", c.metric, metric, "WRONG_METRIC", projection)
        check("distinct", c.distinct, distinct, "DISTINCT_MISMATCH", projection)
        predicates = []
        where = root.args.get("where")

        def visit(node):
            node = unwrap(node)
            if isinstance(node, exp.And):
                visit(node.left)
                visit(node.right)
                return
            if isinstance(node, exp.In):
                if not node.expressions or not all(isinstance(v, exp.Literal) and v.is_string for v in node.expressions):
                    raise ValueError
                values = json.dumps(sorted(v.this for v in node.expressions))
                predicates.append((col(node.this), "IN", values, str(node)))
                return
            if isinstance(node, exp.Between):
                for key, op in (("low", ">="), ("high", "<=")):
                    v = node.args[key]
                    if not isinstance(v, exp.Literal):
                        raise ValueError
                    predicates.append((col(node.this), op, v.this, str(node)))
                return
            op = {
                exp.EQ: "=",
                exp.NEQ: "!=",
                exp.GT: ">",
                exp.GTE: ">=",
                exp.LT: "<",
                exp.LTE: "<=",
                exp.Like: "LIKE",
            }[type(node)]
            a, b = node.left, node.right
            if isinstance(a, exp.Literal):
                a, b = b, a
                op = {">": "<", "<": ">", ">=": "<=", "<=": ">=", "=": "=", "!=": "!="}[
                    op
                ]
            if not isinstance(b, exp.Literal) and not (
                isinstance(b, exp.Neg) and isinstance(b.this, exp.Literal)
            ):
                raise ValueError
            predicates.append(
                (col(a), op, str(b) if isinstance(b, exp.Neg) else b.this, str(node))
            )

        if where:
            visit(where.this)
        for i, f in enumerate(c.filters):
            matches = [p for p in predicates if p[0] == f.column]
            key = f"filter_{i}"
            if not matches:
                check(key, f.fragment, "Missing", "MISSING_FILTER", where or sql)
                continue
            p = min(matches, key=lambda x: (x[1] != f.operator, x[2] != f.value))
            predicates.remove(p)
            check(key + "_column", f.column, p[0], "MISSING_FILTER", p[3])
            check(
                key + "_operator", f.operator, p[1], "WRONG_COMPARISON_OPERATOR", p[3]
            )
            t, k = f.column.split(".", 1)
            normalize = (
                str
                if any(s in db[t][k].get("type", "").upper() for s in ("TEXT", "CHAR"))
                else number
            )
            check(
                key + "_value",
                normalize(f.value),
                normalize(p[2]),
                "WRONG_FILTER_VALUE",
                p[3],
            )
        check(
            "additional_filters",
            [],
            [p[3] for p in predicates],
            "UNEXPECTED_FILTER",
            where or "",
        )
        group = root.args.get("group")
        groups = sorted(col(g) for g in group.expressions) if group else []
        # A grouping key constrained by an equality is constant.
        fixed = {f.column for f in c.filters if f.operator == "="}
        check(
            "grouping",
            sorted(c.grouping),
            [g for g in groups if g not in fixed or g in c.grouping],
            "WRONG_GROUPING",
            group or "",
        )
        order = root.args.get("order")
        if c.direction:
            first = order.expressions[0] if order else None
            sort = unwrap(first.this) if first else None
            if isinstance(sort, exp.AggFunc) and sort.key.upper() != c.aggregation:
                return unsupported("Ordering uses a different aggregate expression.")
            observed = (
                col(sort.this)
                if isinstance(sort, exp.AggFunc)
                else col(sort) if first else None
            )
            check("sort_key", c.sort, observed, "WRONG_METRIC", order or "")
            check(
                "sort_direction",
                c.direction,
                ("DESC" if first.args.get("desc") else "ASC") if first else None,
                "WRONG_SORT_DIRECTION",
                order or "",
            )
        else:
            check(
                "sorting",
                "No requested order",
                order or "None",
                None,
                order or "",
                "SKIPPED",
            )
        limit = parse_one(candidate or sql, read="sqlite").args.get("limit")
        if limit and not isinstance(limit.expression, exp.Literal):
            return unsupported("Dynamic row limit.")
        n = int(limit.expression.this) if limit else None
        if n is not None and n > cap and c.limit is None:
            check(
                "limit",
                "Unrestricted",
                cap,
                "SAFETY_CAP",
                limit,
                "INCONCLUSIVE",
                "Candidate exceeds the safety cap.",
            )
        elif c.limit is not None and c.limit > cap:
            check(
                "limit",
                c.limit,
                cap,
                "SAFETY_CAP",
                limit or "",
                "INCONCLUSIVE",
                "Safety cap prevents the requested limit.",
            )
        elif c.limit is None and (n is None or n >= cap):
            check(
                "limit",
                "No user limit",
                f"Safety cap {cap}",
                None,
                limit or "",
                "SKIPPED",
            )
        else:
            check("limit", c.limit, n, "WRONG_LIMIT", limit or "")
        return finish()
    except Exception:
        return unsupported(
            "Column resolution or expression exceeds the supported SQL subset."
        )

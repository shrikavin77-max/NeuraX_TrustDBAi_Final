"""Offline, bounded AST repairs. No source database connection is available here."""

import re
from time import perf_counter
from typing import Literal
from pydantic import BaseModel
from sqlglot import exp, parse_one

from app.config import settings
from app.core.intent_contract import catalog
from app.core.query_validator import QueryValidator
from app.core.sql_auditor import Audit, audit_sql
from app.core.counterfactual import WORLDS, counterfactual, affinity


class RepairResult(BaseModel):
    original_sql: str = ""
    final_sql: str = ""
    repair_status: Literal[
        "NOT_REQUIRED",
        "REPAIRED",
        "REPAIR_FAILED",
        "UNSUPPORTED",
        "CLARIFICATION_REQUIRED",
        "TIMEOUT",
        "SKIPPED",
    ] = "SKIPPED"
    repair_reason: str = ""
    repair_attempts: int = 0
    repair_trace: list[dict] = []
    original_semantic_audit: Audit | None = None
    final_semantic_audit: Audit | None = None
    original_counterfactual: dict | None = None
    final_counterfactual: dict | None = None
    total_repair_latency: float = 0


class Abstain(Exception):
    pass


COMPARISONS = {
    "=": exp.EQ,
    "!=": exp.NEQ,
    ">": exp.GT,
    "<": exp.LT,
    ">=": exp.GTE,
    "<=": exp.LTE,
    "LIKE": exp.Like,
}
REDUCERS = {
    "COUNT": exp.Count,
    "SUM": exp.Sum,
    "AVG": exp.Avg,
    "MIN": exp.Min,
    "MAX": exp.Max,
}


def propose(sql, c, db, audit, challenge):
    tree = parse_one(sql, read="sqlite")
    if (
        not isinstance(tree, exp.Select)
        or len(list(tree.find_all(exp.Select))) != 1
        or tree.find(
            exp.Or,
            exp.Not,
            exp.Window,
            exp.Having,
            exp.Offset,
            exp.SetOperation,
            exp.Subquery,
        )
    ):
        raise Abstain(
            "Only direct SELECT statements with conjunctive predicates are repairable."
        )
    tables = list(tree.find_all(exp.Table))
    aliases = {t.name: t.alias_or_name for t in tables}
    if sorted(t.name for t in tables) != sorted(c.tables):
        raise Abstain("Source table roles are not uniquely established.")

    def field(ref):
        table, key = ref.split(".", 1)
        if key not in db[table]:
            raise Abstain("Unknown contract field.")
        return exp.column(
            key, table=aliases[table] if len(tables) > 1 else None, quoted=True
        )

    def binding(node):
        if not isinstance(node, exp.Column):
            return None
        matches = [
            t
            for t, a in aliases.items()
            if node.name in db[t] and (not node.table or node.table == a)
        ]
        if len(matches) == 1:
            return matches[0] + "." + node.name

    changes = []

    def note(rule, before, after):
        changes.append(
            dict(rule=rule, before=str(before or ""), after=str(after or ""))
        )

    errors = {s.category for s in audit.checks if s.status == "FAIL"}
    if errors & {"UNEXPECTED_FILTER", "WRONG_TABLE", "WRONG_METRIC"}:
        # A missing projection can be a consequence of missing grouping.
        if (
            errors - {"WRONG_METRIC", "WRONG_GROUPING"}
            or "WRONG_GROUPING" not in errors
        ):
            raise Abstain(
                "An unrelated filter, source or metric cannot be safely replaced."
            )
    if "JOIN_MISMATCH" in errors:
        joins = tree.args.get("joins", [])
        if len(c.joins) != 1 or len(joins) != 1 or joins[0].side:
            raise Abstain("One direct inner relationship is required.")
        on = joins[0].args.get("on")
        if not isinstance(on, exp.EQ) or not all(
            binding(n) for n in [on.left, on.right]
        ):
            raise Abstain("Cannot replace composite join conditions.")
        child, parent = c.joins[0]
        t, k = child.split(".", 1)
        if db[t][k].get("foreign_key") != parent:
            raise Abstain("Unconfirmed relationship.")
        new = field(child).eq(field(parent))
        note("Use declared foreign key", on, new)
        joins[0].set("on", new)

    if errors & {"MISSING_FILTER", "WRONG_FILTER_VALUE", "WRONG_COMPARISON_OPERATOR"}:
        where = tree.args.get("where")
        terms = (
            list(where.this.flatten())
            if where and isinstance(where.this, exp.And)
            else [where.this] if where else []
        )
        # Expand BETWEEN as its two inclusive comparisons, preserving both bounds.
        available = []
        for term in terms:
            if isinstance(term, exp.Between) and isinstance(term.this, exp.Column):
                pair = [
                    cls(this=term.this.copy(), expression=term.args[key].copy())
                    for cls, key in [(exp.GTE, "low"), (exp.LTE, "high")]
                ]
                term.replace(exp.And(this=pair[0], expression=pair[1]))
                available.extend(pair)
            elif (
                type(term) in COMPARISONS.values()
                and binding(term.left)
                and isinstance(term.right, (exp.Literal, exp.Neg))
            ):
                available.append(term)
            else:
                raise Abstain("Complex predicate retained for manual review.")
        for f in c.filters:
            if f.operator == "IN":
                raise Abstain("Category sets require manual review.")
            t, k = f.column.split(".", 1)
            val = (
                exp.Literal.string(f.value)
                if affinity(db[t][k]) == "TEXT"
                else exp.Literal.number(f.value)
            )
            new = COMPARISONS[f.operator](this=field(f.column), expression=val)
            choices = [p for p in available if binding(p.left) == f.column]
            same = [p for p in choices if type(p) == type(new)]
            if len(same) == 1:
                old = same[0]
            elif (
                len(choices) == 1 and sum(g.column == f.column for g in c.filters) == 1
            ):
                old = choices[0]
            elif not choices or (
                not same
                and any(
                    type(p) == COMPARISONS[g.operator]
                    for p in choices
                    for g in c.filters
                    if g.column == f.column
                )
            ):
                tree.where(new, copy=False)
                note("Add required predicate", None, new)
                continue
            else:
                raise Abstain("Ambiguous range boundary.")
            available.remove(old)
            if type(old) != type(new) or old.right != val:
                note("Restore comparison and boundary", old, new)
                old.replace(new)
        if available:
            raise Abstain("Unmatched predicates require manual review.")

    aggregates = list(tree.find_all(exp.AggFunc))
    if "WRONG_AGGREGATION" in errors:
        if len(aggregates) != 1 or c.aggregation not in REDUCERS:
            raise Abstain("A single target aggregate is required.")
        arg = field(c.metric) if c.metric else exp.Star()
        new = REDUCERS[c.aggregation](this=arg)
        note("Restore aggregate", aggregates[0], new)
        aggregates[0].replace(new)
    if "DISTINCT_MISMATCH" in errors:
        if c.aggregation:
            agg = tree.find(exp.AggFunc)
            if not agg or not c.metric or tree.args.get("distinct"):
                raise Abstain("Distinct aggregate key is unresolved.")
            arg = field(c.metric)
            new = exp.Distinct(expressions=[arg]) if c.distinct else arg
            note("Correct aggregate uniqueness", agg.this, new)
            agg.set("this", new)
        else:
            note(
                "Correct row uniqueness",
                tree.args.get("distinct"),
                "DISTINCT" if c.distinct else "",
            )
            tree.set("distinct", exp.Distinct() if c.distinct else None)
    if "WRONG_GROUPING" in errors:
        if not c.aggregation or len(c.grouping) != 1 or len(aggregates) != 1:
            raise Abstain("One grouping key and one aggregate are required.")
        old = tree.args.get("group")
        group = exp.Group(expressions=[field(c.grouping[0])])
        items = [s for s in tree.selects if s.find(exp.AggFunc)]
        if len(items) != 1 or any(
            not isinstance(s.unalias(), exp.Column)
            for s in tree.selects
            if s not in items
        ):
            raise Abstain("Cannot safely rebuild the grouped projection.")
        note("Restore grouping and group label", old, group)
        tree.set("group", group)
        tree.set("expressions", [field(c.grouping[0]), items[0]])
    if "WRONG_SORT_DIRECTION" in errors and c.sort:
        order = tree.args.get("order")
        if not order or len(order.expressions) != 1:
            raise Abstain("Missing or compound ordering.")
        new = exp.Order(
            expressions=[
                exp.Ordered(
                    this=order.expressions[0].this.copy(),
                    desc=c.direction == "DESC",
                    nulls_first=c.direction == "ASC",
                )
            ]
        )
        note("Restore ranking direction", order, new)
        tree.set("order", new)
    if (
        "WRONG_LIMIT" in errors
        and c.limit is not None
        and c.limit <= settings.max_query_rows
    ):
        new = exp.Limit(expression=exp.Literal.number(c.limit))
        note("Restore requested limit", tree.args.get("limit"), new)
        tree.set("limit", new)

    if not changes and c.aggregation and challenge["status"] == "COUNTEREXAMPLE":
        evidence = next(
            (t.get("witness") for t in challenge["tests"] if t.get("witness")), None
        )
        rounded = tree.find(exp.Round)
        if (
            evidence
            and rounded
            and isinstance(rounded.this, exp.AggFunc)
            and rounded.this.key.upper() == c.aggregation
        ):
            note("Remove unrequested aggregate rounding", rounded, rounded.this)
            rounded.replace(rounded.this.copy())
    if not changes:
        raise Abstain("No unambiguous AST transformation for these findings.")
    return tree.sql(dialect="sqlite"), changes


def heal(
    question, contract, schema, original_sql, security, audit, challenge, enabled=True
):
    start = perf_counter()
    deadline = start + min(5, max(0, settings.repair_timeout_seconds))
    result = RepairResult(
        original_sql=original_sql,
        final_sql=security[1],
        original_semantic_audit=audit.model_copy(deep=True),
        final_semantic_audit=audit,
        original_counterfactual=challenge,
        final_counterfactual=challenge,
    )

    def finish(status, reason):
        result.repair_status = status
        result.repair_reason = reason
        result.repair_attempts = len(result.repair_trace)
        result.total_repair_latency = round((perf_counter() - start) * 1000, 3)
        return result

    if not enabled or not security[0]:
        return finish("SKIPPED", "Audit only or security rejection.")
    c = contract.model_copy(deep=True)
    if c.ambiguities:
        return finish("CLARIFICATION_REQUIRED", " ".join(c.ambiguities))
    if not c.complete or question != c.question or audit.verdict == "INCONCLUSIVE":
        return finish("UNSUPPORTED", "Intent or SQL scope is unresolved.")
    if audit.verdict == "ALIGNED" and challenge["status"] != "COUNTEREXAMPLE":
        return finish(
            "NOT_REQUIRED" if challenge["status"] == "PASSED" else "SKIPPED",
            challenge["reason"],
        )
    if re.search(
        r"\b(round\w*|precision|decimal\w*|truncate\w*|nearest)\b", question, re.I
    ):
        return finish("UNSUPPORTED", "Explicit precision instructions require review.")
    db = catalog(schema)
    current = security[1]
    # SQLGlot expression equality ignores formatting and keyword case.
    seen = {parse_one(current, read="sqlite")}
    for number in range(1, min(3, max(1, settings.repair_attempts)) + 1):
        tick = perf_counter()
        if tick >= deadline:
            return finish("TIMEOUT", "Repair deadline exceeded.")
        try:
            proposed, changes = propose(current, c, db, audit, challenge)
        except Abstain as exc:
            return finish(
                "REPAIR_FAILED" if result.repair_trace else "UNSUPPORTED", str(exc)
            )
        except Exception:
            return finish(
                "REPAIR_FAILED", "AST transformation could not be established."
            )
        attempt = dict(
            number=number,
            strategy="SQLGlot AST",
            original_sql=current,
            proposed_sql=proposed,
            changes=changes,
            diagnostic=[s.explanation for s in audit.checks if s.status == "FAIL"]
            or [challenge["reason"]],
            security="SKIPPED",
            semantic_audit=None,
            counterfactual=None,
            resolved=None,
            accepted=False,
        )
        result.repair_trace.append(attempt)

        def end_attempt(reason):
            attempt.update(
                reason=reason, latency_ms=round((perf_counter() - tick) * 1000, 3)
            )

        valid, sql, error = QueryValidator.sanitize_and_validate(proposed, tables=db)
        attempt["security"] = "PASSED" if valid else "BLOCKED"
        normalized = parse_one(sql, read="sqlite") if valid else None
        if not valid or normalized in seen:
            end_attempt(error or "Repeated normalized candidate.")
            return finish("REPAIR_FAILED", attempt["reason"])
        seen.add(normalized)
        if perf_counter() >= deadline:
            end_attempt("Repair deadline exceeded.")
            return finish("TIMEOUT", attempt["reason"])
        audit = audit_sql(c, sql, schema, candidate=proposed)
        attempt["semantic_audit"] = audit.model_dump()
        if perf_counter() >= deadline:
            end_attempt("Repair deadline exceeded.")
            return finish("TIMEOUT", attempt["reason"])
        challenge = counterfactual.evaluate(
            c, sql, audit, schema, holdout=True, expires=deadline
        )
        attempt["counterfactual"] = challenge
        passed = {t["world"] for t in challenge["tests"] if t["status"] == "PASS"}
        failed = {
            t["world"]
            for t in result.original_counterfactual["tests"]
            if t["status"] == "FAIL"
        }
        attempt["resolved"] = failed <= passed if failed else None
        if perf_counter() >= deadline:
            end_attempt("Repair deadline exceeded.")
            return finish("TIMEOUT", attempt["reason"])
        if (
            audit.verdict == "ALIGNED"
            and challenge["status"] == "PASSED"
            and set(WORLDS) | {"holdout"} <= passed
            and failed <= passed
            and c == contract
        ):
            attempt.update(
                accepted=True,
                reason="Security, semantics, replay and holdout passed.",
                latency_ms=round((perf_counter() - tick) * 1000, 3),
            )
            result.final_sql = sql
            result.final_semantic_audit = audit
            result.final_counterfactual = challenge
            return finish("REPAIRED", attempt["reason"])
        end_attempt("Required reverification checks did not all pass.")
        current = sql
    return finish(
        "REPAIR_FAILED", "Attempt budget exhausted without a verified repair."
    )

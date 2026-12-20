"""Bounded logical contributors for selected synthetic SQLite queries."""
import math
import sqlglot
from sqlglot import exp

from app.config import settings
from app.core.query_validator import QueryValidator

# Only expose synthetic identifiers and explicitly approved numeric fields.
FIELDS = {
    ("college_records", "students"): ("student_id", "cgpa"),
    ("ecommerce_store", "products"): ("product_id", "price", "stock_quantity", "rating"),
    ("ecommerce_store", "orders"): ("order_id", "total_amount"),
}


def describe(conn, database, sql, columns, rows, tables, sample):
    tree = sqlglot.parse_one(sql, read="sqlite")
    ops = list(tree.find_all(exp.Count, exp.Sum, exp.Avg))
    if not ops:
        return None
    info = dict(columns=sorted({c.sql() for c in tree.find_all(exp.Column)}),
                tables=[t.sql() for t in tree.find_all(exp.Table)],
                operations=[op.sql() for op in ops],
                filters=[w.sql() for w in tree.find_all(exp.Where, exp.Having)],
                records=None)
    if not sample or len(set(columns)) != len(columns) or len(rows) != 1 or not isinstance(tree, exp.Select):
        return info
    # Recognize the bundled department join exactly, including grouping and filter.
    dept = sqlglot.parse_one("""SELECT d.dept_name, COUNT(s.student_id) AS student_count
        FROM students s JOIN departments d ON s.dept_id=d.dept_id
        WHERE d.dept_name LIKE 'Artificial Intelligence%' GROUP BY d.dept_name""", read="sqlite")
    unlimited = tree.copy()
    unlimited.set("limit", None)
    department = database == "college_records" and unlimited == dept
    if department:
        fields = ["s.student_id", "d.dept_name"]
    else:
        table = tree.args.get("from_")
        table = table.this if table else None
        if not isinstance(table, exp.Table) or table.db or table.catalog:
            return info
        allowed = FIELDS.get((database, table.name.lower()))
        if not allowed or any(v and k not in ("expressions", "from_", "limit", "where")
                              for k, v in tree.args.items()):
            return info
        if tree.find(exp.Subquery, exp.Window) or len(list(tree.find_all(exp.Select))) != 1:
            return info
        where = tree.args.get("where")
        if where and any(type(n) not in (exp.Where, exp.Column, exp.Identifier, exp.Literal,
                                         exp.GT, exp.GTE, exp.LT, exp.LTE, exp.EQ, exp.And)
                         for n in where.walk()):
            return info
        if any(c.name.lower() not in allowed for c in tree.find_all(exp.Column)):
            return info
        fields = [allowed[0]]
    calculations = []
    for col, item in zip(columns, tree.expressions):
        expr = item.unalias()
        if department and isinstance(expr, exp.Column):
            continue
        base = expr.this if isinstance(expr, exp.Round) else expr
        if not isinstance(base, (exp.Sum, exp.Count, exp.Avg)):
            return info
        if isinstance(base.this, exp.Star) and isinstance(base, exp.Count):
            key = fields[0]
        elif isinstance(base.this, exp.Column):
            key = base.this.sql() if department else base.this.name.lower()
        else:
            return info
        if key not in fields:
            fields.append(key)
        calculations.append(dict(column=col, operation=base.key.upper(), field=key,
                                 expression=expr.sql(), result=rows[0][col]))
    cap = min(50, settings.max_query_rows)
    source = tree.copy()
    source.set("group", None)
    source.set("expressions", [sqlglot.parse_one(f, read="sqlite") for f in fields])
    valid, query, _ = QueryValidator.sanitize_and_validate(
        source.limit(cap).sql(dialect="sqlite"), tables=tables, dialect="sqlite")
    if not valid:
        return info
    records = [dict(zip(fields, row)) for row in conn.exec_driver_sql(query).fetchmany(cap)]
    if len(records) >= cap or (department and any(
            r["d.dept_name"] != rows[0]["dept_name"] for r in records)):
        return info
    for calc in calculations:
        values = [r[calc["field"]] for r in records if r[calc["field"]] is not None]
        if calc["operation"] == "COUNT":
            if len(values) != calc["result"]:
                return info
        else:
            if not all(type(v) in (int, float) and math.isfinite(v) for v in values):
                return info
            calc["total"] = math.fsum(values) if values else None
        calc["count"] = len(values)
    return dict(info, records=records, calculations=calculations, source_sql=query)

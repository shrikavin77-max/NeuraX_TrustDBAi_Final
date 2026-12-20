"""Read-only SQL policy shared by API and execution paths."""
import re
import sqlglot
from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope
from app.config import settings

UNSAFE = {"load_extension", "readfile", "writefile", "edit", "fts3_tokenizer",
          "eval", "shell", "sqlite_compileoption_get", "sqlite_compileoption_used",
          "sqlite_source_id", "sqlite_version", "pg_sleep", "sleep", "load_file",
          "pg_read_file", "randomblob", "zeroblob"}


class QueryValidationError(Exception):
    def __init__(self, message, code="INVALID_QUERY", status=400):
        super().__init__(message)
        self.code = code
        self.status = status


class QueryValidator:
    @staticmethod
    def sanitize_and_validate(raw_sql, default_limit=None, tables=None, dialect="sqlite"):
        def reject(reason):
            return False, "", "Security Violation: " + reason

        try:
            sql = re.sub(r"^```(?:sql)?\s*|\s*```$", "", (raw_sql or "").strip(), flags=re.I)
            statements = [s for s in sqlglot.parse(sql, read=dialect) if s is not None]
            if len(statements) > 1:
                return reject("Multiple SQL statements are not permitted.")
            if not statements or not isinstance(statements[0], (exp.Select, exp.SetOperation)):
                return reject("Only SELECT queries are permitted.")
            tree = statements[0]
            if tree.find(exp.DML, exp.DDL, exp.Into, exp.Command, exp.Lock, exp.Pragma):
                return reject("Only read-only expressions are permitted.")
            for func in tree.find_all(exp.Func):
                name = func.name if isinstance(func, exp.Anonymous) else func.sql_name()
                if name.strip('"[]' + chr(96)).lower() in UNSAFE:
                    return reject("Function is restricted.")
            for table in tree.find_all(exp.Table):
                if (table.db or table.catalog or not isinstance(table.this, exp.Identifier)
                        or table.name.lower().startswith(("sqlite_", "pragma_", "pg_", "information_schema"))):
                    return reject("Restricted table or schema.")
            if tables is not None:
                allowed = {t.casefold() for t in tables}
                for scope in traverse_scope(tree):
                    for _, source in scope.selected_sources.values():
                        if isinstance(source, exp.Table) and source.name.casefold() not in allowed:
                            return reject("Unknown table.")
            cap = max(1, int(settings.max_query_rows if default_limit is None else default_limit))
            limit = tree.args.get("limit")
            if limit and isinstance(limit.expression, exp.Literal) and limit.expression.is_int:
                cap = min(cap, int(limit.expression.this))
            return True, tree.limit(cap).sql(dialect=dialect, comments=False, unsupported_level=sqlglot.ErrorLevel.RAISE), None
        except Exception:
            return reject("Invalid or unsupported SQL.")

"""
Database Connection Manager and Schema Introspector.
Manages connections to SQLite, PostgreSQL, MySQL, and handles dynamic schema discovery.
"""

import os
import re
import time
import sqlite3
import csv
from contextlib import closing
import uuid
from app.config import settings
from app.core.query_validator import QueryValidator, QueryValidationError
from typing import Dict, Any, List, Optional
from pathlib import Path
from sqlalchemy import create_engine, text, inspect, event
from app.config import PUBLIC_DEMO, SAMPLE_DATA_DIR, UPLOAD_DIR

class CSVFormatError(ValueError):
    """A safe, user-facing explanation of invalid CSV data."""


class DatabaseManager:
    def __init__(self):
        self.databases: Dict[str, Dict[str, Any]] = {}
        self._init_default_databases()

    def _init_default_databases(self):
        """Register the built-in sample databases."""
        college_path = SAMPLE_DATA_DIR / "college_records.db"
        ecommerce_path = SAMPLE_DATA_DIR / "ecommerce_store.db"
        healthcare_path = SAMPLE_DATA_DIR / "healthcare.db"

        from app.sample_data.init_databases import init_all
        init_all()

        self.databases["college_records"] = {
            "id": "college_records",
            "name": "College & Student Records",
            "description": "Student CGPA, departments, courses, attendance, sections, and faculty records.",
            "type": "sqlite",
            "uri": f"sqlite:///{college_path}",
            "file_path": str(college_path),
            "icon": "GraduationCap"
        }

        self.databases["ecommerce_store"] = {
            "id": "ecommerce_store",
            "name": "E-Commerce Online Store",
            "description": "Products, categories, customers, orders, and sales items.",
            "type": "sqlite",
            "uri": f"sqlite:///{ecommerce_path}",
            "file_path": str(ecommerce_path),
            "icon": "ShoppingCart"
        }

        self.databases["healthcare"] = {
            "id": "healthcare",
            "name": "Hospital & Healthcare Records",
            "description": "Patients, doctors, appointments, medical departments, and billings.",
            "type": "sqlite",
            "uri": f"sqlite:///{healthcare_path}",
            "file_path": str(healthcare_path),
            "icon": "Activity"
        }

        hospital_path = SAMPLE_DATA_DIR / "hospital_records.db"
        banking_path = SAMPLE_DATA_DIR / "banking_finance.db"

        self.databases["hospital_records"] = {
            "id": "hospital_records",
            "name": "Hospital & Patient Records",
            "description": "Patients, medical doctors, diagnoses, clinical treatments, and billing records.",
            "type": "sqlite",
            "uri": f"sqlite:///{hospital_path}",
            "file_path": str(hospital_path),
            "icon": "HeartPulse"
        }

        self.databases["banking_finance"] = {
            "id": "banking_finance",
            "name": "Banking & Finance Analytics",
            "description": "Branch assets, accounts, financial transactions, and loan portfolios.",
            "type": "sqlite",
            "uri": f"sqlite:///{banking_path}",
            "file_path": str(banking_path),
            "icon": "Landmark"
        }

        if PUBLIC_DEMO:
            path = SAMPLE_DATA_DIR / "demo_sections.db"
            self.databases["demo_sections"] = {
                "id": "demo_sections", "name": "Demo Sections (Synthetic)",
                "description": "Fictional section enrollment and capacity.",
                "type": "sqlite", "uri": f"sqlite:///{path}",
                "file_path": str(path), "icon": "Database",
            }
            return

        # Auto-discover uploaded/custom databases (deduplicating by clean name)
        if UPLOAD_DIR.exists():
            seen_clean_names = set()
            for db_file in sorted(UPLOAD_DIR.glob("*.db"), key=os.path.getmtime, reverse=True):
                if db_file.resolve().parent != UPLOAD_DIR.resolve():
                    continue
                db_id = db_file.stem
                if db_id not in self.databases:
                    clean_name = re.sub(r"^csv_\d+_", "", db_id).replace("_", " ").title()
                    if clean_name.lower().startswith("test") or clean_name in seen_clean_names:
                        continue
                    seen_clean_names.add(clean_name)
                    self.databases[db_id] = {
                        "id": db_id,
                        "name": f"CSV: {clean_name}",
                        "description": f"Custom uploaded database table '{clean_name}'.",
                        "type": "sqlite",
                        "uri": f"sqlite:///{db_file}",
                        "file_path": str(db_file),
                        "icon": "FileSpreadsheet"
                    }

    def unregister_database(self, db_id: str):
        """Remove a registered database (e.g. for test cleanup)."""
        if db_id in self.databases:
            del self.databases[db_id]

    def list_databases(self) -> List[Dict[str, Any]]:
        """List all available registered databases."""
        return [
            {
                "id": db["id"],
                "name": db["name"],
                "description": db["description"],
                "type": db["type"],
                "icon": db.get("icon", "Database")
            }
            for db in self.databases.values()
        ]

    def register_custom_sqlite(self, db_id: str, name: str, file_path: str, description: str = "User uploaded SQLite database.") -> Dict[str, Any]:
        """Register an uploaded or external SQLite database."""
        self.databases[db_id] = {
            "id": db_id,
            "name": name,
            "description": description,
            "type": "sqlite",
            "uri": f"sqlite:///{file_path}",
            "file_path": file_path,
            "icon": "FileSpreadsheet"
        }
        return self.databases[db_id]

    def register_connection_uri(self, db_id: str, name: str, uri: str, db_type: str = "postgresql") -> Dict[str, Any]:
        """Register an external database connection string (PostgreSQL/MySQL/etc)."""
        self.databases[db_id] = {
            "id": db_id,
            "name": name,
            "description": f"External {db_type.upper()} database connection.",
            "type": db_type,
            "uri": uri,
            "icon": "Server"
        }
        return self.databases[db_id]

    def import_csv_to_sqlite(self, csv_file_path: str, table_name: str, db_name: Optional[str] = None) -> str:
        """Import a CSV file into a dedicated SQLite database with automatic type inference and return db_id."""
        clean_table_name = "".join([c if c.isalnum() else "_" for c in table_name]).strip("_") or "dataset"
        db_id = f"csv_{uuid.uuid4().int}_{clean_table_name.lower()[:64]}"
        sqlite_file = UPLOAD_DIR / f"{db_id}.db"
        
        with open(csv_file_path, mode='r', encoding='utf-8-sig', newline='') as f:
            reader = csv.reader(f, strict=True)
            headers = next(reader, None)
            if not headers or not any(header.strip() for header in headers):
                raise CSVFormatError("CSV must start with a non-empty header row.")
            if len(headers) > 2000:
                raise CSVFormatError("CSV cannot contain more than 2000 columns.")
            if any("\0" in header for header in headers):
                raise CSVFormatError("CSV contains invalid null characters.")
            
            clean_headers = []
            seen_cols = set()
            for i, h in enumerate(headers):
                c = "".join([ch if ch.isalnum() else "_" for ch in h]).strip("_").lower() or f"col_{i+1}"
                base = c
                suffix = i + 1
                while c in seen_cols:
                    c = f"{base}_{suffix}"
                    suffix += 1
                seen_cols.add(c)
                clean_headers.append(c)
            
            rows = []
            for row in reader:
                if not row:
                    continue
                if len(row) != len(headers):
                    raise CSVFormatError(f"CSV record ending on line {reader.line_num} has {len(row)} fields. Expected {len(headers)}.")
                if any("\0" in cell for cell in row):
                    raise CSVFormatError("CSV contains invalid null characters.")
                rows.append(row)
            
            # Infer column types by inspecting rows
            col_types = []
            for col_idx in range(len(clean_headers)):
                values = [r[col_idx].strip() for r in rows if col_idx < len(r) and r[col_idx].strip() != ""]
                if not values:
                    col_types.append("TEXT")
                    continue
                
                # Check if all values are integer
                is_int = True
                is_real = True
                for v in values:
                    if not re.match(r'^-?\d+$', v):
                        is_int = False
                    if not re.match(r'^-?\d+(\.\d+)?$', v):
                        is_real = False
                
                if is_int:
                    col_types.append("INTEGER")
                elif is_real:
                    col_types.append("REAL")
                else:
                    col_types.append("TEXT")

            try:
                with closing(sqlite3.connect(sqlite_file)) as conn, conn:
                    cursor = conn.cursor()
                    cols_def = ", ".join([f'"{col}" {t}' for col, t in zip(clean_headers, col_types)])
                    cursor.execute(f'CREATE TABLE "{clean_table_name}" ({cols_def});')

                    # Convert values to int/float where applicable
                    formatted_rows = []
                    for r in rows:
                        row_vals = []
                        for col_idx in range(len(clean_headers)):
                            if col_idx < len(r):
                                v_str = r[col_idx].strip()
                                if v_str == "":
                                    row_vals.append(None)
                                elif col_types[col_idx] == "INTEGER":
                                    try:
                                        row_vals.append(int(v_str))
                                    except ValueError:
                                        row_vals.append(v_str)
                                elif col_types[col_idx] == "REAL":
                                    try:
                                        row_vals.append(float(v_str))
                                    except ValueError:
                                        row_vals.append(v_str)
                                else:
                                    row_vals.append(v_str)
                            else:
                                row_vals.append(None)
                        formatted_rows.append(row_vals)

                    placeholders = ", ".join(["?"] * len(clean_headers))
                    if formatted_rows:
                        cursor.executemany(f'INSERT INTO "{clean_table_name}" VALUES ({placeholders})', formatted_rows)

            except Exception:
                sqlite_file.unlink(missing_ok=True)
                raise

        self.register_custom_sqlite(
            db_id=db_id,
            name=f"CSV: {table_name}",
            file_path=str(sqlite_file),
            description=f"Auto-generated SQL table '{clean_table_name}' with {len(rows)} rows from CSV."
        )
        return db_id


    def get_engine(self, db_id: str):
        """Create or retrieve SQLAlchemy engine for given db_id."""
        if db_id not in self.databases:
            raise ValueError(f"Database '{db_id}' not found.")
        db_info = self.databases[db_id]
        if db_info["type"] == "sqlite":
            uri = Path(db_info["file_path"]).resolve().as_uri() + "?mode=ro"
            engine = create_engine("sqlite://", creator=lambda: sqlite3.connect(
                uri, uri=True, timeout=settings.query_timeout_seconds))
        else:
            engine = create_engine(db_info["uri"])
        if engine.dialect.name == "sqlite":
            # SQLite query_only is enforced by the database engine itself, not
            # merely by SQL text inspection. It applies to every pooled
            # connection created by this SQLAlchemy engine.
            @event.listens_for(engine, "connect")
            def _enable_sqlite_query_only(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA query_only = ON")
                cursor.close()
        return engine

    def introspect_schema(self, db_id: str) -> Dict[str, Any]:
        """
        Extracts detailed schema metadata: tables, columns, types, keys, and row previews.
        """
        engine = self.get_engine(db_id)
        try:
            inspector = inspect(engine)
            
            table_names = inspector.get_table_names()
            schema_data = {
                "database_id": db_id,
                "database_name": self.databases[db_id]["name"],
                "tables": []
            }

            with engine.connect() as conn:
                for table_name in table_names:
                    columns = inspector.get_columns(table_name)
                    pk_constraint = inspector.get_pk_constraint(table_name)
                    primary_keys = pk_constraint.get("constrained_columns", []) if pk_constraint else []
                    foreign_keys = inspector.get_foreign_keys(table_name)

                    # Get row count
                    try:
                        count_res = conn.execute(text(f'SELECT COUNT(*) FROM "{table_name}"')).scalar()
                    except Exception:
                        count_res = 0

                    # Get sample 3 rows
                    try:
                        sample_res = conn.execute(text(f'SELECT * FROM "{table_name}" LIMIT 3'))
                        sample_cols = list(sample_res.keys())
                        sample_rows = [dict(zip(sample_cols, row)) for row in sample_res.fetchall()]
                    except Exception:
                        sample_rows = []

                    fk_map = {}
                    for fk in foreign_keys:
                        for constrained_col, referred_col in zip(fk.get("constrained_columns", []), fk.get("referred_columns", [])):
                            fk_map[constrained_col] = f"{fk.get('referred_table')}.{referred_col}"

                    table_info = {
                        "name": table_name,
                        "row_count": count_res,
                        "columns": [
                            {
                                "name": col["name"],
                                "type": str(col["type"]),
                                "is_primary_key": col["name"] in primary_keys,
                                "foreign_key": fk_map.get(col["name"])
                            }
                            for col in columns
                        ],
                        "sample_rows": sample_rows
                    }
                    schema_data["tables"].append(table_info)

            return schema_data
        finally:
            engine.dispose()

    def get_schema_prompt_text(self, db_id: str) -> str:
        """
        Formats schema metadata into a concise, high-clarity context string for LLM prompts.
        """
        schema = self.introspect_schema(db_id)
        lines = [f"Database: {schema['database_name']} (SQLite/SQL Standard Dialect)\nSchema Definition:"]
        
        for table in schema["tables"]:
            cols_str = []
            for col in table["columns"]:
                col_desc = f"{col['name']} ({col['type']})"
                if col["is_primary_key"]:
                    col_desc += " [PRIMARY KEY]"
                if col["foreign_key"]:
                    col_desc += f" [REFERENCES {col['foreign_key']}]"
                cols_str.append(col_desc)
            
            lines.append(f"Table `{table['name']}` ({table['row_count']} rows):")
            lines.append("  Columns: " + ", ".join(cols_str))
            
            if not db_id.startswith("csv_") and table["sample_rows"]:
                lines.append(f"  Sample row: {table['sample_rows'][0]}")
            lines.append("")

        return "\n".join(lines)

    def execute_query(self, db_id: str, sql_query: str) -> Dict[str, Any]:
        """
        Executes a validated read-only SQL query and returns rows, columns, and timing metrics.
        """
        start_time = time.perf_counter()
        registered = self.databases.get(db_id)
        engine = self.get_engine(db_id)
        aggregate = None

        try:
            with engine.connect() as conn:
                dialect = engine.dialect.name
                tables = inspect(conn).get_table_names()
                valid, sql_query, error = QueryValidator.sanitize_and_validate(
                    sql_query, tables=tables, dialect="postgres" if dialect == "postgresql" else dialect)
                if not valid:
                    raise QueryValidationError(error)
                explain = re.search(r"(?i)\b(count|avg|sum)\s*\(", sql_query)
                if dialect == "sqlite":
                    from app.core.query_validator import UNSAFE
                    raw = conn.connection.driver_connection
                    deadline = start_time + settings.query_timeout_seconds

                    def authorize(action, arg, function, database, source):
                        if action == sqlite3.SQLITE_TRANSACTION and arg == "ROLLBACK":
                            return sqlite3.SQLITE_OK
                        if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
                            return sqlite3.SQLITE_OK
                        if action == sqlite3.SQLITE_READ and arg in tables and (
                                database == "main" or (database is None and function == "")):
                            return sqlite3.SQLITE_OK
                        if action == sqlite3.SQLITE_FUNCTION and function.lower() not in UNSAFE:
                            return sqlite3.SQLITE_OK
                        return sqlite3.SQLITE_DENY

                    raw.execute("PRAGMA trusted_schema=OFF")
                    if explain:
                        # Both reads must see the same SQLite snapshot.
                        raw.execute("BEGIN")
                    raw.set_authorizer(authorize)
                    raw.set_progress_handler(lambda: time.perf_counter() >= deadline, 500)
                elif dialect == "postgresql":
                    conn.exec_driver_sql("SET TRANSACTION READ ONLY")
                    conn.exec_driver_sql(f"SET LOCAL statement_timeout = {int(settings.query_timeout_seconds * 1000)}")
                elif dialect == "mysql":
                    conn.exec_driver_sql(f"SET SESSION MAX_EXECUTION_TIME = {int(settings.query_timeout_seconds * 1000)}")
                    conn.exec_driver_sql("START TRANSACTION READ ONLY")
                result = conn.exec_driver_sql(sql_query)
                columns = list(result.keys())
                rows = [dict(zip(columns, row)) for row in result.fetchmany(settings.max_query_rows)]
                if explain:
                    from app.core.aggregate import describe
                    try:
                        sample = dialect == "sqlite" and registered is self.databases.get(db_id) and (
                            self.databases[db_id].get("file_path") == str(SAMPLE_DATA_DIR / f"{db_id}.db"))
                        aggregate = describe(conn, db_id, sql_query, columns, rows, tables, sample)
                    except Exception:
                        # An optional explanation must never replace a successful result.
                        aggregate = {"records": None}
        except QueryValidationError:
            raise
        except Exception:
            if time.perf_counter() - start_time >= settings.query_timeout_seconds:
                raise QueryValidationError("Query deadline exceeded.", "QUERY_TIMEOUT", 408) from None
            raise QueryValidationError("Query could not be executed.", "EXECUTION_FAILED") from None
        finally:
            engine.dispose()
            
        execution_time_ms = round((time.perf_counter() - start_time) * 1000, 2)

        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "execution_time_ms": execution_time_ms,
            "aggregate": aggregate,
            "query": sql_query
        }

# Global database manager instance
db_manager = DatabaseManager()

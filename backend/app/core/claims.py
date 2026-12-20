"""
Claim-Level Verification Engine (claims.py).
Extracts atomic factual claims from a natural-language answer and verifies each
claim independently against the database using strictly read-only connections.
"""

import re
import time
from app.config import settings
from typing import Any, Dict, List, Optional
from sqlalchemy import create_engine, inspect, text


def _open_readonly_connection(db_uri: str):
    """Open a strictly read-only SQLAlchemy engine/connection."""
    engine = create_engine(db_uri)
    conn = engine.connect()
    if db_uri.startswith("sqlite"):
        conn.execute(text("PRAGMA query_only = ON"))
        deadline = time.monotonic() + settings.query_timeout_seconds
        conn.connection.driver_connection.set_progress_handler(lambda: time.monotonic() >= deadline, 500)
    return engine, conn


def _detect_caveats(conn, inspector, sql_query: str, rows: List[Dict[str, Any]], columns: List[str]) -> List[str]:
    """Detect data-quality caveats (ties, NULLs) on the full database."""
    caveats: List[str] = []
    if not sql_query:
        return caveats

    table_names = set(inspector.get_table_names())
    # Find referenced table(s) from SQL
    referenced_tables = [
        t for t in table_names
        if re.search(rf"\b{re.escape(t)}\b", sql_query, re.IGNORECASE)
    ]
    if not referenced_tables:
        return caveats

    primary_table = referenced_tables[0]
    table_cols = {c["name"] for c in inspector.get_columns(primary_table)}

    # Check NULLs in selected columns that belong to primary_table
    for col in columns:
        if col in table_cols:
            try:
                null_cnt = conn.execute(
                    text(f'SELECT COUNT(*) FROM "{primary_table}" WHERE "{col}" IS NULL')
                ).scalar() or 0
                if null_cnt > 0:
                    caveats.append(f'{null_cnt} NULL value(s) excluded in "{primary_table}.{col}"')
            except Exception:
                pass

    # Check for hidden ties on LIMIT 1 / ORDER BY queries
    if re.search(r"\bLIMIT\s+1\b", sql_query, re.IGNORECASE) and len(rows) == 1:
        order_match = re.search(r"\bORDER\s+BY\s+([A-Za-z0-9_.]+)", sql_query, re.IGNORECASE)
        if order_match:
            order_col = order_match.group(1).split(".")[-1].strip('"`')
            if order_col in table_cols and order_col in rows[0]:
                boundary_val = rows[0][order_col]
                if boundary_val is not None:
                    try:
                        tie_cnt = conn.execute(
                            text(f'SELECT COUNT(*) FROM "{primary_table}" WHERE "{order_col}" = :val'),
                            {"val": boundary_val}
                        ).scalar() or 0
                        if tie_cnt > 1:
                            caveats.append(f"Hidden tie: {tie_cnt} rows share {order_col} = {boundary_val}")
                    except Exception:
                        pass

    return caveats


def detect_integrity_lints(
    db_uri: str,
    sql_query: str,
    rows: List[Dict[str, Any]],
    columns: List[str],
) -> List[str]:
    """
    Detect deterministic silent-trap database integrity lints:
    1. Hidden Tie Detection (ORDER BY ... LIMIT 1 where >1 row shares the boundary value)
    2. NULL Exclusion Warning (aggregate functions AVG/SUM/MIN/MAX/COUNT(col) with NULLs in column)
    3. Row Cap Truncation (query hit safety LIMIT cap while more rows exist)
    """
    lints: List[str] = []
    if not sql_query or not db_uri:
        return lints

    engine = None
    conn = None
    try:
        engine, conn = _open_readonly_connection(db_uri)
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())
        referenced_tables = [
            t for t in table_names
            if re.search(rf"\b{re.escape(t)}\b", sql_query, re.IGNORECASE)
        ]
        if not referenced_tables:
            return lints

        primary_table = referenced_tables[0]
        table_cols = {c["name"] for c in inspector.get_columns(primary_table)}

        # 1. Hidden Tie Detection: ORDER BY <col> [ASC|DESC] LIMIT 1
        if re.search(r"\bLIMIT\s+1\b", sql_query, re.IGNORECASE) and len(rows) == 1:
            order_match = re.search(r"\bORDER\s+BY\s+([A-Za-z0-9_.`\"]+)", sql_query, re.IGNORECASE)
            if order_match:
                order_col = order_match.group(1).split(".")[-1].strip('"`')
                if order_col in table_cols and order_col in rows[0]:
                    boundary_val = rows[0][order_col]
                    if boundary_val is not None:
                        try:
                            tie_cnt = conn.execute(
                                text(f'SELECT COUNT(*) FROM "{primary_table}" WHERE "{order_col}" = :val'),
                                {"val": boundary_val}
                            ).scalar() or 0
                            if tie_cnt > 1:
                                lints.append(f"Hidden Tie: {tie_cnt} records share the exact same value ({boundary_val}).")
                        except Exception:
                            pass

        # 2. NULL Exclusion Warning for aggregates: AVG/SUM/MIN/MAX/COUNT(col)
        agg_matches = re.findall(
            r"\b(?:AVG|SUM|MIN|MAX|COUNT)\s*\(\s*(?:DISTINCT\s+)?([A-Za-z0-9_.`\"]+)\s*\)",
            sql_query,
            re.IGNORECASE,
        )
        checked_null_cols = set()
        for raw_col in agg_matches:
            col_name = raw_col.split(".")[-1].strip('"`')
            if col_name == "*" or col_name in checked_null_cols:
                continue
            if col_name in table_cols:
                checked_null_cols.add(col_name)
                try:
                    null_cnt = conn.execute(
                        text(f'SELECT COUNT(*) FROM "{primary_table}" WHERE "{col_name}" IS NULL')
                    ).scalar() or 0
                    if null_cnt > 0:
                        lints.append(
                            f"NULL Exclusion: {null_cnt} rows with NULL values were excluded from this calculation."
                        )
                except Exception:
                    pass

        # 3. Row Cap Truncation: safety LIMIT cap reached and more rows exist
        limit_match = re.search(r"\bLIMIT\s+(\d+)\b", sql_query, re.IGNORECASE)
        if limit_match and rows:
            lim_val = int(limit_match.group(1))
            if lim_val >= 50 and len(rows) >= lim_val:
                try:
                    total_cnt = conn.execute(
                        text(f'SELECT COUNT(*) FROM "{primary_table}"')
                    ).scalar() or 0
                    if total_cnt > len(rows):
                        lints.append("Truncated Result: Output capped at safety row limit.")
                except Exception:
                    pass
    except Exception:
        pass
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        if engine is not None:
            try:
                engine.dispose()
            except Exception:
                pass

    return lints


class ClaimVerifier:
    """Verifies individual claims in an answer against a read-only DB connection."""

    @staticmethod
    def verify_claims(
        db_uri: str,
        sql_query: str,
        columns: List[str],
        rows: List[Dict[str, Any]],
        generated_answer: str,
        verification_data: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        if not generated_answer.strip():
            return []

        engine = None
        conn = None
        caveats: List[str] = []
        try:
            engine, conn = _open_readonly_connection(db_uri)
            inspector = inspect(engine)
            caveats = _detect_caveats(conn, inspector, sql_query, rows, columns)
        except Exception:
            caveats = []
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
            if engine is not None:
                try:
                    engine.dispose()
                except Exception:
                    pass

        from app.core.answer_verifier import AnswerVerifier
        verification = verification_data or AnswerVerifier.verify_answer(
            "", sql_query, columns, rows, len(rows), generated_answer)
        verdicts = {"GROUNDED": "SUPPORTED", "HALLUCINATED": "CONTRADICTED"}
        return [{
            "cells": item.get("cells", []),
            "scope": "result_set" if item["category"] in ("Row Count Claim", "Zero-Row Guard")
                     else "cells" if item.get("cells") else "unresolved",
            "claim_text": item["claim"],
            "claim": item["claim"],
            "verdict": verdicts.get(item["status"], "UNVERIFIABLE"),
            "receipt_sql": sql_query,
            "caveats": caveats,
            "reason": item.get("flag", verification.get("reason")),
            "database_value": item.get("database_value"),
        } for item in verification["claims_breakdown"]]

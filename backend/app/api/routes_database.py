"""
Database Management & Schema Catalog Router.
Provides endpoints to list databases, inspect schemas, register custom connections, and upload CSVs.
"""

import csv
import sqlite3
import unicodedata
import re
import uuid
from pathlib import Path
from sqlalchemy.engine import make_url
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from app.core.database_manager import CSVFormatError, db_manager
from app.config import UPLOAD_DIR, SAMPLE_DATA_DIR

MAX_CSV_BYTES = 10 * 1024 * 1024

router = APIRouter(prefix="/api/databases", tags=["databases"])

class ConnectDBRequest(BaseModel):
    name: str
    db_type: str  # sqlite, postgresql, mysql
    uri: Optional[str] = None
    file_path: Optional[str] = None
    description: Optional[str] = None

@router.get("", response_model=List[Dict[str, Any]])
def list_databases():
    """List all available registered databases."""
    return db_manager.list_databases()

@router.get("/{database_id}/schema", response_model=Dict[str, Any])
def get_database_schema(database_id: str):
    """Retrieve detailed schema metadata including tables, columns, keys, and row previews."""
    try:
        return db_manager.introspect_schema(database_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail="Database schema unavailable.")

@router.post("/connect")
def connect_database(req: ConnectDBRequest):
    """Connect a custom database (PostgreSQL, MySQL, SQLite URI)."""
    db_id = f"custom_{uuid.uuid4().hex}"
    try:
        if req.db_type == "sqlite" and req.file_path:
            path = Path(req.file_path)
            if (req.uri or ".." in path.parts or path.drive.startswith("\\\\")
                    or path.suffix.lower() not in {".db", ".sqlite", ".sqlite3"}
                    or ":" in path.name):
                raise ValueError
            if not path.is_absolute():
                path = UPLOAD_DIR / path
            if path.parent not in (UPLOAD_DIR, SAMPLE_DATA_DIR):
                raise ValueError
            path = path.resolve(strict=True)
            if path.parent not in (UPLOAD_DIR.resolve(), SAMPLE_DATA_DIR.resolve()) or not path.is_file():
                raise ValueError
            db_info = db_manager.register_custom_sqlite(
                db_id=db_id,
                name=req.name,
                file_path=str(path),
                description=req.description or "User custom SQLite connection."
            )
        elif req.uri and req.db_type in {"postgresql", "mysql"}:
            url = make_url(req.uri)
            if url.get_backend_name() != req.db_type or not url.host or url.query:
                raise ValueError
            db_info = db_manager.register_connection_uri(
                db_id=db_id,
                name=req.name,
                uri=req.uri,
                db_type=req.db_type
            )
        else:
            raise HTTPException(status_code=400, detail="Must provide URI or valid SQLite file path.")
        
        # Test schema introspection
        schema = db_manager.introspect_schema(db_id)
        return {"status": "success", "database": {k: v for k, v in db_info.items() if k not in ("uri", "file_path")}, "tables_found": len(schema["tables"])}
    except Exception:
        db_manager.unregister_database(db_id)
        raise HTTPException(status_code=400, detail="Invalid or unavailable database connection.") from None

@router.post("/upload-csv")
async def upload_csv_file(
    file: UploadFile = File(...),
    table_name: Optional[str] = Form(None)
):
    """Upload a CSV dataset and auto-convert it into a queryable SQL database."""
    filename = unicodedata.normalize("NFC", file.filename or "")
    # The multipart parser can strip legacy absolute Windows paths. Check the
    # original part header too, so a path cannot be accepted as a plain name.
    disposition = file.headers.get("content-disposition", "")
    if ".." in filename or any(c in filename for c in "/\\:") or "\\" in disposition:
        raise HTTPException(400, "Use a CSV filename without a folder path, colon, or two consecutive dots.")
    if not filename.lower().endswith(".csv"):
        raise HTTPException(400, "The filename must end in .csv.")
    stem = filename[:-4]
    if len(stem) > 120:
        raise HTTPException(400, "Use up to 120 characters before the .csv extension.")
    if not re.fullmatch(r"[\w .()-]+", stem) or not re.search(r"[^\W_]", stem):
        raise HTTPException(400, "Use a CSV name containing a letter or number. Spaces, dots, parentheses, hyphens, and underscores are allowed.")
    save_name = unicodedata.normalize("NFC", table_name) if table_name else stem
    if not re.fullmatch(r"[\w .()-]{1,120}", save_name):
        raise HTTPException(400, "Choose a table name of up to 120 characters using letters, numbers, spaces, dots, parentheses, hyphens, or underscores.")
    save_name = re.sub(r"\W", "_", save_name).strip("_") or "dataset"
    if save_name.lower().startswith("sqlite_"):
        raise HTTPException(400, "Table names beginning with sqlite_ are reserved.")
    temp_path = UPLOAD_DIR / f"{uuid.uuid4().hex}.csv"
    try:
        with temp_path.open("xb") as buffer:
            while chunk := await file.read(65536):
                if buffer.tell() + len(chunk) > MAX_CSV_BYTES:
                    raise HTTPException(413, "CSV exceeds the 10 MiB upload limit.")
                buffer.write(chunk)
        db_id = db_manager.import_csv_to_sqlite(
            csv_file_path=str(temp_path),
            table_name=save_name
        )
        schema = db_manager.introspect_schema(db_id)
        return {
            "status": "success",
            "database_id": db_id,
            "table_name": schema["tables"][0]["name"],
            "columns": [c["name"] for c in schema["tables"][0]["columns"]],
            "row_count": schema["tables"][0]["row_count"]
        }
    except HTTPException:
        raise
    except UnicodeDecodeError:
        raise HTTPException(400, "CSV must be encoded as UTF-8.") from None
    except csv.Error:
        raise HTTPException(400, "CSV is malformed. Check quoted fields and field lengths.") from None
    except CSVFormatError as exc:
        raise HTTPException(400, str(exc)) from None
    except OverflowError:
        raise HTTPException(400, "CSV contains a number outside the supported integer range.") from None
    except (OSError, sqlite3.Error):
        raise HTTPException(500, "The server could not save the imported CSV database.") from None
    finally:
        temp_path.unlink(missing_ok=True)

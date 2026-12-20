"""Versioned evidence receipts. Verification needs a separately trusted public key."""

import base64
import hashlib
import json
import os
import stat
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from functools import lru_cache
from uuid import uuid4

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from sqlglot import exp
from sqlglot.lineage import lineage

VERSION = "neura-x.evidence.v1"
STAGES = (
    "request",
    "schema",
    "intent",
    "candidate",
    "security",
    "original_audit",
    "repair",
    "final_audit",
    "execution",
    "answer",
    "claims",
    "decision",
)


def encode(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    )


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def persisted_key():
    if os.name == "nt":
        base = Path(os.environ["LOCALAPPDATA"])
    else:
        base = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    directory = Path(os.getenv("NEURAX_KEY_DIR") or base / "NEURA-X")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.is_symlink() or (os.name != "nt" and (
        directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o077
    )):
        raise ValueError("Signing key directory must be private to the application user.")
    target = directory / "receipt.ed25519"

    if not target.exists() and not target.is_symlink():
        # Publish full contents atomically. A competing process may win the link.
        fd, temporary = tempfile.mkstemp(dir=directory, prefix=".receipt-")
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(Ed25519PrivateKey.generate().private_bytes_raw())
                handle.flush()
                os.fsync(handle.fileno())
            try:
                if os.name == "nt":
                    os.rename(temporary, target)  # Windows refuses to replace the winner.
                else:
                    os.link(temporary, target)
            except FileExistsError:
                pass
        finally:
            Path(temporary).unlink(missing_ok=True)

    info = target.lstat()
    if not stat.S_ISREG(info.st_mode) or (os.name != "nt" and (
        info.st_uid != os.getuid() or info.st_mode & 0o077
    )):
        raise ValueError("Signing key must be a private regular file.")
    with target.open("rb") as handle:
        return Ed25519PrivateKey.from_private_bytes(handle.read(33))


@lru_cache(maxsize=1)
def signing_key():
    configured = os.getenv("NEURAX_RECEIPT_KEY")
    try:
        if configured is not None:
            return Ed25519PrivateKey.from_private_bytes(
                base64.b64decode(configured, validate=True)
            )
        if os.getenv("NEURAX_PUBLIC_DEMO") == "1":
            raise ValueError("Hosted demo requires a configured signing key.")
        return persisted_key()
    except (OSError, ValueError, KeyError):
        raise RuntimeError(
            "Unable to load the receipt signing key. Check the configured secret or protected key storage."
        ) from None


def public_info():
    raw = signing_key().public_key().public_bytes_raw()
    return {
        "algorithm": "Ed25519",
        "key_id": hashlib.sha256(raw).hexdigest(),
        "public_key": base64.b64encode(raw).decode("ascii"),
        "scope": "configured" if os.getenv("NEURAX_RECEIPT_KEY") else "persisted",
    }


def source_columns(sql, columns, schema):
    """Map output positions to base fields. Do not infer row identity from matching values."""
    if not sql or not columns:
        return []
    unknown = [dict(column=k, status="UNRESOLVED", sources=[]) for k in columns]
    if len(set(columns)) != len(columns):
        return unknown
    try:
        types = {
            t["name"]: {c["name"]: "UNKNOWN" for c in t["columns"]} for t in schema
        }
        nodes = lineage(None, sql, schema=types, dialect="sqlite")
        if len(nodes) != len(columns):
            return unknown
        result = []
        for key, node in zip(columns, nodes.values()):
            sources = set()
            for leaf in node.walk():
                if isinstance(leaf.expression, exp.Table):
                    table = leaf.expression.name
                    col = leaf.name.split(".")[-1].strip('"')
                    if col in types.get(table, {}):
                        sources.add(table + "." + col)
            expression = node.expression.unalias()
            status = "MAPPED" if sources else "UNRESOLVED"
            if isinstance(expression, exp.Count) and isinstance(
                expression.this, exp.Star
            ):
                status = "RESULT_SET"
            elif isinstance(expression, exp.Literal):
                status = "LITERAL"
            direct = len(sources) == 1 and all(
                isinstance(n.expression, exp.Table)
                or isinstance(n.expression.unalias(), exp.Column)
                for n in node.walk()
            )
            result.append(
                dict(
                    column=key,
                    expression=expression.sql(dialect="sqlite"),
                    sources=sorted(sources),
                    status=status,
                    direct=direct,
                )
            )
        return result
    except Exception:
        return unknown


def projected_keys(tables, origins, rows):
    """Only attach key values carried through direct column projections."""
    keys = {}
    for table in tables:
        name = table["name"]
        pk = [c["name"] for c in table["columns"] if c["is_primary_key"]]
        fields = {}
        for col in pk:
            matches = [
                o["column"]
                for o in origins
                if o.get("direct") and o["sources"] == [name + "." + col]
            ]
            if len(matches) == 1:
                fields[col] = matches[0]
        if pk and len(fields) == len(pk):
            keys[name] = fields
    return [
        {
            name: {k: row[v] for k, v in mapping.items()}
            for name, mapping in keys.items()
            if all(row.get(v) is not None for v in mapping.values())
        }
        for row in rows
    ]


def issue(response, schema, outcome, answer_origin):
    # Allowlist fields. Connection URIs, provider credentials and schema previews are excluded.
    r = response.model_dump(mode="json", exclude={"evidence_dna"})
    tables = [
        {
            "name": t["name"],
            "columns": [
                {
                    k: col.get(k)
                    for k in ("name", "type", "is_primary_key", "foreign_key")
                }
                for col in t["columns"]
            ],
        }
        for t in schema["tables"]
    ]
    executed = outcome == "SUCCESS"
    sql = r["sanitized_sql"] if executed else None
    origins = source_columns(sql, r["columns"], tables)
    rows = r["rows"]
    stages = {
        "request": dict(
            question=r["question"],
            database_id=r["database_id"],
            provider=r["provider_used"],
        ),
        "schema": dict(tables=tables, fingerprint=digest(tables)),
        "intent": r["intent_contract"],
        "candidate": dict(
            original_sql=r["generated_sql"], candidate_sql=r["original_sql"]
        ),
        "security": r["security"],
        "original_audit": dict(
            semantic=r["original_semantic_audit"],
            counterfactual=r["original_counterfactual"],
        ),
        "repair": {
            k: r[k]
            for k in (
                "repair_status",
                "repair_reason",
                "repair_attempts",
                "repair_trace",
                "total_repair_latency",
            )
        },
        "final_audit": dict(
            semantic=r["semantic_audit"],
            counterfactual=r["counterfactual"],
            final_sql=r["final_sql"],
        ),
        "execution": dict(
            status="EXECUTED" if executed else "SKIPPED",
            sql=sql,
            columns=r["columns"],
            **({"aggregate": r["aggregate"]} if r.get("aggregate") else {}),
            column_lineage=origins,
            projected_keys=projected_keys(tables, origins, rows),
            rows=rows,
            row_count=len(rows),
            row_hashes=[digest(row) for row in rows],
            elapsed_ms=r["execution_time_ms"],
        ),
        "answer": dict(
            text=r["natural_answer"],
            origin=answer_origin if executed else "system_explanation",
        ),
        "claims": r["claims"],
        "decision": dict(
            outcome=outcome,
            verification=r["verification"],
            integrity_lints=r["integrity_lints"],
            pipeline=r["trust_pipeline"],
            legacy_sha256=r["receipt_hash"],
        ),
    }
    header = dict(
        version=VERSION,
        receipt_id=str(uuid4()),
        issued_at=r["receipt_timestamp"] or datetime.now(timezone.utc).isoformat(),
        key_id=public_info()["key_id"],
    )
    previous = digest(header)
    chain = []
    for name in STAGES:
        item = dict(stage=name, previous=previous, data=stages[name])
        previous = digest(item)
        chain.append({**item, "hash": previous})
    # Sign exact bytes so JavaScript number parsing cannot alter the signed evidence.
    payload = encode(dict(header=header, chain=chain, root=previous))
    signature = signing_key().sign(payload.encode())
    return dict(payload=payload, signature=base64.b64encode(signature).decode("ascii"))


def verify(receipt, trusted_public_key):
    """Offline verification. Never runs the embedded SQL or trusts a key supplied by the receipt."""
    try:
        if set(receipt) != {"payload", "signature"}:
            raise ValueError
        payload = receipt["payload"]
        if not isinstance(payload, str):
            raise ValueError
        raw = base64.b64decode(trusted_public_key, validate=True)
        signature = base64.b64decode(receipt["signature"], validate=True)
        body = json.loads(payload)
        header = body["header"]
        if header["version"] != VERSION or len(body["chain"]) != len(STAGES):
            raise ValueError
        if header["key_id"] != hashlib.sha256(raw).hexdigest():
            return {"valid": False, "status": "UNKNOWN_KEY"}
        previous = digest(header)
        for name, item in zip(STAGES, body["chain"]):
            expected = digest(dict(stage=name, previous=previous, data=item["data"]))
            if (
                item["stage"] != name
                or item["previous"] != previous
                or item["hash"] != expected
            ):
                return {"valid": False, "status": "CHAIN_INVALID", "stage": name}
            previous = expected
        if previous != body["root"]:
            return {"valid": False, "status": "ROOT_INVALID"}
        Ed25519PublicKey.from_public_bytes(raw).verify(signature, payload.encode())
        return {
            "valid": True,
            "status": "AUTHENTIC",
            "root": previous,
            "receipt_id": header["receipt_id"],
            "answer_status": body["chain"][-1]["data"]["verification"]["status"],
        }
    except InvalidSignature:
        return {"valid": False, "status": "INVALID_SIGNATURE"}
    except (ValueError, TypeError, KeyError, IndexError, RecursionError):
        return {"valid": False, "status": "MALFORMED"}


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(
        description="Verify a NEURA-X evidence file against a pinned public key."
    )
    parser.add_argument("receipt", type=Path)
    parser.add_argument(
        "--key", type=Path, required=True, help="Trusted key JSON obtained separately"
    )
    args = parser.parse_args()
    try:
        result = verify(
            json.loads(args.receipt.read_text(encoding="utf-8-sig")),
            json.loads(args.key.read_text(encoding="utf-8-sig"))["public_key"],
        )
    except (ValueError, OSError, KeyError, TypeError):
        result = {"valid": False, "status": "INVALID_FILE"}
    print(encode(result))
    raise SystemExit(0 if result["valid"] else 1)

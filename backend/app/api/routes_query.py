"""
Query Orchestration Router with Hallucination Prevention.
Translates Natural Language to SQL, applies security validation, executes against the DB,
synthesizes grounded answers, verifies answer grounding against actual DB results,
and provides complete verification telemetry and visual trust pipeline.
"""

from app.core.intent_contract import IntentContract, extract_intent, catalog
from app.core.evidence_dna import issue, verify, public_info
from app.core.sql_healer import RepairResult, heal
from app.core.counterfactual import counterfactual
from app.core.sql_auditor import Audit, Check, audit_sql
import hashlib
import json
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from app.core.nl_to_sql import NLToSQLEngine
from app.core.query_validator import QueryValidator
from app.core.database_manager import db_manager
from app.core.summarizer import ResultSummarizer
from app.core.chart_detector import ChartDetector
from app.core.answer_verifier import AnswerVerifier
from app.core.query_validator import QueryValidationError
from app.core.claims import ClaimVerifier, detect_integrity_lints
from app.api.routes_history import record_audit_log
from app.config import settings

router = APIRouter(prefix="/api/query", tags=["query"])

class QueryRequest(BaseModel):
    question: str
    database_id: Optional[str] = None
    provider: Optional[str] = None
    api_key: Optional[str] = None
    model_name: Optional[str] = None
    autoheal: Optional[bool] = None
    use_ollama_intent: bool = False
    custom_sql: Optional[str] = None  # If user wants to execute raw SQL directly
    simulate_answer: Optional[str] = None  # For testing / demonstrating hallucination detection on arbitrary answers

class VerificationDetails(BaseModel):
    status: str = Field(..., description="VERIFIED, MOSTLY VERIFIED, NEEDS REVIEW, or UNVERIFIED")
    grounded: bool = Field(..., description="True if answer is fully supported by database evidence")
    reliability_score: int = Field(..., description="Reliability score from 0 to 100")
    hallucination_risk_pct: Optional[int] = Field(0, description="Hallucination Risk Probability %")
    hallucination_risk_level: Optional[str] = Field("MINIMAL", description="MINIMAL, LOW, ELEVATED, CRITICAL")
    reason: str = Field(..., description="Verification explanation")
    evidence: List[str] = Field(default_factory=list, description="Extracted evidence from DB rows")
    claims_breakdown: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="Per-claim grounding classification")
    verification_latency_ms: float = 0.0
    checks: Optional[Dict[str, Any]] = None

class SecurityDetails(BaseModel):
    status: str = "SAFE"
    mode: str = "READ_ONLY_SANDBOX"
    rules_checked: List[str] = Field(default_factory=lambda: [
        "Read-Only Enforcement",
        "Destructive DDL/DML Blocked",
        "SQL Injection Multi-statement Blocked",
        "Row Limit Clamped"
    ])

class TrustPipelineStep(BaseModel):
    step_id: int
    name: str
    status: str  # SUCCESS, VERIFIED, BLOCKED, etc.
    description: str

class SemanticResult(RepairResult):
    counterfactual: dict
    intent_contract: IntentContract
    intent_extraction_status: str
    semantic_audit: Audit
    semantic_verdict: str
    semantic_checks: List[Check]
    clarification_required: bool
    clarification_question: Optional[str]


def semantic_fields(contract, audit, challenge):
    return dict(counterfactual=challenge, intent_contract=contract, intent_extraction_status="COMPLETE" if contract.complete else "INCOMPLETE",
                semantic_audit=audit, semantic_verdict=audit.verdict, semantic_checks=audit.checks,
                clarification_required=bool(contract.ambiguities),
                clarification_question=" ".join(contract.ambiguities) or None)


def stages(steps, contract, audit):
    steps.insert(1, TrustPipelineStep(step_id=2, name="Intent Contract",
        status="PASSED" if contract.complete else "INCONCLUSIVE", description=contract.method))
    steps.insert(4, TrustPipelineStep(step_id=5, name="Semantic SQL Audit",
        status={"ALIGNED":"PASSED","MISMATCH":"FAILED"}.get(audit.verdict,audit.verdict),
        description=audit.verdict))
    for index, step in enumerate(steps,1):
        step.step_id=index
    return steps


def check_cap(contract, audit, row_count, sanitized_sql):
    if contract.limit is None and row_count >= settings.max_query_rows:
        audit.checks.append(Check(id="safety_cap",name="Safety cap",status="WARNING",
            expected="Complete result",observed=str(row_count),fragment=sanitized_sql,
            severity="warning",category="SAFETY_CAP",
            explanation="Safety cap reached. Additional rows may exist."))
        if audit.verdict=="ALIGNED":
            audit.verdict="INCONCLUSIVE"


def gate(data, audit, challenge):
    data["checks"]["counterfactual"] = challenge
    if challenge["status"] == "COUNTEREXAMPLE":
        data.update(grounded=False, status="UNVERIFIED", reason=challenge["reason"],
                    reliability_score=min(data["reliability_score"],35))
        data["hallucination_risk_pct"]=100-data["reliability_score"]
        data["hallucination_risk_level"]="CRITICAL" if data["reliability_score"]<35 else "ELEVATED"

    ok = audit.verdict == "ALIGNED"
    data["checks"]["semantic_sql"] = {"passed": ok, "status": "PASSED" if ok else audit.verdict}
    if ok:
        return
    reason = next((s.explanation for s in audit.checks if s.status in ("FAIL","INCONCLUSIVE","WARNING")),audit.verdict)
    score = min(data["reliability_score"],35 if audit.verdict=="MISMATCH" else 65)
    prior = data["reason"] if not data["grounded"] else None
    data.update(grounded=False, reliability_score=score, hallucination_risk_pct=100-score,
        hallucination_risk_level="CRITICAL" if score<35 else "ELEVATED" if score<65 else "LOW",
        status=AnswerVerifier._score_to_status(score),
        reason=prior or f"Exploratory result ({audit.verdict}). {reason}")


class QueryResponse(SemanticResult):
    question: str
    database_id: str
    intent: Optional[str] = None
    entities: Optional[List[str]] = None
    sort_by: Optional[str] = None
    generated_sql: str
    sanitized_sql: str
    is_safe: bool
    columns: List[str]
    rows: List[Dict[str, Any]]
    row_count: int
    execution_time_ms: float
    natural_answer: str
    chart: Optional[Dict[str, Any]] = None
    provider_used: str
    verification: VerificationDetails
    security: SecurityDetails
    trust_pipeline: List[TrustPipelineStep]
    verification_latency_ms: float
    claims: List[Dict[str, Any]] = Field(default_factory=list)
    integrity_lints: List[str] = Field(default_factory=list)
    aggregate: Optional[dict] = None
    evidence_dna: Optional[dict] = None
    receipt_hash: Optional[str] = None
    receipt_timestamp: Optional[str] = None

def seal(response, schema, entry, req):
    origin = "supplied" if req.simulate_answer else "synthesized"
    response.evidence_dna = issue(response, schema, entry["status"], origin)
    body = json.loads(response.evidence_dna["payload"])
    entry["evidence_root"] = body["root"]
    entry["receipt_id"] = body["header"]["receipt_id"]
    return response


@router.get("/evidence/key")
def evidence_key():
    return public_info()


@router.post("/evidence/verify")
def verify_receipt(receipt: dict):
    return verify(receipt, public_info()["public_key"])


class VerifyRequest(BaseModel):
    question: str
    generated_answer: str
    database_id: Optional[str] = None
    sql: Optional[str] = None

@router.post("", response_model=QueryResponse)
async def process_question(req: QueryRequest):
    """
    Main Question-Answering & Verification Pipeline:
    Natural Language -> Understanding -> SQL Generation -> Security Validation ->
    Execution -> Grounded Answer Synthesis -> Hallucination Verification -> Final Response.
    """
    if not req.question.strip() and not req.custom_sql:
        raise HTTPException(status_code=400, detail="Please provide a valid question or SQL query.")

    db_id = req.database_id or settings.default_database_id
    if db_id not in db_manager.databases:
        raise HTTPException(status_code=404, detail=f"Database '{db_id}' not found.")

    repair = None
    try:
        schema = db_manager.introspect_schema(db_id)
        contract = await extract_intent(req.question, schema, req.use_ollama_intent)
        # Step 1 & 2: Natural Language Understanding & SQL Generation
        if req.custom_sql:
            generated_sql = req.custom_sql.strip()
            intent = "Manual SQL Query"
            entities = ["Custom"]
            sort_by = None
            provider_used = "direct_sql"
        else:
            nl_result = await NLToSQLEngine.generate_sql(
                user_query=req.question,
                database_id=db_id,
                provider=req.provider,
                api_key=req.api_key,
                model_name=req.model_name,
                schema_data=schema
            )
            generated_sql = nl_result.get("sql", "").strip()
            intent = nl_result.get("intent", "Data Retrieval")
            entities = nl_result.get("entities", [])
            sort_by = nl_result.get("sort_by")
            provider_used = nl_result.get("provider_used", "ai_engine")

            # Check if query is unsupported by schema
            if nl_result.get("unsupported") or not generated_sql:
                audit = audit_sql(contract, "", schema)
                challenge = counterfactual.evaluate(contract, "", audit, schema)
                explanation_text = nl_result.get("explanation", f"The question '{req.question}' cannot be answered from the database schema.")
                verification_obj = VerificationDetails(
                    status="NEEDS REVIEW",
                    grounded=False,
                    reliability_score=45,
                    hallucination_risk_pct=55,
                    hallucination_risk_level="ELEVATED",
                    reason=explanation_text,
                    evidence=[],
                    checks={"schema": {"status": "FAILED"}, "semantic_verification": {"status": "SKIPPED"}},
                    claims_breakdown=[{
                        "claim": req.question,
                        "category": "Unverified Schema Attribute",
                        "status": "UNVERIFIED",
                        "flag": explanation_text,
                        "confidence": 30
                    }],
                    verification_latency_ms=0.0
                )
                trust_pipeline = [
                    TrustPipelineStep(step_id=1, name="Question Analyzed", status="SUCCESS", description=f"Analyzed question: '{req.question}'"),
                    TrustPipelineStep(step_id=2, name="Schema Matching", status="UNSUPPORTED", description="No matching tables or columns found for this question."),
                    TrustPipelineStep(step_id=3, name="SQL Security Verified", status="SKIPPED", description="No query generated."),
                    TrustPipelineStep(step_id=4, name="Database Executed", status="SKIPPED", description="Execution skipped due to out-of-scope query."),
                    TrustPipelineStep(step_id=5, name="AI Answer Synthesized", status="SUCCESS", description="Explained schema limitation."),
                    TrustPipelineStep(step_id=6, name="Hallucination Checked", status="SKIPPED", description="Score: 45/100 • Question outside schema scope."),
                    TrustPipelineStep(step_id=7, name="Final Response Delivered", status="FLAGGED", description="Limitation explanation provided.")
                ]
                entry = record_audit_log(
                    question=req.question,
                    database_id=db_id,
                    sql="",
                    status="UNSUPPORTED", semantic_verdict=audit.verdict, counterfactual_status=challenge["status"],
                    row_count=0,
                    execution_time_ms=0.0,
                    provider=provider_used,
                    verification_status="NEEDS REVIEW",
                    reliability_score=45,
                    verification_reason=explanation_text,
                    verification_latency_ms=0.0
                )
                response = QueryResponse(
                    question=req.question,
                    database_id=db_id,
                    intent="Unsupported Question",
                    entities=[],
                    sort_by=None,
                    generated_sql="",
                    sanitized_sql="",
                    is_safe=False,
                    columns=[],
                    rows=[],
                    row_count=0,
                    execution_time_ms=0.0,
                    natural_answer=explanation_text,
                    chart=None,
                    provider_used=provider_used,
                    verification=verification_obj,
                    security=SecurityDetails(status="SKIPPED", rules_checked=[]),
                    trust_pipeline=stages(trust_pipeline, contract, audit), **semantic_fields(contract, audit, challenge),
                    verification_latency_ms=0.0
                )

                return seal(response, schema, entry, req)

        # Step 3: Query Validation & Security Guardrails
        is_safe, sanitized_sql, error_msg = QueryValidator.sanitize_and_validate(
            generated_sql,
            default_limit=settings.max_query_rows, tables=catalog(schema)
        )

        if not is_safe:
            record_audit_log(
                question=req.question,
                database_id=db_id,
                sql=generated_sql,
                status="BLOCKED_SECURITY",
                row_count=0,
                execution_time_ms=0.0,
                provider=provider_used,
                error=error_msg,
                verification_status="BLOCKED"
            )
            raise HTTPException(status_code=403, detail=f"Query Blocked by Security Guardrail: {error_msg}")

        audit = audit_sql(contract, sanitized_sql, schema, candidate=generated_sql)
        challenge = counterfactual.evaluate(contract, sanitized_sql, audit, schema)
        enabled = req.autoheal if req.autoheal is not None else not req.custom_sql
        repair = heal(req.question, contract, schema, generated_sql, (is_safe, sanitized_sql, error_msg),
                      audit, challenge, enabled=enabled)
        if repair.repair_status == "REPAIRED":
            sanitized_sql = repair.final_sql
            audit, challenge = repair.final_semantic_audit, repair.final_counterfactual
        csv_filter_unverified = (
            db_id.startswith("csv_") and not req.custom_sql and (contract.filters or contract.ambiguities)
            and audit.verdict != "ALIGNED"
        )
        if csv_filter_unverified or (enabled and (repair.repair_status in {"REPAIR_FAILED","TIMEOUT"} or
                          audit.verdict=="MISMATCH" or challenge["status"]=="COUNTEREXAMPLE")):
            reason = ("Please clarify the CSV filter column and value. The requested conditions could not be verified."
                      if csv_filter_unverified else repair.repair_reason)
            entry = record_audit_log(req.question, db_id, generated_sql, "WITHHELD", 0, 0, provider_used,
                verification_status="UNVERIFIED", verification_reason=reason, reliability_score=0,
                semantic_verdict=audit.verdict, counterfactual_status=challenge["status"], repair=repair.model_dump())
            response = QueryResponse(question=req.question,database_id=db_id,intent=intent,generated_sql=generated_sql,
                sanitized_sql=sanitized_sql,is_safe=True,columns=[],rows=[],row_count=0,execution_time_ms=0,
                natural_answer="Query withheld. "+reason,provider_used=provider_used,security=SecurityDetails(),
                verification=VerificationDetails(status="UNVERIFIED",grounded=False,reliability_score=0,
                    hallucination_risk_pct=100,hallucination_risk_level="CRITICAL",reason=reason,evidence=[]),
                trust_pipeline=[TrustPipelineStep(step_id=1,name="AutoHeal",status=repair.repair_status,description=reason),
                    TrustPipelineStep(step_id=2,name="Database Executed",status="SKIPPED",description="No accepted repair.")],
                verification_latency_ms=0,**semantic_fields(contract,audit,challenge),**repair.model_dump())
            return seal(response, schema, entry, req)
        # Only the accepted version (or the original in audit-only mode) reaches SQLite.
        exec_res = db_manager.execute_query(db_id, sanitized_sql)
        sanitized_sql = exec_res["query"]
        columns = exec_res["columns"]
        rows = exec_res["rows"]
        row_count = exec_res["row_count"]
        exec_time = exec_res["execution_time_ms"]
        check_cap(contract, audit, row_count, sanitized_sql)
        repair.final_semantic_audit = audit

        # Step 5: Grounded Answer Synthesis & Chart Recommendation
        if req.simulate_answer:
            # Allows simulating/testing hallucinated answers directly in testing/demo scenarios
            natural_answer = req.simulate_answer
        elif db_id.startswith("csv_") and row_count and contract.grouping:
            natural_answer = f"SQL returned **{row_count}** rows grouped by {columns[0]}."
        elif db_id.startswith("csv_") and row_count and not contract.aggregation and (
            contract.filters or audit.verdict != "ALIGNED"
        ):
            unit = "record" if row_count == 1 else "records"
            natural_answer = f"SQL returned **{row_count}** {unit}."
        else:
            natural_answer = ResultSummarizer.generate_summary(
                user_query=req.question,
                sql_query=sanitized_sql,
                columns=columns,
                rows=rows,
                intent=intent
            )

        chart_spec = ChartDetector.detect_and_build_chart(
            columns=columns,
            rows=rows,
            intent=intent
        )

        # Step 6: Grounding & Hallucination Prevention Verification Layer
        verification_data = AnswerVerifier.verify_answer(
            user_query=req.question,
            sql_query=sanitized_sql,
            columns=columns,
            rows=rows,
            row_count=row_count,
            generated_answer=natural_answer,
            database_id=db_id,
            provider="offline" if db_id.startswith("csv_") else req.provider,
            api_key=None if db_id.startswith("csv_") else req.api_key,
            model_name=req.model_name
        )

        gate(verification_data, audit, challenge)
        verification_obj = VerificationDetails(
            status=verification_data["status"],
            grounded=verification_data["grounded"],
            reliability_score=verification_data["reliability_score"],
            hallucination_risk_pct=verification_data["hallucination_risk_pct"],
            hallucination_risk_level=verification_data["hallucination_risk_level"],
            reason=verification_data["reason"],
            evidence=verification_data["evidence"],
            claims_breakdown=verification_data["claims_breakdown"],
            verification_latency_ms=verification_data["verification_latency_ms"],
            checks=verification_data["checks"]
        )

        db_uri = db_manager.databases[db_id]["uri"]
        claim_receipts = ClaimVerifier.verify_claims(
            db_uri=db_uri,
            sql_query=sanitized_sql,
            columns=columns,
            rows=rows,
            generated_answer=natural_answer,
            verification_data=verification_data,
        )
        integrity_lints = detect_integrity_lints(
            db_uri=db_uri,
            sql_query=sanitized_sql,
            rows=rows,
            columns=columns,
        )
        receipt_timestamp = datetime.now(timezone.utc).isoformat()
        canonical_receipt = json.dumps(
            {
                "question": req.question,
                "database": db_id,
                "sql": sanitized_sql,
                "rows": rows,
                "claims": claim_receipts,
                "timestamp": receipt_timestamp,
            },
            sort_keys=True,
            default=str,
            separators=(",", ":"),
        )
        receipt_hash = hashlib.sha256(canonical_receipt.encode("utf-8")).hexdigest()

        # Step 7: Build Complete Visual Trust Pipeline
        trust_pipeline = [
            TrustPipelineStep(
                step_id=1,
                name="Question Analyzed",
                status="SUCCESS",
                description=f"Extracted intent '{intent}' and schema target '{db_id}'."
            ),
            TrustPipelineStep(
                step_id=2,
                name="SQL Query Generated",
                status="SUCCESS",
                description=f"Generated schema-aware SQL via {provider_used}."
            ),
            TrustPipelineStep(
                step_id=3,
                name="SQL Security Verified",
                status="SAFE",
                description="Passed application-level SQL checks; enforce read-only access with database credentials and permissions as an additional security boundary."
            ),
            TrustPipelineStep(
                step_id=4,
                name="Database Executed",
                status="SUCCESS",
                description=f"Retrieved {row_count} rows in {exec_time} ms."
            ),
            TrustPipelineStep(
                step_id=5,
                name="Answer Supplied" if req.simulate_answer else "AI Answer Synthesized",
                status="SKIPPED" if req.simulate_answer else "SUCCESS",
                description="Reviewing a supplied answer." if req.simulate_answer else "Generated answer from returned rows."
            ),
            TrustPipelineStep(
                step_id=6,
                name="Hallucination Checked",
                status=verification_obj.status,
                description=f"Score: {verification_obj.reliability_score}/100 • {verification_obj.reason}"
            ),
            TrustPipelineStep(
                step_id=7,
                name="Final Response Delivered",
                status="VERIFIED" if verification_obj.grounded else "FLAGGED",
                description="Answer verified against actual database results." if verification_obj.grounded else "Warning: Answer contains unverified claims."
            )
        ]

        # Step 8: Record in Audit Log with Verification Telemetry
        entry = record_audit_log(
            question=req.question,
            database_id=db_id,
            sql=sanitized_sql,
            status="SUCCESS",
            row_count=row_count,
            execution_time_ms=exec_time,
            provider=provider_used,
            semantic_verdict=audit.verdict, counterfactual_status=challenge["status"], verification_status=verification_obj.status, repair=repair.model_dump(),
            reliability_score=verification_obj.reliability_score,
            verification_reason=verification_obj.reason,
            verification_latency_ms=verification_obj.verification_latency_ms
        )

        response = QueryResponse(
            question=req.question,
            database_id=db_id,
            intent=intent,
            entities=entities,
            sort_by=sort_by,
            generated_sql=generated_sql, **repair.model_dump(),
            sanitized_sql=sanitized_sql,
            is_safe=True,
            columns=columns,
            rows=rows,
            row_count=row_count,
            execution_time_ms=exec_time,
            natural_answer=natural_answer,
            chart=chart_spec,
            provider_used=provider_used,
            verification=verification_obj,
            security=SecurityDetails(),
            trust_pipeline=stages(trust_pipeline, contract, audit), **semantic_fields(contract, audit, challenge),
            verification_latency_ms=verification_obj.verification_latency_ms,
            aggregate=exec_res.get("aggregate"),
            claims=claim_receipts,
            integrity_lints=integrity_lints,
            receipt_hash=receipt_hash,
            receipt_timestamp=receipt_timestamp,
        )

        return seal(response, schema, entry, req)

    except QueryValidationError as error:
        record_audit_log(req.question, db_id, generated_sql, error.code, 0, 0, provider_used,
                         error=str(error), verification_status="SKIPPED", semantic_verdict=audit.verdict,
                         repair=repair.model_dump() if repair else None)
        raise
    except HTTPException:
        raise
    except Exception as e:
        record_audit_log(
            question=req.question,
            database_id=db_id,
            sql=generated_sql if 'generated_sql' in locals() else "",
            status="ERROR",
            row_count=0,
            execution_time_ms=0.0,
            provider=provider_used if 'provider_used' in locals() else "unknown",
            error="Query processing failed",
            repair=repair.model_dump() if repair else None,
            verification_status="ERROR"
        )
        raise HTTPException(status_code=500, detail="Query processing failed.")

@router.post("/verify", response_model=VerificationDetails)
async def verify_custom_answer(req: VerifyRequest):
    """
    Dedicated endpoint to verify any arbitrary answer against the database query result.
    Useful for testing hallucinated claims vs grounded answers.
    """
    db_id = req.database_id or settings.default_database_id
    if db_id not in db_manager.databases:
        raise HTTPException(status_code=404, detail=f"Database '{db_id}' not found.")
    
    schema = db_manager.introspect_schema(db_id)
    contract = await extract_intent(req.question, schema)
    # Generate or use provided SQL
    if req.sql:
        sql = req.sql
    else:
        nl_res = await NLToSQLEngine.generate_sql(req.question, db_id, provider="offline")
        sql = nl_res.get("sql", "")

    is_safe, sanitized_sql, err = QueryValidator.sanitize_and_validate(sql, tables=catalog(schema))
    if not is_safe:
        raise HTTPException(status_code=400, detail=f"Invalid SQL: {err}")

    audit = audit_sql(contract, sanitized_sql, schema, candidate=sql)
    exec_res = db_manager.execute_query(db_id, sanitized_sql)
    check_cap(contract, audit, exec_res["row_count"], sanitized_sql)
    verification = AnswerVerifier.verify_answer(
        user_query=req.question,
        sql_query=sanitized_sql,
        columns=exec_res["columns"],
        rows=exec_res["rows"],
        row_count=exec_res["row_count"],
        generated_answer=req.generated_answer,
        database_id=db_id
    )

    gate(verification, audit, counterfactual.evaluate(contract, sanitized_sql, audit, schema))
    return VerificationDetails(
        status=verification["status"],
        grounded=verification["grounded"],
        reliability_score=verification["reliability_score"],
        hallucination_risk_pct=verification["hallucination_risk_pct"],
        hallucination_risk_level=verification["hallucination_risk_level"],
        reason=verification["reason"],
        evidence=verification["evidence"],
        claims_breakdown=verification["claims_breakdown"],
        verification_latency_ms=verification["verification_latency_ms"],
        checks=verification["checks"]
    )

@router.post("/semantic-audit", response_model=QueryResponse)
async def semantic_test(req: QueryRequest):
    """Controlled comparison only. Candidate SQL runs only on isolated synthetic fixtures."""
    db_id = req.database_id or settings.default_database_id
    if db_id not in db_manager.databases:
        raise HTTPException(404, "Unknown database.")
    schema = db_manager.introspect_schema(db_id)
    contract = await extract_intent(req.question, schema, req.use_ollama_intent)
    valid, sql, error = QueryValidator.sanitize_and_validate(req.custom_sql, tables=catalog(schema))
    if not valid:
        raise HTTPException(403,error)
    audit = audit_sql(contract, sql, schema, candidate=req.custom_sql)
    challenge = counterfactual.evaluate(contract, sql, audit, schema)
    repair = heal(req.question, contract, schema, req.custom_sql, (valid,sql,error), audit, challenge,
                  enabled=bool(req.autoheal))
    entry = {"status": "SYNTHETIC_ONLY"}
    if req.autoheal:
        entry = record_audit_log(req.question, db_id, repair.final_sql, "SYNTHETIC_ONLY", 0, 0, "controlled",
            verification_status="SKIPPED", semantic_verdict=repair.final_semantic_audit.verdict,
            counterfactual_status=repair.final_counterfactual["status"], repair=repair.model_dump())
    reason = "Synthetic checks only. Source query execution and answer verification were skipped."
    response = QueryResponse(
        question=req.question, database_id=db_id, provider_used="controlled",
        generated_sql=req.custom_sql, sanitized_sql=sql, is_safe=True,
        columns=[], rows=[], row_count=0, execution_time_ms=0,
        natural_answer=reason, security=SecurityDetails(),
        verification=VerificationDetails(
            status="SKIPPED", grounded=False, reliability_score=0, reason=reason,
            hallucination_risk_pct=None, hallucination_risk_level=None,
        ),
        trust_pipeline=[
            TrustPipelineStep(step_id=1, name="Synthetic checks",
                              status=repair.final_counterfactual["status"],
                              description=repair.final_counterfactual["reason"]),
            TrustPipelineStep(step_id=2, name="Source execution", status="SKIPPED", description=reason),
        ],
        verification_latency_ms=0,
        **semantic_fields(contract, repair.final_semantic_audit, repair.final_counterfactual),
        **repair.model_dump(),
    )
    return seal(response, schema, entry, req)

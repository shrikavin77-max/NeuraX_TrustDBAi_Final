"""Offline comparison on shipped sample schemas. Run from repository root."""
import asyncio
from collections import Counter
import json
from math import ceil
from pathlib import Path
import platform
from statistics import median
from time import perf_counter

from app.api.routes_query import QueryRequest, process_question
from app.config import settings
from app.core.benchmark import evaluate_labeled_cases
from app.core.database_manager import db_manager
from app.core.evidence_dna import verify, public_info
from app.core.intent_contract import catalog, extract_intent
from app.core.query_validator import QueryValidator
from app.core.sql_auditor import audit_sql
from app.core.summarizer import ResultSummarizer
from app.sample_data.init_databases import init_all

ROOT = Path(__file__).resolve().parent.parent
MODES = ["Conventional","Static","Full"]

def source(db, sql, schema):
    safe, text, reason = QueryValidator.sanitize_and_validate(sql, tables=catalog(schema), default_limit=settings.max_query_rows)
    if not safe:
        raise ValueError(reason)
    return db_manager.execute_query(db,text), text

def matches(case, expected, actual):
    def values(result):
        rows = [tuple(row[k] for k in result["columns"]) for row in result["rows"]]
        return rows if case["category"] in ("limit","direction") else Counter(rows)
    return (len(expected["columns"]) == len(actual["columns"]) and values(expected)==values(actual)
            and not any(t["name"]=="Database Executed" and t["status"]=="SKIPPED" for t in actual["trust_pipeline"]))

async def measure(case):
    db, q, sql = case["database"], case["question"], case["candidate"]
    schema = db_manager.introspect_schema(db)
    expected = source(db,case["reference"],schema)[0] if case["reference"] else None
    item = dict(case, times={}, decisions={})
    for mode in MODES:
        start = perf_counter()
        if mode != "Full":
            schema = db_manager.introspect_schema(db)
            contract = await extract_intent(q,schema) if mode=="Static" else None
            result, text = source(db,sql,schema)
            audit = audit_sql(contract,text,schema,candidate=sql) if contract else None
            ResultSummarizer.generate_summary(q,text,result["columns"],result["rows"],"Data Retrieval")
            decision = audit.verdict if audit else "ACCEPT"
        else:
            r = (await process_question(QueryRequest(database_id=db,question=q,custom_sql=sql,autoheal=True,provider="offline"))).model_dump()
            audit = r["original_semantic_audit"] or r["semantic_audit"]
            cf = (r["original_counterfactual"] or r["counterfactual"])["status"]
            decision = audit["verdict"]
            if cf=="COUNTEREXAMPLE":
                decision="MISMATCH"
            elif decision=="ALIGNED" and cf!="PASSED":
                decision="ABSTAIN"
        item["times"][mode] = round((perf_counter()-start)*1000,3)
        item["decisions"][mode] = {"ALIGNED":"ACCEPT","ACCEPT":"ACCEPT","MISMATCH":"FLAG"}.get(decision,"ABSTAIN")
    if not verify(r["evidence_dna"],public_info()["public_key"])["valid"]:
        raise ValueError("Invalid receipt")
    item.update(synthetic=cf, repair=r["repair_status"], final_sql=r["final_sql"],
                answer=r["verification"]["status"], match=matches(case,expected,r) if expected else None)
    return item

def rate(a,b):
    return round(a/b,4) if b else None

def metrics(rows,mode):
    c=Counter((r["error"],r["decisions"][mode]) for r in rows if r["error"] is not None)
    tp,fp,tn,fn = c[True,"FLAG"],c[False,"FLAG"],c[False,"ACCEPT"],c[True,"ACCEPT"]
    n=sum(c.values())
    decisive=tp+fp+tn+fn
    times=sorted(r["times"][mode] for r in rows)
    return dict(TP=tp,FP=fp,TN=tn,FN=fn,abstained=n-decisive,coverage=rate(decisive,n),
                abstention=rate(n-decisive,n),precision=rate(tp,tp+fp),recall=rate(tp,tp+fn),
                specificity=rate(tn,tn+fp),F1=rate(2*tp,2*tp+fp+fn),FPR=rate(fp,tn+fp),FNR=rate(fn,tp+fn),
                detection=rate(tp,tp+fn+c[True,"ABSTAIN"]),acceptance=rate(tn,tn+fp+c[False,"ABSTAIN"]),
                median=round(median(times),3),p95=times[ceil(.95*len(times))-1],maximum=max(times))

async def main():
    init_all()
    cases=json.loads((ROOT/"backend/cases-v1.json").read_text())
    rows=[await measure(c) for c in cases]
    bad=[r for r in rows if r["error"]]
    repaired=[r for r in rows if r["repair"]=="REPAIRED"]
    summary={mode:metrics(rows,mode) for mode in MODES}
    claims=[]
    generation=[]
    for i in range(0,60,12):
        case=cases[i+6]
        db,q=case["database"],case["question"]
        oracle=source(db,case["reference"],db_manager.introspect_schema(db))[0]
        result=(await process_question(QueryRequest(question=q,database_id=db,provider="offline",autoheal=False))).model_dump()
        generation.append(dict(question=q,database=db,sql=result["generated_sql"],match=matches(case,oracle,result)))
        value=next(iter(oracle["rows"][0].values()))
        for error in (True,False):
            claims.append(dict(question=q,sql=case["reference"],columns=oracle["columns"],rows=oracle["rows"],
                               answer=f"The average is {value+1000 if error else value}.",expected_hallucination=error))
            probe=await process_question(QueryRequest(question=q,database_id=db,provider="offline",
                                        custom_sql=case["reference"],simulate_answer=claims[-1]["answer"],autoheal=False))
            claims[-1]["verdicts"]=[c["verdict"] for c in probe.model_dump()["claims"]]
    claim_results=evaluate_labeled_cases(claims)
    claim_results["inputs"]=claims
    counts=dict(cases=len(rows),wrong=len(bad),accepted_repairs=len(repaired),
        repaired_errors=sum(r["match"] and r["error"] is True for r in repaired),
        incorrect_accepted=sum(r["match"] is False for r in repaired),
        additional_flags=sum(r["decisions"]["Static"]!="FLAG" and r["synthetic"]=="COUNTEREXAMPLE" for r in bad),
        synthetic_status=dict(Counter(r["synthetic"] for r in rows)),repair_status=dict(Counter(r["repair"] for r in rows)))
    counts["contradictions"] = sum("CONTRADICTED" in c["verdicts"] and c["expected_hallucination"] for c in claims)
    counts["false_contradictions"] = sum("CONTRADICTED" in c["verdicts"] and not c["expected_hallucination"] for c in claims)
    report=dict(version=1,mode="offline",host=[platform.platform(),platform.processor(),platform.python_version()],
                counts=counts,summary=summary,claims=claim_results,generation=generation,results=rows)
    path=ROOT/"frontend/evaluation.json"
    path.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(counts,summary,claim_results["confusion_matrix"],[g["match"] for g in generation])
    lines=["# Evaluation v1","",", ".join(report["host"])+". Offline, sequential, in process. Timings in ms including all 77 cases.",
           "", "|Metric|Conventional|Static|Full|","|---|---:|---:|---:|"]
    for key in summary["Full"]:
        lines.append("|"+key+"|"+"|".join(str(summary[m][key]) for m in MODES)+"|")
    lines.extend(["",f"Added synthetic flags on errors {counts['additional_flags']}/{len(bad)}. Repaired with sample match {counts['repaired_errors']}/{len(bad)}. Wrong sample output among accepted repairs {counts['incorrect_accepted']}/{len(repaired)}.",
                  f"Offline generation sample matches {sum(g['match'] for g in generation)}/5. Claims flagged among contradictions {claim_results['confusion_matrix']['true_positive']}/5, among supported {claim_results['confusion_matrix']['false_positive']}/5.",
                  f"Explicit contradictions {counts['contradictions']}/5 incorrect and {counts['false_contradictions']}/5 supported.",
                  "", "Synthetic outcomes "+str(counts["synthetic_status"]), "Repair outcomes "+str(counts["repair_status"]),
                  "", "See methodology.md for denominators, limitations and reproduction. Individual records in frontend/evaluation.json."])
    (ROOT/"docs/benchmark.md").write_text("\n".join(lines)+"\n",encoding="utf8")

if __name__=="__main__":
    asyncio.run(main())

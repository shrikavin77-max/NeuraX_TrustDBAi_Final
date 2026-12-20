# NEURA-X 2.0 · Grand Finale release

**FINALE READY WITH DOCUMENTED LIMITATIONS**

GPT-6 Codex. Local implementation for HackWithAmyPo Finale, December 21, 2026. All required demonstration gates passed on this Windows environment. No remote publication or active branch replacement.

## Checkpoints and files

- Milestone zero preserved the pre-existing Phase 1–6 work based on cc0382a in codex/phase6-complete at d7ec464. 202 tests passed. See baseline.md and screens/before.png.
- Phase 7, codex/finale-ui at f41887c, added the shell, query trace, studio views, evidence inspection, history filters and Edge harness.
- Phase 8, codex/finale-offline at 26653f1, added the benchmark, offline assets, key setup, request limits and performance changes.
- Phase 9, codex/finale-release, contains the guided run, startup scripts, independent pinned-key check, documentation, final fixtures and backup. Use `git log -1 codex/finale-release` for its object ID. The original working branch and index remain separate. Use the release branch when transferring a committed copy.

Modified .gitignore, README.md, frontend/app.js, frontend/index.html, backend/app/main.py, backend/app/api/routes_query.py and backend/app/core/nl_to_sql.py relative to the baseline.

Created frontend/finale.js, finale.css, arena.js, evaluation.json and vendor/ including notices. Added package.json, package-lock.json and tools/browser.cjs, bundle.cjs, input.css and identity.ps1. Added backend/app/core/request_limits.py, backend/tests/test_finale.py and backend/{dataset_v1.py,cases-v1.json,evaluate.py,reproduce.py,profile_demo.py,launch.py}. Added start_neurax.bat and setup_neurax.bat. New release documentation and captures live in docs/ and the presentation fallback in demo-backup/.

## Operating the build

Run `.\start_neurax.bat` from the prepared checkout. On a new Windows checkout with Python 3.11, first run `.\setup_neurax.bat` online. Wait for the local health check, select Grand Finale demo on Overview and follow finale-demo-script.md. Stop with Ctrl+C. README.md includes the API and independent CLI procedure.

The dark-first UI uses a responsive rail, actual API health and provider settings, recorded activity, expandable backend diagnostics, synthetic witness comparison, repair diff and evidence chain. Exports disclose readable data. Browser signature checks and independent CLI chain checks are distinct. Query payload limits and sanitized request validation supplement read-only execution. A configured signing identity survived a separate-process verification test. History stays in memory to avoid retaining SQL and repair traces on disk. See methodology.md for key setup and retention.

## Results

Offline v1 includes 77 candidates on five sample databases. Of 38 errors, conventional execution flagged 0, static verification flagged 36 and full verification flagged 37. Full TP 37, FP 1, TN 36, FN 0 on decisive labels. Two of 76 labeled inputs abstained, plus one ambiguous case outside the binary denominator. This yields 97.37% decisive coverage, 97.37% precision, 100% decisive recall and 98.67% F1. Detection across all errors was 37/38. Correct acceptance was 36/38. One additional precision error came from synthetic testing. Two synthetic outcomes were inconclusive and three skipped.

AutoHeal reached sample-equivalent outputs for 31/38 errors. Zero of 31 accepted repairs disagreed with reference results on this data. This does not establish equivalence on unseen data. On separate probes, offline generation matched 1/5 average queries under strict comparison. Review flagged 5/5 wrong and 5/5 supported scalar claims. Explicit contradiction detection was 0/5. Do not present review as contradiction detection.

|Offline local path, 77 timings|Median ms|p95 ms|Max ms|
|---|---:|---:|---:|
|Conventional|22.779|31.257|93.720|
|Static|26.178|34.284|38.124|
|Full|53.074|71.239|79.399|

On the Ryzen 5 8645HS, separate 30-request warm attendance runs measured median 115.012 ms before and 68.780 ms after removing repeated schema work in offline generation. No verification result caching. See benchmark.md, methodology.md and frontend/evaluation.json for denominators and reproducibility.

## Test and presentation record

All 206 pytest cases passed in 12.95 seconds, including the original 202. The local browser completed the guide with external page requests blocked, exercised receipt imports and error recovery and checked four viewport sizes. See test-report.md for intermediate failures, resolved issues, warnings and unexecuted checks. The startup check excludes launching a desktop browser. The guided sequence ran separately in Edge. Full screen-reader, long natural-language stress and physical device testing remain outstanding.

See screens/ for real captures, example/ for the attendance receipt and public key, architecture.md for nine diagrams, finale-pitch.md for ten slides, finale-demo-script.md for both pitch lengths, and judge-qa.md for 32 questions. The presentation backup omits private keys and uploaded records. Optional slide binaries and video were deferred in favor of portable Markdown and actual screenshots. Other limitations include local single-user operation, volatile history, finite SQL coverage, partial lineage and no cloud benchmark.

|Feature|Implementation status|Testing status|Known limitation|Finale readiness|
|---|---|---|---|---|
|Core regression|Preserved|206 passed|Deprecation warning|Pass|
|Startup and five databases|Windows launcher and idempotent samples|Health and five reads passed|Requires prepared environment|Pass|
|Workspace|Offline question and trace|Edge passed|Generation coverage varies|Pass|
|Counterfactual and AutoHeal|Isolated trials and bounded repair|Witness and replay passed|Finite worlds|Pass|
|Evidence DNA|Signed chain and key export|Browser, CLI and restart passed|Key trust is external|Pass|
|Offline flagship|Local assets and rule engine|Blocked-network Edge passed|Optional providers excluded|Pass|
|Security regressions|Read controls and bounded requests|Suite passed|Single-user prototype|Pass|
|Evaluation|Three paths and separate probes|Reproduction passed|Internal templates and weak scalar attribution|Pass|
|Browser reliability|Four viewport checks|No blocking errors|Edge only|Pass|
|Startup documentation|README and demo instructions|Commands checked locally|Clean second host untested|Pass|

# NEURA-X 2.0 · Royal Edition

**Don't just get answers. Get proof.**  
TrustDB AI · HackWithAmyPo Finale · December 21, 2026

A database will happily round an average the user wanted exactly. NEURA-X translates questions into SQL, independently extracts intent, challenges the query on isolated data, attempts bounded repairs and signs the evidence behind an answer.

![Royal Edition](docs/royal/dark-overview.png)

[Ivory and gold](docs/royal/light-overview.png) · [Royal Edition report](docs/royal-edition-report.md) · [Screenshot gallery](docs/royal/index.md)

## Conversations and voice

Choose New conversation to start a thread for the selected database. The saved-chat checkbox is on by default. Saved questions, results, SQL, verification details and complete receipts live in IndexedDB for this browser profile and origin. Turn off saving before the first question for temporary chats. Use Search conversations to find, pin, rename or delete threads. Audit History is a separate, volatile server log. Clear it separately. Avoid sensitive data on shared profiles.

Enter sends and Shift+Enter adds a line. Refine question lets you edit an earlier request. A supported top-N change displays the expanded question before submission. Other requests are independent. Stop waiting cancels the browser request and the server may finish its work.

NEURA-X Voice requires an explicit Start recording action. Browser recognition can use an external service. Review the transcript before submitting. Local system voices enable Read aloud where available. Typed queries remain the offline fallback.

## Windows quick start

Install Python 3.11 via the Windows Python launcher or put Python 3.11 on PATH. Use the two batch files in the project root.

1. Run `.\setup_neurax.bat` once with internet access. This creates or reuses .venv, installs backend/requirements.txt and checks startup.
2. For each launch run `.\start_neurax.bat`. It checks dependencies, reuses a matching live instance or starts the server with missing samples initialized, waits for health and opens [the local workspace](http://127.0.0.1:8000). If the browser stays closed, open the link manually. API documentation is at [localhost](http://127.0.0.1:8000/docs). Keep the terminal open. Ctrl+C stops the server. Use `.\start_neurax.bat --check` to check health without opening a browser. It leaves an existing instance running.

Use modern Edge or Chrome and the offline provider. Local scripts, CSS, system fonts, SQLite, inference rules, evaluation results and signing operate without venue internet. Optional Gemini, OpenAI, Ollama and voice services require separate configuration or connectivity. Use typed input for the offline path. Node is only needed to rebuild or test the frontend.

## Three-minute walkthrough

Choose **Grand Finale demo** on Overview. Inspect the college attendance answer and SQL. Choose **Challenge** to inspect the current query, **Repair** to review whether a fix was needed, then **Receipt** to verify the signed Ask result. **Evaluate** opens an independent benchmark. For a separate e-commerce example, select **Demo Scenarios** in Challenge, then **Audit candidate** and **Audit and Repair**. Receipt now shows the signed synthetic audit. Select **Current Query** to return to the original conversation. See the [script](docs/finale-demo-script.md) and [pitch](docs/finale-pitch.md).

![Isolated precision challenge](docs/royal/light-lab.png)

The five sample IDs are college_records, ecommerce_store, healthcare, hospital_records and banking_finance. Database Manager shows schema and accepts validated UTF-8 CSV files up to 10 MiB. Use sample data for presentations. Imported databases persist locally.

## System and repository

React 18, Tailwind and Chart.js under frontend/ call FastAPI under backend/app/api. SQLGlot, SQLite, SQLAlchemy, Python checks and cryptography live in backend/app/core. Sample initialization lives in backend/app/sample_data. Tests live in backend/tests. See [nine architecture diagrams](docs/architecture.md) and [Evidence DNA](docs/evidence-dna.md).

Question → contract and SQL → safety validation → static checks → isolated tests → optional repair and recheck → permitted read → claim checks → signed decision. Unsupported checks may abstain. A signed receipt can document an unverified answer.

## Local API

- GET /health and GET /api/databases. GET /api/databases/{database_id}/schema returns catalog details.
- POST /api/query with `{"question":"Who has the highest attendance?","database_id":"college_records","provider":"offline"}` returns SQL, results, checks and evidence. Custom SQL defaults to audit only. Set autoheal explicitly to enable repair.
- POST /api/query/semantic-audit with question, database_id, custom_sql and optional autoheal runs the isolated lab.
- POST /api/databases/upload-csv accepts multipart file. GET and DELETE /api/history inspect and clear server history.
- GET /api/query/evidence/key exports public metadata. POST /api/query/evidence/verify checks a receipt against this server. GET /openapi.json lists the full contract.

For independent verification obtain the trusted public key separately. Test the included example with

```powershell
.venv\Scripts\python backend\app\core\evidence_dna.py docs\example\receipt.json --key docs\example\public.json
```

The bundled pair illustrates compatibility. A key received alongside an untrusted receipt needs separate authentication. New local receipts use a persistent identity. Receipts issued with an earlier temporary identity require its original trusted public key. See [key setup and security](docs/methodology.md).

## Measurement and development

On 77 internal offline cases, conventional execution flagged 0/38 errors, static verification 36/38 and full verification 37/38. Full verification flagged one correct query, abstained on two labeled cases and repaired 31/38 errors to sample matches. Median full time was 75.793 ms. Offline generation matched 5/5 strict average references. Scalar probes drew review flags for all ten answers and zero explicit contradiction verdicts. Read [results](docs/benchmark.md) and [methodology](docs/methodology.md) before interpreting rates.

```powershell
.venv\Scripts\python -m pytest -q
.venv\Scripts\python backend\reproduce.py
npm.cmd ci --ignore-scripts
node tools/bundle.cjs
node tools/engraving.cjs
node tools/browser.cjs
node tools/royal.cjs
node tools/royal.cjs --interactions
node tools/contact.cjs
```

The browser checks require Edge and a free loopback port 8149. Run sequentially. They regenerate captures and a sample receipt pair under docs/royal, keeping the pre-Royal materials intact. The benchmark rewrites timing artifacts. Bundle licenses are in frontend/vendor.

## Operating limits

Use this single-user prototype on trusted loopback. SQLite source queries are read-only with limits and deadlines. Server history is volatile. Evidence contains readable data and column lineage may stop at result cells. No enterprise access control or comprehensive security certification. Finite trials and heuristic claims can fail. Future work includes independent corpora, stronger scalar and join support, tenant controls and managed signing identities.

[Release report](docs/final-release-report.md) · [Judge questions](docs/judge-qa.md) · [Fallback material](demo-backup/)

## Hosted demonstration

The [GitHub repository](https://github.com/shrikavin77-max/NeuraX_TrustDBAi_Final) includes a Render Blueprint for one Free Python web service. Import the repository and main branch as a Blueprint in Render. Review the plan before applying it. FastAPI serves both the Royal Edition and its API from the same HTTPS origin. Render routes traffic to the service port and checks /health.

Public demo mode uses six synthetic databases including a fictional section roster. It disables database connections, uploads, server audit history and provider changes. The offline provider remains available. Conversations are stored in the visitor's browser. Use the desktop launchers for local files and other providers.

The Blueprint generates NEURAX_RECEIPT_KEY as a durable environment secret. For manual setup, use a private base64-encoded 32-byte Ed25519 seed in the host's secret manager. Keep the secret across redeployments. Desktop installs create a protected key under the current user's local application state directory. NEURAX_KEY_DIR can point to a private directory on an atomic-rename or hard-link capable local filesystem. Do not place this directory under a public or shared folder. On Windows, use a directory with access restricted to the current user and system administrators.

[GitHub Pages](https://shrikavin77-max.github.io/NeuraX_TrustDBAi_Final/) serves the static project overview. [Open the live Render demo](https://neurax-royal-demo.onrender.com/). The Free instance can take time to wake up. [Deployment report](docs/production-deployment-report.md)

# Royal Edition production deployment

## Architecture and status

Render Free is the selected demo plan. The repository includes a Blueprint to build the Python service and serve the approved Royal Edition and FastAPI from one HTTPS origin. The health path is /health. No paid resource was authorized or purchased.

The public URL, hosted health check, online browser checks, hosted restart and observed cold-start time are pending Render account connection and deployment. GitHub Pages remains the static project overview.

Render Free uses ephemeral local storage and sleeps after inactivity. Render documents a wake-up delay of about a minute. This delay has not been measured for NEURA-X. The application re-creates sample databases as needed and uses a persistent environment secret for signing, independent of the disk.

## Local validation

- The isolated release checkout passed 217 Python tests. The added tests restart the service in separate Python processes, confirm the same key ID and original receipt validation, reject tampering, compare the source database hash, test four concurrent initializers and fail on a corrupted private file without replacing it.
- Configured signing keys take priority. The public profile refuses to start with a missing or invalid key. A receipt issued with the old temporary identity needs that identity's original trusted public key.
- The public-profile integration test verified all six sample databases with SQLite integrity and foreign-key checks. It checked the synthetic sixth dataset through the query API, verified static assets and confirmed that provider overrides, connection settings, uploads and shared audit records are unavailable.
- The local sixth database is a user upload with unknown provenance. The seven-row AI DS table passed SQLite integrity and foreign-key checks. It stays local. The hosted substitute has three fictional section records, separate from the original. The hosted seeds also replace the legacy section staffing rows and use reserved-domain student and customer contact details. Local data is preserved.
- The offline Edge walkthrough and interaction suite passed in both themes, including the guided demo, chat management, responsive layouts, and voice permission fallback. Physical microphone recognition was outside the test coverage.
- The hosted profile runs without external AI keys. The OpenAI adapter fell back to offline SQL in controlled simulations of missing credentials, HTTP 429, connection failure and timeout. Live external provider quota and microphone recognition were outside the test coverage.
- A valid signature establishes integrity and authenticity under the trusted key. It does not establish factual correctness outside the tested scope.
- The latest evaluation is the checked-in 77-case run. It recorded 37/38 faulty SQL detections and 31/38 sample-matching repairs. This release does not claim new performance measurements.

## Counterfactual and AutoHeal

Each row below was checked through the semantic-audit API with repair disabled and enabled. The engine evaluated its contract independently on isolated fixtures. Each accepted repair took one attempt and returned ALIGNED and PASSED, with status REPAIRED. These outcomes describe synthetic reverification.

| Question and candidate | Original semantic verdict | Synthetic input and witness | Repaired SQL |
|---|---|---|---|
| Show completed orders · `SELECT * FROM orders` | MISMATCH | IDs 1–12, with Completed IDs 2, 5, 8 and 11. At index 0 the oracle expected order 2 (Completed). Candidate returned order 1 (Other0). | `SELECT * FROM orders WHERE "status" = 'Completed' LIMIT 100` |
| Average price of products · `SELECT ROUND(AVG(price), 0) FROM products` | ALIGNED | Twelve prices from 1.125 through 12.125 in one-unit steps. Their exact mean is 6.625. Candidate returned 7.0. | `SELECT AVG(price) FROM products LIMIT 100` |
| Average price of products · `SELECT SUM(price) FROM products` | MISMATCH | Same twelve prices. Oracle expected 6.625. Candidate returned their sum, 79.5. | `SELECT AVG("price") FROM products LIMIT 100` |

## Release references

[GitHub Actions](https://github.com/shrikavin77-max/NeuraX_TrustDBAi_Final/actions/runs/50635773426) recorded 217 passing tests on the production configuration commit. The next commit corrects the unrepaired SQL display label and updates these validation notes.

The Git commit containing this file identifies the production preparation release. See [main](https://github.com/shrikavin77-max/NeuraX_TrustDBAi_Final/tree/main) and its [GitHub Actions runs](https://github.com/shrikavin77-max/NeuraX_TrustDBAi_Final/actions). The pre-production fallback remains available at `cc2fa90`.

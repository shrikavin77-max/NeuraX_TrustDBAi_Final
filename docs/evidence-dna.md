# Evidence DNA v1

The query endpoint returns an evidence_dna envelope. The payload is a JSON string so a browser can preserve exact signed bytes across file downloads. The second field is a Base64 Ed25519 signature over the UTF-8 payload. Additional envelope fields are rejected.

## Check a receipt

1. Run a query, open Evidence DNA and select Verify signature.
2. Save the receipt. Save the public key separately from a server you trust. Keep the original key or its trusted fingerprint independently of the receipt.
3. To check a file locally in the browser, select Verify saved file. The browser fetches the current public key and checks the signature locally. It does not upload the selected file.
4. To verify every chain link and the signature offline, run this command from the repository root with the actual paths.

    .venv\Scripts\python.exe backend\app\core\evidence_dna.py receipt.json --key trusted-public-key.json

The verifier exits with code 0 for AUTHENTIC and 1 for verification failure. No database access is required. The API also accepts the envelope at POST /api/query/evidence/verify. GET /api/query/evidence/key returns the current public key and SHA-256 fingerprint.

## Key lifetime and trust

By default each server process generates an in-memory key. Restarts, reloads and multiple workers can change the key. A saved receipt remains checkable offline with its original trusted public key. For persistent identity, provision NEURAX_RECEIPT_KEY through server-side secret management before startup. The value is a Base64 encoding of 32 random bytes for an Ed25519 private key. Use the same protected key across workers. Keep previous public keys after rotation. Keep private keys out of the repository and client.

A key obtained from the same untrusted source as a receipt cannot independently identify its issuer. The server's clock supplies the timestamp. The signature authenticates a recorded run, including any recorded failures. It cannot prove that the underlying records were correct or that the database has remained unchanged.

## Contents

The header identifies the version, unique receipt, signing key and issue time. Each stage has a SHA-256 digest covering its name, data and previous digest, starting with the header digest. Serialization uses the Python JSON encoder with sorted keys, ASCII escaping, compact separators and finite numbers. The final digest is the evidence root stored with the receipt ID in in-memory history.

Stages cover the request, schema metadata, intent, SQL candidate, security, original checks, repair attempts, final checks, execution, answer, claims and decision. Execution records include the actual SQL, output columns, returned rows and their hashes. Claim cell offsets start at zero. The UI displays one-based row numbers. Directly projected primary keys are recorded where identifiable. Aggregate outputs identify source expressions and columns without claiming individual input rows. A skipped execution has no executed SQL. Audit-only synthetic tests and requests rejected before a query response do not issue this receipt.

Treat files as sensitive. They contain the question, SQL, returned records, answer and diagnostic evidence in readable form. Signing does not encrypt data. The legacy receipt_hash remains in the response for existing consumers.

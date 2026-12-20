# How an answer acquires evidence

## 1 · System

```mermaid
flowchart LR
  Browser[React workspace] --> API[FastAPI]
  API --> Query[Query service]
  API --> Catalog[Database manager]
  Query --> Catalog
  Query --> Proof[Evidence DNA]
  Query --> Log[Volatile audit log]
  Proof --> Browser
```

## 2 · Question lifecycle

```mermaid
flowchart TD
  Q[Question and schema] --> I[Intent]
  Q --> SQL[Provider or custom candidate]
  SQL --> V{Policy permits read}
  V -->|No| Reject
  V -->|Yes| A[Static audit]
  I --> A
  A --> C[Synthetic evaluation]
  C --> R[Repair decision]
  R -->|Withheld| Receipt
  R -->|Permitted| E[Execute read only]
  E --> Summary --> Claims --> Receipt
  SQL -->|Out of scope| Receipt
```

Custom SQL defaults to audit only. An audit warning can coexist with results. With AutoHeal enabled, unresolved mismatches, counterexamples and failed repairs can withhold execution. Inspect the execution stage before interpreting zero rows.

## 3 · Intent Contract

```mermaid
flowchart LR
  Question --> Extract[Rules or optional Ollama]
  Schema --> Extract
  Extract --> Contract[Entities, measures, filters and order]
  Contract --> Complete{Enough information}
  Complete -->|No| Clarification
  Complete -->|Yes| Audit
```

The extractor never receives candidate SQL. Ambiguity and missing coverage constrain later verification. Shared schema and vocabulary can still cause correlated mistakes.

## 4 · Semantic SQL audit

```mermaid
flowchart LR
  SQL[Original and sanitized SQL] --> AST[SQLGlot structure]
  AST --> Compare[Compare operations and constraints]
  Contract --> Compare
  Compare --> Checks[Checks with fragments and verdict]
```

A matching reducer and column can conceal precision loss. Unsupported constructs including window ranking may be undecidable.

## 5 · Counterfactual testing

```mermaid
flowchart TD
  Schema --> Worlds[Boundary, permutation, duplicates, empty]
  Contract --> Worlds
  Worlds --> DB[Isolated SQLite]
  Candidate --> DB
  Worlds --> Python[Python evaluator]
  Contract --> Python
  Python --> Compare
  DB --> Compare
  Compare --> Result[Pass, witness or inconclusive]
```

Supported contracts cover bounded projections, numeric and date predicates, aggregation, ranking and selected joins. The Python evaluator uses candidate output binding but derives operations from the contract. Skipped trials are separate. A finite pass cannot establish equivalence for every input.

## 6 · Repair

```mermaid
flowchart LR
  Failure --> Plan[Contract and witness]
  Plan --> Candidate[Bounded rewrite]
  Candidate --> Policy[Revalidate security]
  Policy --> Audit[Reaudit semantics]
  Audit --> Run[Replay and holdout]
  Run -->|Resolved| Accept
  Run -->|Budget remains| Plan
  Run -->|Unresolved| Abstain
  Plan -->|Unsupported| Abstain
```

At most three attempts, with a configurable time budget and duplicate rejection. Failed proposals remain in the trace.

## 7 · Evidence DNA

```mermaid
flowchart LR
  Header --> Chain[Linked SHA-256 stages]
  Chain --> Payload[Serialized evidence and root]
  Payload --> Sign[Ed25519 signature]
  Sign --> File[Complete receipt]
  File --> CLI[Recompute chain and verify]
  Public[Trusted public key] --> CLI
  Public --> Browser[Browser signature check]
  File --> Browser
```

Stages in order are request, schema, intent, candidate, security, original audit, repair, final audit, execution, answer, claims and decision. Result hashes protect the recorded rows. References can stop at result cells, a result set or unresolved lineage. Source columns do not establish physical source-row identity. The operator must independently trust the key.

## 8 · Data boundaries

```mermaid
flowchart LR
  Upload[Validated CSV] --> Import[Dedicated import database]
  Read[Validated SELECT] --> Guard[SQLite read-only URI, authorizer, deadline and cap]
  Guard --> Samples
  Guard --> Import
  Trial[Generated fixtures] --> Memory[Disposable SQLite]
  Audit --> RAM[Process memory]
```

Import writes are isolated from source execution. Default row cap 100 and query deadline 10 seconds. Local administrators still control the files. Remote connections require independent permissions and have different enforcement.

## 9 · Offline path

```mermaid
flowchart LR
  Edge --> Local[Loopback server]
  Local --> Assets[Local React, Chart.js, CSS and JSON]
  Local --> Rules[Offline engine]
  Rules --> Checks[Local validation, trials and claims]
  Checks --> SQLite
  Checks --> Signer[Local signing key]
```

Use the offline provider and keyboard input. Optional cloud models, speech services and interactive third-party API documentation are outside the tested offline path.

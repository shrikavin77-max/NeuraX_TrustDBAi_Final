# Technical questions from judges

1. **What changes compared with ordinary Text-to-SQL?** We inspect intent, test behavior on synthetic inputs and preserve claim-level evidence after controlled execution.
2. **How independent is the contract?** The extractor sees the question and schema before candidate generation. Offline it uses rules. Both paths share schema assumptions.
3. **What if the contract is wrong?** Verification can reinforce the wrong interpretation. Inspect the contract, clarify the question and rerun.
4. **How do you make worlds?** Build disposable SQLite tables from schema metadata and generate boundary, permutation, duplicate and empty fixtures. Repairs add holdout data.
5. **Where does expected output come from?** Python applies supported contract operations to generated rows. Candidate SQL runs separately in SQLite.
6. **How do you avoid circular checks?** The candidate helps bind output positions. Its predicates and reducers do not define the oracle. Shared extraction errors remain possible.
7. **Can trials prove arbitrary SQL correct?** No. One counterexample is decisive under the assumed contract. A finite pass covers just those inputs.
8. **What about unsupported SQL?** Unsafe operations are rejected. Safe but unsupported semantics may produce unverified results, skipped trials or abstention.
9. **How do you avoid false confidence?** Display skipped and inconclusive outcomes, separate signature status and expose witnesses. Heuristic checks still make mistakes.
10. **How are repairs chosen?** Bounded structural rules target detected differences such as precision loss. Unsupported rewrites can abstain.
11. **How are repairs rechecked?** Run validation, semantic comparison and synthetic replay with holdout, preserving previous attempts. There are at most three attempts.
12. **What protects source execution?** Restricted SQL, default limits, SQLite read-only access, authorizer and deadline. Import writes use a dedicated file.
13. **What if “best” is ambiguous?** Ask which measure matters. The benchmark retains this case without inventing a binary label.
14. **Can wrong source data pass?** Yes. Attribution is relative to returned records. Data quality requires independent controls.
15. **What is the score?** A heuristic assembled from verification checks with semantic constraints. It is not a calibrated probability.
16. **How do you address injection?** Parse a single permitted read statement, restrict referenced objects and functions and enforce database permissions. This is defense in depth.
17. **Why SHA-256?** It binds recorded stage content to its predecessor so the verifier can recompute the chain.
18. **Why Ed25519?** A verifier can authenticate a receipt with only a trusted public key using standard libraries.
19. **Does a signature prove correctness?** No. It authenticates the recorded bytes relative to that key. Read the signed decision separately.
20. **Where is the private key?** By default in process memory. Optional Windows DPAPI setup provides the configured identity via the process environment.
21. **How sensitive is evidence?** Complete receipts include readable rows and SQL. Save only in a trusted location. There is no signed redaction feature.
22. **What runs offline?** Local browser assets, FastAPI, SQLite, rule-based generation, verification, signing, saved benchmarks and CLI verification.
23. **How was the dataset built?** Paired explicit reference queries and controlled faults across five schemas. 38 correct, 38 wrong, one ambiguous. Mostly templated internal cases.
24. **What were FP and FN rates?** Full FP 1/37 decisive correct cases, about 2.70%. FN 0/37 decisive wrong. One wrong and one correct abstained. Overall 37/38 errors flagged.
25. **How does this scale?** Execution is bounded and results capped. Local latency includes schema, trials and signing. Concurrency, large catalogs and enterprise workloads remain unmeasured.
26. **What are the sharpest limitations?** The strict offline average probe matched 5/5. All supported scalar sentences triggered review, and no incorrect scalar was explicitly contradicted. Broader attribution is needed.
27. **How would you deploy in an enterprise?** Add authenticated identities, policy enforcement, tenant isolation, read replicas, audited credential handling and independent key custody. Revalidate each SQL dialect.
28. **What comes next?** External datasets, richer contracts, clearer clarification workflows, better scalar claims, reproducible load testing and managed public-key distribution.
29. **How reliable were repairs?** 31/38 wrong candidates reached sample matches. Zero of 31 accepted repairs disagreed on the sample. Different data could expose new mistakes.
30. **Why keep volatile history?** It limits retention of SQL and repair traces. At most 100 records remain in server memory. Receipts can be saved deliberately.
31. **Can you trace physical source rows?** Returned cells and source columns are often traceable. Joins and aggregates can obscure individual physical source rows.
32. **What did the synthetic stage contribute?** One additional correct flag for precision loss over static auditing on this set. This is a specific measured contribution.

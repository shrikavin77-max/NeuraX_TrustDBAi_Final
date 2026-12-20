# Evaluation v1

Windows-10-10.0.26300-SP0, AMD64 Family 25 Model 117 Stepping 2, AuthenticAMD, 3.11.13. Offline, sequential, in process. Timings in ms including all 77 cases.

|Metric|Conventional|Static|Full|
|---|---:|---:|---:|
|TP|0|36|37|
|FP|0|1|1|
|TN|38|36|36|
|FN|38|1|0|
|abstained|0|2|2|
|coverage|1.0|0.9737|0.9737|
|abstention|0.0|0.0263|0.0263|
|precision|None|0.973|0.9737|
|recall|0.0|0.973|1.0|
|specificity|1.0|0.973|0.973|
|F1|0.0|0.973|0.9867|
|FPR|0.0|0.027|0.027|
|FNR|1.0|0.027|0.0|
|detection|0.0|0.9474|0.9737|
|acceptance|1.0|0.9474|0.9474|
|median|32.554|37.039|75.793|
|p95|63.633|65.957|117.209|
|maximum|99.698|114.564|168.602|

Added synthetic flags on errors 1/38. Repaired with sample match 31/38. Wrong sample output among accepted repairs 0/31.
Offline generation sample matches 5/5. Claims flagged among contradictions 5/5, among supported 5/5.
Explicit contradictions 0/5 incorrect and 0/5 supported.

Synthetic outcomes {'PASSED': 36, 'COUNTEREXAMPLE': 36, 'INCONCLUSIVE': 2, 'SKIPPED': 3}
Repair outcomes {'NOT_REQUIRED': 36, 'UNSUPPORTED': 9, 'REPAIRED': 31, 'CLARIFICATION_REQUIRED': 1}

See methodology.md for denominators, limitations and reproduction. Individual records in frontend/evaluation.json.

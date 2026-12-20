# Jury demonstration · about two minutes

Use the offline provider after starting the updated backend. Keep the attendance conversation saved.

1. **College & Student Records** — Ask “Who has the highest attendance?” Show Arun at 96%, the join on student ID, the first row and VERIFIED.
2. **Hallucination Lab** — Keep College selected. Run the first example with the unsupported best student and guaranteed scholarship claims. Point to the evidence for attendance and the unsupported extra claims. The verified comparison is “Arun has the highest recorded attendance at 96.0%.”
3. **E-Commerce Online Store** — Select the precision example in Counterfactual Lab. Ask “Average price of products” with `SELECT ROUND(AVG(price), 0) FROM products`. Audit the candidate. The observed synthetic example returned 7 instead of 6.625. These are synthetic values. The actual product average is 122688.63636363637.
4. **AutoHeal Studio** — Choose Audit and Repair. Compare the original with the unrounded AVG and inspect the holdout check.
5. **Evidence DNA** — Reopen the attendance conversation and verify its receipt. Explain that the signature authenticates the recorded evidence. It does not prove every interpretation correct.
6. **Evaluation Arena** — Show 37 of 38 errors detected and 31 repaired to matching sample results. Mention one false positive and two abstentions.

## Tested backups

| Database | Ask | Expected |
|---|---|---:|
| Banking & Finance Analytics | Count accounts? | 8 |
| Hospital & Healthcare Records | Count patients? | 5 |
| Hospital & Patient Records | Count patients? | 8 |
| CSV · Ai Ds Database Rows | Sum of student_strength from ai_ds_database_rows? | 572 |
| College & Student Records | Average attendance_percentage from attendance? | 81.05 |
| E-Commerce Online Store | Count products? | 11 |

[All 37 comparisons](final-database-audit.md)


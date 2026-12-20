# Finale database audit
Five bundled synthetic samples and one existing CSV import. Read-only inspection. Duplicate counts compare entire rows. Ranges cover numeric storage.

## College & Student Records

Integrity ok, FK violations 0.

- **departments** · 5 rows · 0 duplicates · dept_id INTEGER PK [1, 5], dept_name TEXT, hod TEXT, building TEXT, budget REAL [1100000.0, 1800000.0]
- **students** · 20 rows · 0 duplicates · student_id INTEGER PK [101, 120], name TEXT, dept_id INTEGER [1, 5], cgpa REAL [6.85, 9.85], year INTEGER [1, 4], gender TEXT, email TEXT, phone TEXT, city TEXT, dept_id → departments.dept_id
- **courses** · 7 rows · 0 duplicates · course_id TEXT PK, course_name TEXT, dept_id INTEGER [1, 5], credits INTEGER [3, 4], semester INTEGER [3, 6], dept_id → departments.dept_id
- **faculty** · 8 rows · 0 duplicates · faculty_id INTEGER PK [1, 8], name TEXT, dept_id INTEGER [1, 5], designation TEXT, salary REAL [82000.0, 140000.0], experience_years INTEGER [5, 18], dept_id → departments.dept_id
- **enrollments** · 40 rows · 0 duplicates · enrollment_id INTEGER PK [1, 40], student_id INTEGER [101, 120], course_id TEXT, semester INTEGER [4, 4], grade TEXT, marks INTEGER [68, 96], course_id → courses.course_id, student_id → students.student_id
- **attendance** · 20 rows · 0 duplicates · attendance_id INTEGER PK [1, 20], student_id INTEGER [101, 120], course_id TEXT, total_classes INTEGER [60, 100], attended_classes INTEGER [38, 96], attendance_percentage REAL [63.33, 96.0], course_id → courses.course_id, student_id → students.student_id
- **sections** · 7 rows · 0 duplicates · section TEXT PK, tutor_name TEXT, student_strength INTEGER [80, 83], aia_faculty TEXT, rdbms_faculty TEXT, adt_faculty TEXT, os_faculty TEXT, java_faculty TEXT, avg_pass_pct REAL [60.0, 89.0], avg_attendance_pct REAL [70.0, 87.0]

| Question | Python expected | Actual | Verdict / claims | Outcome | SQL and answer |
|---|---:|---:|---|---|---|
| Who has the highest attendance? | 96.0 | 96.0 | VERIFIED / 1 | PASS | `SELECT s.name, s.email, a.attendance_percentage, a.attended_classes, a.total_classes  FROM students s  JOIN attendance a ON s.student_id = a.student_id    ORDER BY a.attendance_percentage DESC LIMIT 1;` **Arun** has the highest attendance at **96.0%**. |
| Count students? | 20 | 20 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "students";` The Count(*) is **20**. |
| Count courses? | 7 | 7 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "courses";` The Count(*) is **7**. |
| Count faculty? | 8 | 8 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "faculty";` The Count(*) is **8**. |
| Count departments? | 5 | 5 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "departments";` The Count(*) is **5**. |
| Count attendance? | 20 | 20 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "attendance";` The Count(*) is **20**. |
| average attendance_percentage from attendance? | 81.05 | 81.05 | VERIFIED / 1 | PASS | `SELECT AVG("attendance_percentage") FROM "attendance";` The Avg("Attendance Percentage") is **81.05**. |
| maximum marks from enrollments? | 96 | 96 | VERIFIED / 1 | PASS | `SELECT MAX("marks") FROM "enrollments";` The Max("Marks") is **96**. |

## E-Commerce Online Store

Integrity ok, FK violations 0.

- **categories** · 4 rows · 0 duplicates · category_id INTEGER PK [1, 4], category_name TEXT, description TEXT
- **products** · 11 rows · 0 duplicates · product_id INTEGER PK [1, 11], name TEXT, category_id INTEGER [1, 4], price REAL [34990.0, 249900.0], stock_quantity INTEGER [20, 80], rating REAL [4.6, 4.9], category_id → categories.category_id
- **customers** · 6 rows · 0 duplicates · customer_id INTEGER PK [1, 6], name TEXT, email TEXT, city TEXT, membership_tier TEXT, join_date TEXT, total_spent REAL [74999.0, 319880.0]
- **orders** · 7 rows · 0 duplicates · order_id INTEGER PK [1001, 1007], customer_id INTEGER [1, 6], order_date TEXT, total_amount REAL [34990.0, 284890.0], status TEXT, payment_method TEXT, customer_id → customers.customer_id
- **order_items** · 9 rows · 0 duplicates · item_id INTEGER PK [1, 9], order_id INTEGER [1001, 1007], product_id INTEGER [1, 11], quantity INTEGER [1, 1], unit_price REAL [34990.0, 249900.0], product_id → products.product_id, order_id → orders.order_id

| Question | Python expected | Actual | Verdict / claims | Outcome | SQL and answer |
|---|---:|---:|---|---|---|
| Count products? | 11 | 11 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "products";` The Count(*) is **11**. |
| Count customers? | 6 | 6 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "customers";` The Count(*) is **6**. |
| Count orders? | 7 | 7 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "orders";` The Count(*) is **7**. |
| Count categories? | 4 | 4 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "categories";` The Count(*) is **4**. |
| Count order_items? | 9 | 9 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "order_items";` The Count(*) is **9**. |
| average price from products? | 122688.63636363637 | 122688.63636363637 | VERIFIED / 1 | PASS | `SELECT AVG("price") FROM "products";` The Avg("Price") is **₹122688.63636363637**. |
| maximum price from products? | 249900.0 | 249900.0 | VERIFIED / 1 | PASS | `SELECT MAX("price") FROM "products";` The Max("Price") is **₹249900**. |

## Hospital & Healthcare Records

Integrity ok, FK violations 0.

- **departments** · 5 rows · 0 duplicates · dept_id INTEGER PK [1, 5], dept_name TEXT, floor INTEGER [1, 4]
- **doctors** · 5 rows · 0 duplicates · doctor_id INTEGER PK [1, 5], name TEXT, dept_id INTEGER [1, 5], specialization TEXT, consultation_fee REAL [800.0, 1800.0], experience_years INTEGER [8, 20], dept_id → departments.dept_id
- **patients** · 5 rows · 0 duplicates · patient_id INTEGER PK [1, 5], name TEXT, age INTEGER [29, 52], gender TEXT, blood_group TEXT, city TEXT, admission_status TEXT
- **appointments** · 5 rows · 0 duplicates · appointment_id INTEGER PK [1, 5], patient_id INTEGER [1, 5], doctor_id INTEGER [1, 5], appointment_date TEXT, diagnosis TEXT, status TEXT, doctor_id → doctors.doctor_id, patient_id → patients.patient_id
- **billings** · 5 rows · 0 duplicates · bill_id INTEGER PK [1, 5], appointment_id INTEGER [1, 5], amount REAL [3000.0, 24000.0], insurance_covered REAL [2500.0, 18000.0], payment_status TEXT, appointment_id → appointments.appointment_id

| Question | Python expected | Actual | Verdict / claims | Outcome | SQL and answer |
|---|---:|---:|---|---|---|
| Count patients? | 5 | 5 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "patients";` The Count(*) is **5**. |
| Count doctors? | 5 | 5 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "doctors";` The Count(*) is **5**. |
| Count appointments? | 5 | 5 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "appointments";` The Count(*) is **5**. |
| Count departments? | 5 | 5 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "departments";` The Count(*) is **5**. |
| Count billings? | 5 | 5 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "billings";` The Count(*) is **5**. |
| average age from patients? | 38.4 | 38.4 | VERIFIED / 1 | PASS | `SELECT AVG("age") FROM "patients";` The Avg("Age") is **38.4**. |

## Hospital & Patient Records

Integrity ok, FK violations 0.

- **patients** · 8 rows · 0 duplicates · patient_id INTEGER PK [1, 8], name TEXT, age INTEGER [28, 72], gender TEXT, blood_group TEXT, city TEXT, admission_status TEXT
- **doctors** · 5 rows · 0 duplicates · doctor_id INTEGER PK [1, 5], name TEXT, department TEXT, specialization TEXT, consultation_fee REAL [1900.0, 3100.0], experience_years INTEGER [9, 22]
- **treatments** · 8 rows · 0 duplicates · treatment_id INTEGER PK [101, 108], patient_id INTEGER [1, 8], doctor_id INTEGER [1, 5], diagnosis TEXT, procedure_name TEXT, treatment_date TEXT, cost REAL [8500.0, 189000.0], doctor_id → doctors.doctor_id, patient_id → patients.patient_id
- **billing** · 8 rows · 0 duplicates · bill_id INTEGER PK [201, 208], treatment_id INTEGER [101, 108], total_amount REAL [8500.0, 189000.0], insurance_covered REAL [6500.0, 151200.0], patient_payable REAL [2000.0, 37800.0], payment_status TEXT, treatment_id → treatments.treatment_id

| Question | Python expected | Actual | Verdict / claims | Outcome | SQL and answer |
|---|---:|---:|---|---|---|
| Count patients? | 8 | 8 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "patients";` The Count(*) is **8**. |
| Count doctors? | 5 | 5 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "doctors";` The Count(*) is **5**. |
| Count treatments? | 8 | 8 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "treatments";` The Count(*) is **8**. |
| Count billing? | 8 | 8 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "billing";` The Count(*) is **8**. |
| sum of cost from treatments? | 566500.0 | 566500.0 | VERIFIED / 1 | PASS | `SELECT SUM("cost") FROM "treatments";` The Sum("Cost") is **₹566500**. |

## Banking & Finance Analytics

Integrity ok, FK violations 0.

- **branches** · 4 rows · 0 duplicates · branch_id INTEGER PK [1, 4], branch_name TEXT, city TEXT, state TEXT, manager_name TEXT, total_assets REAL [290000000.0, 620000000.0]
- **accounts** · 8 rows · 0 duplicates · account_id INTEGER PK [1001, 1008], customer_name TEXT, branch_id INTEGER [1, 4], account_type TEXT, balance REAL [123500.0, 1420000.75], status TEXT, open_date TEXT, branch_id → branches.branch_id
- **transactions** · 12 rows · 0 duplicates · transaction_id INTEGER PK [5001, 5012], account_id INTEGER [1001, 1008], transaction_type TEXT, amount REAL [8500.0, 250000.0], transaction_date TEXT, channel TEXT, account_id → accounts.account_id
- **loans** · 6 rows · 0 duplicates · loan_id INTEGER PK [7001, 7006], customer_name TEXT, branch_id INTEGER [1, 4], loan_type TEXT, loan_amount REAL [250000.0, 7500000.0], interest_rate REAL [8.15, 10.5], duration_months INTEGER [36, 360], status TEXT, branch_id → branches.branch_id

| Question | Python expected | Actual | Verdict / claims | Outcome | SQL and answer |
|---|---:|---:|---|---|---|
| Count accounts? | 8 | 8 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "accounts";` The Count(*) is **8**. |
| Count transactions? | 12 | 12 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "transactions";` The Count(*) is **12**. |
| Count branches? | 4 | 4 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "branches";` The Count(*) is **4**. |
| Count loans? | 6 | 6 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "loans";` The Count(*) is **6**. |
| sum of balance from accounts? | 5137501.5 | 5137501.5 | VERIFIED / 1 | PASS | `SELECT SUM("balance") FROM "accounts";` The Sum("Balance") is **₹5137501.5**. |
| sum of amount from transactions? | 936500.0 | 936500.0 | VERIFIED / 1 | PASS | `SELECT SUM("amount") FROM "transactions";` The Sum("Amount") is **₹936500**. |

## CSV: Ai Ds Database Rows

Integrity ok, FK violations 0.

- **AI_DS_Database_rows** · 7 rows · 0 duplicates · section TEXT, tutor_name TEXT, student_strength INTEGER [80, 83], aia_faculty TEXT, rdbms_faculty TEXT, adt_faculty TEXT, os_faculty TEXT, java_faculty TEXT, avg_pass INTEGER [60, 89], avg_attendence INTEGER [70, 87]

| Question | Python expected | Actual | Verdict / claims | Outcome | SQL and answer |
|---|---:|---:|---|---|---|
| Count ai_ds_database_rows? | 7 | 7 | VERIFIED / 1 | PASS | `SELECT COUNT(*) FROM "AI_DS_Database_rows";` The Count(*) is **7**. |
| sum of student_strength from ai_ds_database_rows? | 572 | 572 | VERIFIED / 1 | PASS | `SELECT SUM("student_strength") FROM "AI_DS_Database_rows";` The Sum("Student Strength") is **572**. |
| minimum student_strength from ai_ds_database_rows? | 80 | 80 | VERIFIED / 1 | PASS | `SELECT MIN("student_strength") FROM "AI_DS_Database_rows";` The Min("Student Strength") is **80**. |
| maximum student_strength from ai_ds_database_rows? | 83 | 83 | VERIFIED / 1 | PASS | `SELECT MAX("student_strength") FROM "AI_DS_Database_rows";` The Max("Student Strength") is **83**. |
| average student_strength from ai_ds_database_rows? | 81.71428571428571 | 81.71428571428571 | VERIFIED / 1 | PASS | `SELECT AVG("student_strength") FROM "AI_DS_Database_rows";` The Avg("Student Strength") is **81.71428571428571**. |

## Hallucination Lab

| Scenario | Incorrect candidate detected | Supplied reference accepted |
|---|---|---|
| qualitative_superlative | True | True |
| numeric_mutation | True | True |
| phantom_zero_row | True | True |
| entity_invention | True | True |
| math_aggregation_drift | True | True |
| speculative_correlation | True | True |

## Audit notes

The 37 questions above went through the offline query API. Python calculated counts, extrema, means and sums from raw rows, with a student ID lookup for attendance. Each returned value matched, each answer carried a claim and the service returned VERIFIED. Generated SQL and answer text appear beside the checks. The displayed verdict describes the pipeline's assessment. The independent calculation checks the result, not every possible interpretation of the question.

Before editing, SQLite backups of all six files were saved under demo-backup/finale-accuracy locally, outside Git. Only the synthetic college attendance rows for CS102 changed. The seed specifies 96%, 94% and 91%. To preserve these targets, student IDs 101, 102 and 103 changed from 58/60, 56/60 and 55/60 to 96/100, 94/100 and 91/100 eligible classes respectively. Different denominators are a synthetic modeling choice. The initializer uses the corrected values for new installs. Existing local copies elsewhere require the same correction. No schema changes, insertions or deletions. All 20 percentages now agree within 0.005 percentage points. Divya's 84 is a separate isolated test fixture. Her sample value is 94. Grade groups were O 96, A+ 88–89, A 82, B+ 76 and B 68. No independent institutional grading policy was available.

All seven orders reconcile to line quantities times unit prices. Five completed orders total 734,769. One shipped and one processing order are excluded. There are no cancelled examples. Hospital billing agrees with treatment costs and covered plus payable amounts. No discharge timeline exists to validate. No opening ledger establishes a balance reconciliation for banking. Clinical interpretation, customer lifetime spend, undocumented units and undeclared relationships cannot be certified from these snapshots.

The CSV is an existing department section and staffing summary. The supplier and ownership are unknown. The original spelling avg_attendence is retained. No cleaning, copying into demo tables or publishing of row identities was necessary. All six files passed SQLite checks. Missing fields and malformed ISO dates are marked inline when detected. Exact-row duplicates do not exclude semantic duplicates. This audit does not establish every business rule.

The local harness tools/finale_audit.py regenerates the measurement tables. Preserve these notes when refreshing.


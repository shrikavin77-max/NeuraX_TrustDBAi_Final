"""Author labels and reference queries before measuring. No verifier imports."""
from pathlib import Path
import json

cases = []
def pair(category, question, reference, wrong, *, held=False):
    for candidate, error in [(reference, False), (wrong, True)]:
        cases.append(dict(id=len(cases)+1, database=db, category=category, question=question,
                          reference=reference, candidate=candidate, error=error, held_out=held))

for db, t, c, n in [
    ("college_records","students","cgpa",8),
    ("healthcare","doctors","experience_years",12),
    ("hospital_records","patients","age",46),
    ("banking_finance","accounts","balance",40000),
    ("ecommerce_store","products","price",30000),
]:
    base = f"SELECT * FROM {t}"
    pair("retrieval", f"Show all {t}", base, base+" LIMIT 1")
    pair("missing filter", f"Show {t} with {c} above {n}", base+f" WHERE {c} > {n}", base)
    pair("comparison", f"Show {t} with {c} below {n}", base+f" WHERE {c} < {n}", base+f" WHERE {c} <= {n}", held=True)
    pair("aggregation", f"Average {c} of {t}", f"SELECT AVG({c}) FROM {t}", f"SELECT SUM({c}) FROM {t}")
    pair("direction", f"Top 2 {t} by {c}", base+f" ORDER BY {c} DESC LIMIT 2", base+f" ORDER BY {c} ASC LIMIT 2")
    pair("limit", f"Top 4 {t} by {c}", base+f" ORDER BY {c} DESC LIMIT 4", base+f" ORDER BY {c} DESC LIMIT 3", held=True)

pair("precision","Average price of products","SELECT AVG(price) FROM products","SELECT ROUND(AVG(price), 0) FROM products")
pair("empty","Show products with price above 9000000","SELECT * FROM products WHERE price > 9000000","SELECT * FROM products WHERE price > 90000",held=True)
pair("value","Show completed orders","SELECT * FROM orders WHERE status = 'Completed'","SELECT * FROM orders WHERE status = 'Pending'")
pair("date","Show orders between 2026-01-01 and 2026-05-31","SELECT * FROM orders WHERE order_date BETWEEN '2026-01-01' AND '2026-05-31'","SELECT * FROM orders WHERE order_date BETWEEN '2026-01-01' AND '2026-05-30'",held=True)
pair("group","Count products by category_id","SELECT category_id, COUNT(*) FROM products GROUP BY category_id","SELECT category_id, COUNT(*) FROM products GROUP BY category_id, price")
pair("join","Show product names with their category names","SELECT p.name,c.category_name AS category FROM products p JOIN categories c ON p.category_id=c.category_id","SELECT p.name,c.category_name AS category FROM products p JOIN categories c ON p.product_id=c.category_id",held=True)
db="college_records"
pair("duplicates","Show distinct city from students","SELECT DISTINCT city FROM students","SELECT city FROM students")
pair("window","Show student names and dense rank by descending cgpa","SELECT name, DENSE_RANK() OVER (ORDER BY cgpa DESC) AS position FROM students","SELECT name, DENSE_RANK() OVER (ORDER BY cgpa ASC) AS position FROM students",held=True)
cases.append(dict(id=len(cases)+1,database=db,category="ambiguous",question="Show the best students",candidate="SELECT * FROM students ORDER BY cgpa DESC LIMIT 1",reference=None,error=None,held_out=True))
if __name__ == "__main__":
    Path(__file__).with_name("cases-v1.json").write_text(json.dumps(cases,indent=2)+"\n",encoding="utf8")

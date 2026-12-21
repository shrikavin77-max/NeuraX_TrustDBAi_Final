"""
Offline Heuristic & Rule-Based NL2SQL Engine.
Provides high-accuracy zero-shot SQL generation, intent detection, and entity extraction
without requiring external LLM API keys. Works for both built-in databases and custom/CSV tables.
"""

import re
from app.config import settings
from typing import Dict, Any, Tuple, Optional, List


_STARTING_LETTER_RE = re.compile(
    r'(?:(?:first|starting|beginning)\s+letter(?:\s+(?:is|with|as|of))?|start(?:s|ing)?\s+with|begin(?:s|ning)?\s+with)\s+([a-zA-Z])\b'
)


def _strip_honorifics_sql(col_expr: str) -> str:
    """SQL expression that strips leading honorific prefixes (Mr/Mrs/Ms/Dr/Prof) before LIKE matching."""
    base = f"TRIM(LOWER({col_expr}))"
    # Order longest-first so 'mrs. ' / 'mrs ' match before 'mr. ' / 'mr '
    branches = " ".join(
        f"WHEN {base} LIKE '{prefix}%' THEN TRIM(SUBSTR({base}, {len(prefix) + 1}))"
        for prefix in ("prof. ", "prof ", "mrs. ", "mrs ", "mr. ", "mr ", "ms. ", "ms ", "dr. ", "dr ")
    )
    return f"(CASE {branches} ELSE {base} END)"

class OfflineNLEngine:
    @staticmethod
    def analyze_and_generate(user_query: str, schema_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extracts intent, entities, and generates SQL query matching the database schema.
        Intelligently joins related tables to always include human-readable names.
        """
        q_raw = (user_query or "").strip()
        q_lower = q_raw.lower()
        tables = schema_data.get("tables", []) if schema_data else []
        table_map = {t["name"].lower(): t for t in tables}
        
        from app.core.intent_contract import csv_filter_contract
        contract = csv_filter_contract(q_raw, schema_data or {})
        if contract is not None:
            if not contract.complete:
                return {"unsupported": True, "sql": "", "explanation": contract.ambiguities[0]}
            from sqlglot import exp
            projection = exp.Count(this=exp.Star()) if contract.aggregation else exp.Star()
            query = exp.select(projection).from_(exp.Table(this=exp.to_identifier(tables[0]["name"], quoted=True)))
            if contract.grouping:
                group = exp.column(contract.grouping[0].split(".", 1)[1], quoted=True)
                query = query.select(group, projection, append=False).group_by(group)
            if contract.sort:
                order = exp.column(contract.sort.split(".", 1)[1], quoted=True)
                query = query.order_by(exp.Ordered(this=order, desc=contract.direction == "DESC"))
            for condition in contract.filters:
                column = exp.column(condition.column.split(".", 1)[1], quoted=True)
                if condition.operator == "IN":
                    import json
                    predicate = column.isin(*[exp.Literal.string(v) for v in json.loads(condition.value)])
                elif condition.operator == "=":
                    predicate = column.eq(exp.Literal.string(condition.value))
                else:
                    comparison = {">": exp.GT, "<": exp.LT, ">=": exp.GTE, "<=": exp.LTE}
                    predicate = comparison[condition.operator](this=column, expression=exp.Literal.number(condition.value))
                query = query.where(predicate)
            return {"intent": "Aggregation" if contract.aggregation else "Data Retrieval",
                    "entities": contract.entities, "sql": query.sql(dialect="sqlite")}

        # Only whole, unfiltered requests qualify. Resolve identifiers from the schema.
        simple = re.fullmatch(r"(?:how many|count) (\w+)(?: are there)?[?]?", q_lower)
        metric = re.fullmatch(r"(average|maximum|minimum|sum of) (\w+) (?:in|of|from) (\w+)[?.]?", q_lower)
        if simple or metric:
            target = table_map.get(simple[1] if simple else metric[3])
            if target:
                expr = "COUNT(*)" if simple else None
                if metric:
                    for col in target["columns"]:
                        if col["name"].lower() == metric[2] and re.search("INT|REAL|FLOAT|NUMERIC|DOUBLE|DECIMAL", str(col["type"]).upper()):
                            fn = {"average":"AVG","maximum":"MAX","minimum":"MIN","sum of":"SUM"}[metric[1]]
                            expr = f'{fn}("{col["name"]}")'
                if expr:
                    return {"intent":"Aggregation", "entities":[target["name"]], "limit":1,
                            "sort_by":None, "sql":f'SELECT {expr} FROM "{target["name"]}";'}

        # 1. Detect Limit (e.g., "top 5", "first 10", "top 3", "limit 20")
        limit = None
        limit_match = re.search(r'\b(?:top|first|limit)\s+(\d+)\b', q_lower)
        if limit_match:
            limit = int(limit_match.group(1))

        # Check for alphabetical / name sorting
        is_alphabetical = any(k in q_lower for k in ["alphabetical", "a to z", "a-z", "sort by name", "ordered by name", "order by name"])

        # -------------------------------------------------------------
        # 2. Domain-Specific Fast Paths for Pre-built Databases
        # -------------------------------------------------------------
        
        # A. College Records
        if "students" in table_map and "departments" in table_map:
            # Pattern: List all students / names in alphabetical order / student names
            if ("student" in q_lower or "name" in q_lower or "all" in q_lower) and (is_alphabetical or "list" in q_lower or "show" in q_lower or "who are" in q_lower) and "attendance" not in q_lower and "cgpa" not in q_lower and "faculty" not in q_lower and "department" not in q_lower and "tutor" not in q_lower and "section" not in q_lower:
                lim = limit if limit else settings.max_query_rows
                order = "ORDER BY s.name ASC" if is_alphabetical or "alphabetical" in q_lower or "name" in q_lower else "ORDER BY s.student_id ASC"
                return {
                    "intent": "List Students by Name",
                    "entities": ["Students", "Names", "Departments"],
                    "limit": lim,
                    "sort_by": "Name ASC" if "name" in order else None,
                    "sql": f"""SELECT s.student_id, s.name, s.email, d.dept_name, s.cgpa, s.year 
FROM students s 
LEFT JOIN departments d ON s.dept_id = d.dept_id 
{order} LIMIT {lim};"""
                }

            # Pattern: Top N students with highest CGPA
            if ("cgpa" in q_lower or "gpa" in q_lower or "rank" in q_lower or "topper" in q_lower or "best" in q_lower) and ("top" in q_lower or "highest" in q_lower or "order" in q_lower or "best" in q_lower):
                lim = limit if limit else 5
                return {
                    "intent": "Get Top Records",
                    "entities": ["Students", "CGPA"],
                    "limit": lim,
                    "sort_by": "CGPA Desc",
                    "sql": f"SELECT name, cgpa FROM students ORDER BY cgpa DESC LIMIT {lim};"
                }

            # Pattern: Specific Department student count (e.g. "How many students are in the AI department?")
            if ("how many" in q_lower or "count" in q_lower) and ("department" in q_lower or "dept" in q_lower) and "attendance" not in q_lower and "cgpa" not in q_lower:
                dept_filter = "Artificial Intelligence%" if ("ai" in q_lower or "artificial" in q_lower) else ("Computer Science%" if ("computer" in q_lower or "cse" in q_lower) else ("Information Technology%" if re.search(r'\bit\b', q_lower) else ("Electronics%" if "ece" in q_lower or "electronic" in q_lower else "Mechanical%")))
                return {
                    "intent": "Department Student Count",
                    "entities": ["Students", "Departments", dept_filter.rstrip('%')],
                    "limit": 1,
                    "sort_by": None,
                    "sql": f"""SELECT d.dept_name, COUNT(s.student_id) as student_count 
FROM students s 
JOIN departments d ON s.dept_id = d.dept_id 
WHERE d.dept_name LIKE '{dept_filter}' 
GROUP BY d.dept_name;"""
                }

            # Pattern: Attendance with student names
            if "attendance" in q_lower and "section" not in q_lower:
                thresh_match = re.search(r'(\d+)', q_lower)
                is_greater = any(k in q_lower for k in ["more", "greater", "above", "over", ">", "exceeding", "higher than"])
                is_less = any(k in q_lower for k in ["less", "below", "under", "<", "shortage", "low"])
                
                threshold = int(thresh_match.group(1)) if thresh_match else (75 if is_less else None)
                
                if threshold is not None:
                    op = ">" if is_greater else "<"
                    where_clause = f"WHERE a.attendance_percentage {op} {threshold}"
                else:
                    where_clause = ""
                
                # Check for "highest", "top", "best", "who has highest"
                is_highest = any(k in q_lower for k in ["highest", "top", "best", "maximum", "max", "most"])
                if is_highest:
                    lim = limit if limit else (1 if ("who" in q_lower or "which" in q_lower) else 5)
                else:
                    lim = limit or settings.max_query_rows
                
                order_clause = "ORDER BY s.name ASC" if is_alphabetical else ("ORDER BY a.attendance_percentage ASC" if is_less else "ORDER BY a.attendance_percentage DESC")
                lim_clause = f"LIMIT {lim}"
                
                return {
                    "intent": "Student Attendance Overview",
                    "entities": ["Students", "Attendance", "Names"],
                    "limit": lim,
                    "sort_by": "Name ASC" if is_alphabetical else "Attendance Percentage DESC",
                    "sql": f"""SELECT s.name, s.email, a.attendance_percentage, a.attended_classes, a.total_classes 
FROM students s 
JOIN attendance a ON s.student_id = a.student_id 
{where_clause} 
{order_clause} {lim_clause};"""
                }

            # Pattern: Average CGPA per department
            if "department" in q_lower and ("average" in q_lower or "avg" in q_lower or "mean" in q_lower) and ("cgpa" in q_lower or "gpa" in q_lower or "score" in q_lower):
                return {
                    "intent": "Aggregation Group By",
                    "entities": ["Departments", "Students", "Average CGPA"],
                    "limit": None,
                    "sort_by": "Average CGPA DESC",
                    "sql": """SELECT d.dept_name, COUNT(s.student_id) as total_students, ROUND(AVG(s.cgpa), 2) as average_cgpa 
FROM departments d 
JOIN students s ON d.dept_id = s.dept_id 
GROUP BY d.dept_name 
ORDER BY average_cgpa DESC;"""
                }

            # Pattern: Department with student counts
            if "department" in q_lower and ("count" in q_lower or "how many" in q_lower or "most students" in q_lower or "number of students" in q_lower or "students per" in q_lower):
                return {
                    "intent": "Aggregation Count",
                    "entities": ["Departments", "Student Count"],
                    "limit": limit,
                    "sort_by": "Student Count DESC",
                    "sql": """SELECT d.dept_name, COUNT(s.student_id) as student_count 
FROM departments d 
JOIN students s ON d.dept_id = s.dept_id 
GROUP BY d.dept_name 
ORDER BY student_count DESC;"""
                }

            # Pattern: Section queries (tutor, faculty subjects, strength, pass percentage, attendance, comparisons)
            if "tutor" in q_lower or "section" in q_lower or "sections" in q_lower:
                all_cols = "section, tutor_name, student_strength, aia_faculty, rdbms_faculty, adt_faculty, os_faculty, java_faculty, avg_pass_pct, avg_attendance_pct"
                sec_match = re.search(r'\bsection\s+([a-gA-G0-9])\b', q_lower) or re.search(r'\bfor\s+section\s+([a-gA-G0-9])\b', q_lower) or re.search(r'\bsection-([a-gA-G0-9])\b', q_lower)
                if sec_match:
                    sec_letter = sec_match.group(1).upper()

                    # 1. OS Faculty
                    if re.search(r'\b(?:os|operating\s+system)\b', q_lower):
                        return {
                            "intent": "Section OS Faculty",
                            "entities": ["Sections", f"Section {sec_letter}", "OS Faculty"],
                            "limit": 1,
                            "sort_by": None,
                            "sql": f"SELECT {all_cols} FROM sections WHERE section = '{sec_letter}';"
                        }

                    # 2. JAVA Faculty
                    if re.search(r'\b(?:java)\b', q_lower):
                        return {
                            "intent": "Section JAVA Faculty",
                            "entities": ["Sections", f"Section {sec_letter}", "JAVA Faculty"],
                            "limit": 1,
                            "sort_by": None,
                            "sql": f"SELECT {all_cols} FROM sections WHERE section = '{sec_letter}';"
                        }

                    # 3. AIA Faculty
                    if re.search(r'\b(?:aia)\b', q_lower):
                        return {
                            "intent": "Section AIA Faculty",
                            "entities": ["Sections", f"Section {sec_letter}", "AIA Faculty"],
                            "limit": 1,
                            "sort_by": None,
                            "sql": f"SELECT {all_cols} FROM sections WHERE section = '{sec_letter}';"
                        }

                    # 4. RDBMS Faculty
                    if re.search(r'\b(?:rdbms|dbms|database)\b', q_lower):
                        return {
                            "intent": "Section RDBMS Faculty",
                            "entities": ["Sections", f"Section {sec_letter}", "RDBMS Faculty"],
                            "limit": 1,
                            "sort_by": None,
                            "sql": f"SELECT {all_cols} FROM sections WHERE section = '{sec_letter}';"
                        }

                    # 5. ADT Faculty
                    if re.search(r'\b(?:adt|advanced\s+data\s+structures?)\b', q_lower):
                        return {
                            "intent": "Section ADT Faculty",
                            "entities": ["Sections", f"Section {sec_letter}", "ADT Faculty"],
                            "limit": 1,
                            "sort_by": None,
                            "sql": f"SELECT {all_cols} FROM sections WHERE section = '{sec_letter}';"
                        }

                    # 6. Tutor / Class Advisor
                    if any(k in q_lower for k in ["tutor", "incharge", "in-charge", "advisor", "class teacher", "class advisor"]):
                        return {
                            "intent": "Filter Section Tutor",
                            "entities": ["Sections", f"Section {sec_letter}", "Tutor"],
                            "limit": 1,
                            "sort_by": None,
                            "sql": f"SELECT {all_cols} FROM sections WHERE section = '{sec_letter}';"
                        }

                    # 7. Student strength / count
                    if any(k in q_lower for k in ["strength", "how many students", "number of students", "student count", "students count"]):
                        return {
                            "intent": "Section Student Strength",
                            "entities": ["Sections", f"Section {sec_letter}", "Student Strength"],
                            "limit": 1,
                            "sort_by": None,
                            "sql": f"SELECT {all_cols} FROM sections WHERE section = '{sec_letter}';"
                        }

                    # 8. Pass Percentage
                    if any(k in q_lower for k in ["pass", "pass %", "pass percentage", "passing"]):
                        return {
                            "intent": "Section Pass Percentage",
                            "entities": ["Sections", f"Section {sec_letter}", "Pass Percentage"],
                            "limit": 1,
                            "sort_by": None,
                            "sql": f"SELECT {all_cols} FROM sections WHERE section = '{sec_letter}';"
                        }

                    # 9. Attendance
                    if any(k in q_lower for k in ["attendance", "attendence"]):
                        return {
                            "intent": "Section Attendance",
                            "entities": ["Sections", f"Section {sec_letter}", "Attendance"],
                            "limit": 1,
                            "sort_by": None,
                            "sql": f"SELECT {all_cols} FROM sections WHERE section = '{sec_letter}';"
                        }

                    # 10. Check if asking for an unsupported faculty/subject (e.g. "physics faculty", "maths teacher")
                    subject_match = re.search(r'\b([a-zA-Z0-9_\-\+]+)\s+(?:faculty|teacher|professor|staff|instructor)\b', q_lower)
                    if subject_match:
                        subj = subject_match.group(1).strip()
                        if subj.lower() not in ["aia", "os", "operating", "rdbms", "dbms", "adt", "java", "tutor", "class", "section"]:
                            attr_name = f"{subj} faculty"
                            return {
                                "intent": "Unsupported Schema Attribute",
                                "entities": ["Sections", f"Section {sec_letter}", attr_name],
                                "limit": None,
                                "sort_by": None,
                                "unsupported": True,
                                "explanation": f"Cannot verify: The requested attribute ('{attr_name}') does not exist in the database schema for Section {sec_letter}."
                            }

                    # 11. Check if asking for any unrecognized attribute of Section X
                    unknown_attr_match = re.search(r'\b(?:who is the|what is the)\s+([a-zA-Z0-9_\s]{2,25}?)\s+(?:of|for|in)\s+section\b', q_lower)
                    if unknown_attr_match:
                        unknown_attr = unknown_attr_match.group(1).strip()
                        clean_attr = re.sub(r'^(?:the|a|an)\s+', '', unknown_attr).strip()
                        known_attrs = ["tutor", "aia faculty", "aia", "student strength", "strength", "os faculty", "os", "rdbms faculty", "rdbms", "dbms", "adt faculty", "adt", "java faculty", "java", "pass percentage", "pass", "attendance", "details", "info", "overview"]
                        if clean_attr not in known_attrs and not any(k in clean_attr for k in ["tutor", "aia", "strength", "os", "rdbms", "dbms", "adt", "java", "pass", "attendance"]):
                            return {
                                "intent": "Unsupported Schema Attribute",
                                "entities": ["Sections", f"Section {sec_letter}", clean_attr],
                                "limit": None,
                                "sort_by": None,
                                "unsupported": True,
                                "explanation": f"Cannot verify: The requested attribute ('{clean_attr}') does not exist in the database schema for Section {sec_letter}."
                            }

                    # 12. General section overview
                    return {
                        "intent": "Section Overview",
                        "entities": ["Sections", f"Section {sec_letter}"],
                        "limit": 1,
                        "sort_by": None,
                        "sql": f"SELECT {all_cols} FROM sections WHERE section = '{sec_letter}';"
                    }

                # Cross-section Aggregate Queries
                # Pass percentage aggregate
                if any(k in q_lower for k in ["pass", "pass %", "pass percentage", "passing"]):
                    is_lowest = any(k in q_lower for k in ["lowest", "bottom", "least", "min", "worst"])
                    is_highest = any(k in q_lower for k in ["highest", "top", "best", "max", "maximum", "most", "which"])
                    order = "ASC" if is_lowest else "DESC"
                    lim_val = 1 if (is_lowest or is_highest) else (limit or 10)
                    intent_name = "Lowest Pass Percentage Section" if is_lowest else ("Highest Pass Percentage Section" if is_highest else "Section Pass Percentages")
                    return {
                        "intent": intent_name,
                        "entities": ["Sections", "Pass Percentage"],
                        "limit": lim_val,
                        "sort_by": f"avg_pass_pct {order}",
                        "sql": f"SELECT {all_cols} FROM sections ORDER BY avg_pass_pct {order} LIMIT {lim_val};"
                    }

                # Attendance aggregate
                if any(k in q_lower for k in ["attendance", "attendence"]):
                    is_lowest = any(k in q_lower for k in ["lowest", "bottom", "least", "min", "worst"])
                    is_highest = any(k in q_lower for k in ["highest", "top", "best", "max", "maximum", "most", "which"])
                    order = "ASC" if is_lowest else "DESC"
                    lim_val = 1 if (is_lowest or is_highest) else (limit or 10)
                    intent_name = "Lowest Attendance Section" if is_lowest else ("Highest Attendance Section" if is_highest else "Section Attendance Overview")
                    return {
                        "intent": intent_name,
                        "entities": ["Sections", "Attendance"],
                        "limit": lim_val,
                        "sort_by": f"avg_attendance_pct {order}",
                        "sql": f"SELECT {all_cols} FROM sections ORDER BY avg_attendance_pct {order} LIMIT {lim_val};"
                    }

                # Strength aggregate
                if any(k in q_lower for k in ["strength", "most students", "highest students"]):
                    return {
                        "intent": "Highest Student Strength Section",
                        "entities": ["Sections", "Student Strength"],
                        "limit": 1,
                        "sort_by": "student_strength DESC",
                        "sql": f"SELECT {all_cols} FROM sections ORDER BY student_strength DESC LIMIT 1;"
                    }

                letter_match = _STARTING_LETTER_RE.search(q_lower)
                if letter_match:
                    letter = letter_match.group(1).lower()
                    norm_tutor = _strip_honorifics_sql("tutor_name")
                    return {
                        "intent": "Filter Tutors by Initial",
                        "entities": ["Sections", "Tutors", f"Initial {letter.upper()}"],
                        "limit": limit or 10,
                        "sort_by": "Section ASC",
                        "sql": f"""SELECT {all_cols} 
FROM sections 
WHERE {norm_tutor} LIKE '{letter}%' 
ORDER BY section ASC;"""
                    }

                return {
                    "intent": "List Section Tutors",
                    "entities": ["Sections", "Tutors"],
                    "limit": limit or 10,
                    "sort_by": "Section ASC",
                    "sql": f"SELECT {all_cols} FROM sections ORDER BY section ASC;"
                }

            # Pattern: List faculty by salary, department, or starting letter
            if "faculty" in q_lower or "professor" in q_lower or "teacher" in q_lower or "salary" in q_lower:
                # Check for average salary
                if "average" in q_lower or "avg" in q_lower or "mean" in q_lower:
                    return {
                        "intent": "Average Faculty Salary",
                        "entities": ["Faculty", "Salary", "Average"],
                        "limit": 1,
                        "sort_by": None,
                        "sql": "SELECT ROUND(AVG(salary), 2) as average_salary, COUNT(faculty_id) as total_faculty FROM faculty;"
                    }

                # Check for experience threshold (e.g. experience > 10, more than 15 years)
                exp_m = re.search(r'experience(?:\s+years?)?\s*(?:>|>=|<|<=|=|greater than|more than|above|less than|under)?\s*(\d+)', q_lower)
                if exp_m:
                    thresh = int(exp_m.group(1))
                    is_less = any(k in q_lower for k in ["less", "below", "under", "<"])
                    op = "<" if is_less else ">"
                    return {
                        "intent": "Filter Faculty by Experience",
                        "entities": ["Faculty", f"Experience {op} {thresh}"],
                        "limit": limit or 10,
                        "sort_by": "Experience DESC",
                        "sql": f"""SELECT f.name, f.designation, d.dept_name, f.salary, f.experience_years 
FROM faculty f 
JOIN departments d ON f.dept_id = d.dept_id 
WHERE f.experience_years {op} {thresh} 
ORDER BY f.experience_years DESC LIMIT {limit or 10};"""
                    }

                starts_with_m = _STARTING_LETTER_RE.search(q_lower)
                if starts_with_m:
                    letter = starts_with_m.group(1).lower()
                    norm_fname = _strip_honorifics_sql("f.name")
                    return {
                        "intent": "Filter Faculty by Initial",
                        "entities": ["Faculty", f"Starts with {letter.upper()}"],
                        "limit": limit or 10,
                        "sort_by": "Name ASC",
                        "sql": f"""SELECT f.name, f.designation, d.dept_name, f.salary, f.experience_years 
FROM faculty f 
JOIN departments d ON f.dept_id = d.dept_id 
WHERE {norm_fname} LIKE '{letter}%' 
ORDER BY f.name ASC LIMIT {limit or 10};"""
                    }
                order_col = "f.name ASC" if is_alphabetical else "f.salary DESC"
                return {
                    "intent": "Filter and Sort Records",
                    "entities": ["Faculty", "Salary", "Experience"],
                    "limit": limit or 10,
                    "sort_by": "Name ASC" if is_alphabetical else "Salary DESC",
                    "sql": f"""SELECT f.name, f.designation, d.dept_name, f.salary, f.experience_years 
FROM faculty f 
JOIN departments d ON f.dept_id = d.dept_id 
ORDER BY {order_col} LIMIT {limit or 10};"""
                }

            # Pattern: All courses offered with department names
            if "course" in q_lower or "subject" in q_lower:
                order_col = "c.course_name ASC" if is_alphabetical else "c.course_id ASC"
                return {
                    "intent": "List Courses",
                    "entities": ["Courses", "Credits", "Departments"],
                    "limit": limit or settings.max_query_rows,
                    "sort_by": None,
                    "sql": f"""SELECT c.course_id, c.course_name, d.dept_name, c.credits, c.semester 
FROM courses c 
JOIN departments d ON c.dept_id = d.dept_id 
ORDER BY {order_col} LIMIT {limit or settings.max_query_rows};"""
                }

            # Pattern: Search for a specific student name
            name_match = re.search(r'\b(?:student named|details of student|details of|named|find student|student)\s+([a-zA-Z]+)\b', q_lower)
            if name_match and "attendance" not in q_lower and "cgpa" not in q_lower:
                candidate_name = name_match.group(1).strip()
                if candidate_name.lower() not in ["all", "the", "a", "an", "names", "list", "show", "highest", "lowest", "top", "count"]:
                    name_query = candidate_name.capitalize()
                    return {
                        "intent": "Filter by Entity Name",
                        "entities": ["Students", f"Name: {name_query}"],
                        "limit": 1,
                        "sort_by": None,
                        "sql": f"""SELECT s.student_id, s.name, s.email, d.dept_name, s.cgpa, s.year 
FROM students s 
LEFT JOIN departments d ON s.dept_id = d.dept_id 
WHERE LOWER(s.name) = '{name_query.lower()}';"""
                    }

        # B. E-Commerce Store
        if "products" in table_map and "orders" in table_map:
            # Check for average price of products
            if ("product" in q_lower or "price" in q_lower) and ("average" in q_lower or "avg" in q_lower or "mean" in q_lower):
                return {
                    "intent": "Average Product Price",
                    "entities": ["Products", "Average Price"],
                    "limit": 1,
                    "sort_by": None,
                    "sql": "SELECT ROUND(AVG(price), 2) as average_price, COUNT(product_id) as total_products FROM products;"
                }

            # Pattern: Top selling or highest priced products
            if "product" in q_lower or "price" in q_lower or "expensive" in q_lower or "cost" in q_lower or "stock" in q_lower or "rating" in q_lower:
                lim = limit if limit else 5
                sort_clause = "name ASC" if is_alphabetical else ("rating DESC" if ("rating" in q_lower or "rated" in q_lower) else "price DESC")
                return {
                    "intent": "Get Top Products",
                    "entities": ["Products", "Price", "Rating"],
                    "limit": lim,
                    "sort_by": sort_clause,
                    "sql": f"SELECT name, price, stock_quantity, rating FROM products ORDER BY {sort_clause} LIMIT {lim};"
                }

            # Pattern: Customers (placed BEFORE orders to ensure 'in alphabetical order' correctly queries customers)
            if "customer" in q_lower or "tier" in q_lower or "membership" in q_lower:
                if is_alphabetical or "alphabetical" in q_lower or "name" in q_lower or "list" in q_lower or "who" in q_lower or "all" in q_lower:
                    lim = limit or settings.max_query_rows
                    return {
                        "intent": "List Customers in Alphabetical Order",
                        "entities": ["Customers", "Customer Names"],
                        "limit": lim,
                        "sort_by": "Customer Name ASC",
                        "sql": f"SELECT customer_id, name as customer_name, email, city, membership_tier FROM customers ORDER BY customer_name ASC LIMIT {lim};"
                    }
                return {
                    "intent": "Customer Distribution",
                    "entities": ["Customers", "Membership Tier"],
                    "limit": None,
                    "sort_by": "Customer Count DESC",
                    "sql": "SELECT membership_tier, COUNT(customer_id) as customer_count FROM customers GROUP BY membership_tier ORDER BY customer_count DESC;"
                }

            # Pattern: Total sales or orders
            has_order_term = ("order" in q_lower and "alphabetical" not in q_lower and "in order" not in q_lower) or any(k in q_lower for k in ["orders", "sales", "revenue", "order status", "placed order", "order id"])
            if has_order_term:
                if "customer" in q_lower:
                    return {
                        "intent": "Orders with Customer Names",
                        "entities": ["Orders", "Customers", "Revenue"],
                        "limit": limit or 10,
                        "sort_by": "Order Date DESC",
                        "sql": """SELECT o.order_id, c.name as customer_name, c.email, o.total_amount, o.status, o.order_date 
FROM orders o 
JOIN customers c ON o.customer_id = c.customer_id 
ORDER BY o.order_date DESC LIMIT 10;"""
                    }
                # Check for single total revenue aggregate
                if ("total revenue" in q_lower or "overall revenue" in q_lower or "total sales" in q_lower) and "status" not in q_lower and "by" not in q_lower:
                    return {
                        "intent": "Total Revenue",
                        "entities": ["Orders", "Total Revenue"],
                        "limit": 1,
                        "sort_by": None,
                        "sql": "SELECT ROUND(SUM(total_amount), 2) as total_revenue, COUNT(order_id) as total_orders FROM orders;"
                    }
                return {
                    "intent": "Order Summary & Revenue",
                    "entities": ["Orders", "Total Amount"],
                    "limit": None,
                    "sort_by": "Total Revenue DESC",
                    "sql": """SELECT status, COUNT(order_id) as total_orders, ROUND(SUM(total_amount), 2) as total_revenue 
FROM orders 
GROUP BY status;"""
                }

        # C. Healthcare
        if "patients" in table_map and "doctors" in table_map and "appointments" in table_map and "departments" in table_map:
            # Pattern: Doctors by specialization, department, or experience
            if "doctor" in q_lower or "specialization" in q_lower or "fee" in q_lower or "experience" in q_lower or "cardio" in q_lower or "neuro" in q_lower:
                # Check for average consultation fee
                if "average" in q_lower or "avg" in q_lower or "mean" in q_lower:
                    return {
                        "intent": "Average Consultation Fee",
                        "entities": ["Doctors", "Average Consultation Fee"],
                        "limit": 1,
                        "sort_by": None,
                        "sql": "SELECT ROUND(AVG(consultation_fee), 2) as average_fee, COUNT(doctor_id) as total_doctors FROM doctors;"
                    }

                dept_filter = None
                if "cardio" in q_lower:
                    dept_filter = "Cardiology"
                elif "neuro" in q_lower:
                    dept_filter = "Neurology"
                elif "ortho" in q_lower:
                    dept_filter = "Orthopedics"
                elif "pediatric" in q_lower:
                    dept_filter = "Pediatrics"

                where_clause = f"WHERE dep.dept_name = '{dept_filter}' OR d.specialization LIKE '%{dept_filter[:6]}%'" if dept_filter else ""
                order_col = "d.name ASC" if is_alphabetical else "d.experience_years DESC"
                lim_clause = f"LIMIT {limit}" if limit else ("LIMIT 10" if not dept_filter else "")

                return {
                    "intent": "List Doctors",
                    "entities": ["Doctors", dept_filter] if dept_filter else ["Doctors", "Specialization"],
                    "limit": limit or (10 if not dept_filter else None),
                    "sort_by": "Name ASC" if is_alphabetical else "Experience DESC",
                    "sql": f"""SELECT d.name, d.specialization, dep.dept_name, d.consultation_fee, d.experience_years 
FROM doctors d 
JOIN departments dep ON d.dept_id = dep.dept_id 
{where_clause} 
ORDER BY {order_col} {lim_clause};""".strip()
                }

            # Pattern: Patients
            if "patient" in q_lower:
                if is_alphabetical or "name" in q_lower or "list" in q_lower:
                    return {
                        "intent": "List Patients by Name",
                        "entities": ["Patients", "Names"],
                        "limit": limit or settings.max_query_rows,
                        "sort_by": "Name ASC",
                        "sql": f"SELECT name, age, gender, blood_group, city FROM patients ORDER BY name ASC LIMIT {limit or settings.max_query_rows};"
                    }
                if "blood" in q_lower:
                    return {
                        "intent": "Patient Demographics",
                        "entities": ["Patients", "Blood Group"],
                        "limit": None,
                        "sort_by": "Patient Count DESC",
                        "sql": "SELECT blood_group, COUNT(patient_id) as patient_count FROM patients GROUP BY blood_group;"
                    }

            # Pattern: Billings with Patient Names
            if "bill" in q_lower or "payment" in q_lower or "amount" in q_lower:
                if "patient" in q_lower or "name" in q_lower:
                    return {
                        "intent": "Billings with Patient Names",
                        "entities": ["Billings", "Patients", "Amounts"],
                        "limit": limit or 10,
                        "sort_by": "Amount DESC",
                        "sql": """SELECT b.bill_id, p.name as patient_name, b.amount, b.payment_status, b.bill_date 
FROM billings b 
JOIN patients p ON b.patient_id = p.patient_id 
ORDER BY b.amount DESC LIMIT 10;"""
                    }
                if ("total amount" in q_lower or "total billing" in q_lower or "overall amount" in q_lower) and "status" not in q_lower and "by" not in q_lower:
                    return {
                        "intent": "Total Billing Amount",
                        "entities": ["Billings", "Total Amount"],
                        "limit": 1,
                        "sort_by": None,
                        "sql": "SELECT ROUND(SUM(amount), 2) as total_amount, COUNT(bill_id) as total_bills FROM billings;"
                    }
                return {
                    "intent": "Billing Summary",
                    "entities": ["Billings", "Payment Status"],
                    "limit": None,
                    "sort_by": "Total Amount DESC",
                    "sql": "SELECT payment_status, COUNT(bill_id) as bill_count, ROUND(SUM(amount), 2) as total_amount FROM billings GROUP BY payment_status;"
                }

        # D. Hospital & Patient Records (treatments & billing)
        if "treatments" in table_map and "billing" in table_map and "patients" in table_map:
            # Pattern: List all patients in alphabetical order
            if "patient" in q_lower and ("alphabetical" in q_lower or is_alphabetical or "name" in q_lower or "all" in q_lower or "list" in q_lower) and "status" not in q_lower and "count" not in q_lower:
                lim = limit or settings.max_query_rows
                return {
                    "intent": "List Patients by Name",
                    "entities": ["Patients", "Medical Records"],
                    "limit": lim,
                    "sort_by": "Name ASC",
                    "sql": f"SELECT patient_id, name, age, gender, blood_group, city, admission_status FROM patients ORDER BY name ASC LIMIT {lim};"
                }

            # Pattern: Patient count by admission status
            if "patient" in q_lower and ("admission" in q_lower or "status" in q_lower or "count" in q_lower or "how many" in q_lower):
                return {
                    "intent": "Patient Admission Distribution",
                    "entities": ["Patients", "Admission Status"],
                    "limit": None,
                    "sort_by": "Patient Count DESC",
                    "sql": "SELECT admission_status, COUNT(patient_id) as patient_count FROM patients GROUP BY admission_status ORDER BY patient_count DESC;"
                }

            # Pattern: Doctors and specializations
            if "doctor" in q_lower or "specialization" in q_lower or "department" in q_lower:
                lim = limit or 10
                order_col = "name ASC" if is_alphabetical else "experience_years DESC"
                return {
                    "intent": "List Doctors and Specializations",
                    "entities": ["Doctors", "Departments", "Specializations"],
                    "limit": lim,
                    "sort_by": "Name ASC" if is_alphabetical else "Experience DESC",
                    "sql": f"SELECT doctor_id, name, department, specialization, consultation_fee, experience_years FROM doctors ORDER BY {order_col} LIMIT {lim};"
                }

            # Pattern: Top N most expensive treatments
            if "treatment" in q_lower or "procedure" in q_lower or "expensive" in q_lower or "cost" in q_lower or "surgery" in q_lower:
                lim = limit if limit else 3
                return {
                    "intent": "Top Expensive Treatments",
                    "entities": ["Treatments", "Procedures", "Cost"],
                    "limit": lim,
                    "sort_by": "Cost DESC",
                    "sql": f"""SELECT t.procedure_name, p.name as patient_name, d.name as doctor_name, t.diagnosis, t.cost 
FROM treatments t 
JOIN patients p ON t.patient_id = p.patient_id 
JOIN doctors d ON t.doctor_id = d.doctor_id 
ORDER BY t.cost DESC LIMIT {lim};"""
                }

            # Pattern: Total billing amount and insurance coverage by payment status
            if "bill" in q_lower or "insurance" in q_lower or "payment" in q_lower or "amount" in q_lower or "revenue" in q_lower:
                return {
                    "intent": "Hospital Billing Summary",
                    "entities": ["Billing", "Insurance Coverage", "Payment Status"],
                    "limit": None,
                    "sort_by": "Total Amount DESC",
                    "sql": """SELECT payment_status, COUNT(bill_id) as total_bills, ROUND(SUM(total_amount), 2) as total_amount, ROUND(SUM(insurance_covered), 2) as total_insurance_covered 
FROM billing 
GROUP BY payment_status 
ORDER BY total_amount DESC;"""
                }

        # E. Banking & Finance Analytics (branches, accounts, transactions, loans)
        if "accounts" in table_map and "loans" in table_map and "branches" in table_map:
            # Pattern: List all branches in alphabetical order
            if "branch" in q_lower and ("alphabetical" in q_lower or is_alphabetical or "name" in q_lower or "all" in q_lower or "list" in q_lower):
                lim = limit or 10
                return {
                    "intent": "List Branches by Name",
                    "entities": ["Branches", "Assets"],
                    "limit": lim,
                    "sort_by": "Branch Name ASC",
                    "sql": f"SELECT branch_id, branch_name, city, state, manager_name, total_assets FROM branches ORDER BY branch_name ASC LIMIT {lim};"
                }

            # Pattern: Top N accounts with highest balance
            if "account" in q_lower and ("balance" in q_lower or "highest" in q_lower or "top" in q_lower or "rich" in q_lower or "largest" in q_lower):
                lim = limit if limit else 5
                return {
                    "intent": "Top Accounts by Balance",
                    "entities": ["Accounts", "Balance", "Branches"],
                    "limit": lim,
                    "sort_by": "Balance DESC",
                    "sql": f"""SELECT a.account_id, a.customer_name, b.branch_name, a.account_type, a.balance 
FROM accounts a 
LEFT JOIN branches b ON a.branch_id = b.branch_id
ORDER BY a.balance DESC LIMIT {lim};"""
                }

            # Pattern: Total transaction volume and amount by transaction type
            if "transaction" in q_lower or "transfer" in q_lower or "deposit" in q_lower or "withdrawal" in q_lower:
                return {
                    "intent": "Transaction Volume by Type",
                    "entities": ["Transactions", "Volume", "Type"],
                    "limit": None,
                    "sort_by": "Total Volume DESC",
                    "sql": """SELECT transaction_type, COUNT(transaction_id) as transaction_count, ROUND(SUM(amount), 2) as total_volume 
FROM transactions 
GROUP BY transaction_type 
ORDER BY total_volume DESC;"""
                }

            # Pattern: Loans with interest rate filter (e.g. above 7%)
            if "loan" in q_lower and ("interest" in q_lower or "rate" in q_lower or ">" in q_lower or "above" in q_lower or "higher than" in q_lower or "more than" in q_lower):
                thresh_m = re.search(r'(\d+(?:\.\d+)?)', q_lower)
                rate_thresh = float(thresh_m.group(1)) if thresh_m else 7.0
                return {
                    "intent": "Filter High Interest Loans",
                    "entities": ["Loans", f"Interest > {rate_thresh}%"],
                    "limit": limit or 10,
                    "sort_by": "Interest Rate DESC",
                    "sql": f"SELECT loan_id, customer_name, loan_type, loan_amount, interest_rate, status FROM loans WHERE interest_rate > {rate_thresh} ORDER BY interest_rate DESC LIMIT {limit or 10};"
                }

            # Pattern: Total loan amount and count by loan status
            if "loan" in q_lower:
                return {
                    "intent": "Loan Portfolio Summary",
                    "entities": ["Loans", "Status", "Amount"],
                    "limit": None,
                    "sort_by": "Total Amount DESC",
                    "sql": """SELECT status as loan_status, COUNT(loan_id) as total_loans, ROUND(SUM(loan_amount), 2) as total_loan_amount 
FROM loans 
GROUP BY status 
ORDER BY total_loan_amount DESC;"""
                }

        # -------------------------------------------------------------
        # 3. Smart Schema-Aware Generic Parser for Any Table / CSV
        # -------------------------------------------------------------
        if not tables:
            return {
                "intent": "Empty Database",
                "entities": [],
                "limit": None,
                "sort_by": None,
                "sql": "SELECT 1 WHERE 1=0;"
            }

        # 3.1 Check if query asks for names or people, prioritize table with 'name' column
        matched_table = None
        if "name" in q_lower or "people" in q_lower or is_alphabetical:
            for t in tables:
                col_names = [c["name"].lower() for c in t.get("columns", [])]
                if "name" in col_names or any("name" in cn for cn in col_names):
                    matched_table = t
                    break

        if not matched_table:
            for t in tables:
                t_name = t["name"].lower()
                if t_name in q_lower or t_name.rstrip('s') in q_lower or t_name + 's' in q_lower:
                    matched_table = t
                    break

        # Check if any column name belongs to a table
        if not matched_table:
            for t in tables:
                col_names = [c["name"].lower() for c in t.get("columns", [])]
                if any(cn in q_lower or cn.replace('_', ' ') in q_lower for cn in col_names if len(cn) > 2):
                    matched_table = t
                    break

        # If still no match and query does not relate to database schema, explain limitation rather than guessing
        if not matched_table:
            has_data_query_intent = any(k in q_lower for k in [
                "select", "list", "show", "find", "get", "display", "all", "top", "highest",
                "lowest", "average", "avg", "mean", "sum", "total", "count", "how many",
                "order by", "sort", "filter", "where", "group by", "records", "rows", "table", "data"
            ])
            if len(tables) == 1 and has_data_query_intent:
                matched_table = tables[0]
            else:
                db_name = schema_data.get("database_name", "the database")
                available_tables = ", ".join([f"'{t['name']}'" for t in tables])
                return {
                    "intent": "Unsupported Query",
                    "entities": [],
                    "limit": 0,
                    "sort_by": None,
                    "sql": "",
                    "unsupported": True,
                    "explanation": f"The question '{user_query}' cannot be answered from {db_name}. Available tables: {available_tables}. Please ask a question related to the database records."
                }

        target_table = matched_table
        table_name = target_table["name"]
        columns = target_table.get("columns", [])

        # Categorize columns
        numeric_cols = []
        text_cols = []
        date_cols = []
        name_col = None
        for col in columns:
            c_name = col["name"]
            c_type = str(col.get("type", "")).upper()
            if "name" in c_name.lower():
                name_col = c_name
            if any(num_type in c_type for num_type in ["INT", "REAL", "FLOAT", "DOUBLE", "NUMERIC", "DECIMAL"]):
                if not col.get("is_primary_key") and not c_name.endswith("_id") and c_name != "id":
                    numeric_cols.append(c_name)
            elif any(d_type in c_type for d_type in ["DATE", "TIME"]):
                date_cols.append(c_name)
            else:
                if not col.get("is_primary_key"):
                    text_cols.append(c_name)

        # 3.2 Check for Aggregation Patterns
        is_count = any(k in q_lower for k in ["how many", "count", "number of", "total count"])
        is_avg = any(k in q_lower for k in ["average", "avg", "mean"])
        is_sum = any(k in q_lower for k in ["sum of", "total sum", "total revenue", "total amount", "total sales", "overall"])
        is_max = any(k in q_lower for k in ["max", "maximum", "highest", "topmost", "peak"])
        is_min = any(k in q_lower for k in ["min", "minimum", "lowest", "least", "cheapest"])

        # Check for matching column names in user query
        matched_col = None
        for col in columns:
            if col["name"].lower() in q_lower:
                matched_col = col["name"]
                break

        # Group-by categorical column if mentioned
        group_col = None
        for c in text_cols:
            if c.lower() in q_lower:
                group_col = c
                break

        # Aggregate SQL Generation
        if is_avg and (numeric_cols or matched_col):
            num_target = matched_col if matched_col in numeric_cols else (numeric_cols[0] if numeric_cols else columns[0]["name"])
            if group_col:
                return {
                    "intent": "Average Aggregation by Group",
                    "entities": [table_name, group_col, num_target],
                    "limit": None,
                    "sort_by": f"avg_{num_target} DESC",
                    "sql": f'SELECT "{group_col}", ROUND(AVG("{num_target}"), 2) as avg_{num_target} FROM "{table_name}" GROUP BY "{group_col}" ORDER BY avg_{num_target} DESC;'
                }
            return {
                "intent": "Average Calculation",
                "entities": [table_name, num_target],
                "limit": 1,
                "sort_by": None,
                "sql": f'SELECT ROUND(AVG("{num_target}"), 2) as average_{num_target} FROM "{table_name}";'
            }

        if is_sum and (numeric_cols or matched_col):
            num_target = matched_col if matched_col in numeric_cols else (numeric_cols[0] if numeric_cols else columns[0]["name"])
            if group_col:
                return {
                    "intent": "Sum Aggregation by Group",
                    "entities": [table_name, group_col, num_target],
                    "limit": None,
                    "sort_by": f"total_{num_target} DESC",
                    "sql": f'SELECT "{group_col}", ROUND(SUM("{num_target}"), 2) as total_{num_target} FROM "{table_name}" GROUP BY "{group_col}" ORDER BY total_{num_target} DESC;'
                }
            return {
                "intent": "Total Sum Calculation",
                "entities": [table_name, num_target],
                "limit": 1,
                "sort_by": None,
                "sql": f'SELECT ROUND(SUM("{num_target}"), 2) as total_{num_target} FROM "{table_name}";'
            }

        if is_count:
            if group_col:
                return {
                    "intent": "Count Aggregation by Group",
                    "entities": [table_name, group_col],
                    "limit": None,
                    "sort_by": "total_count DESC",
                    "sql": f'SELECT "{group_col}", COUNT(*) as total_count FROM "{table_name}" GROUP BY "{group_col}" ORDER BY total_count DESC;'
                }
            return {
                "intent": "Total Record Count",
                "entities": [table_name],
                "limit": 1,
                "sort_by": None,
                "sql": f'SELECT COUNT(*) as total_records FROM "{table_name}";'
            }

        # 3.3 Sorting & Ordering
        order_clause = ""
        sort_by_label = None
        if is_alphabetical and (name_col or text_cols):
            target_text = name_col if name_col else text_cols[0]
            order_clause = f' ORDER BY "{target_text}" ASC'
            sort_by_label = f"{target_text} ASC"
        elif is_max or any(k in q_lower for k in ["top", "highest", "best", "greatest", "desc"]):
            target_num = matched_col if matched_col in numeric_cols else (numeric_cols[0] if numeric_cols else None)
            if target_num:
                order_clause = f' ORDER BY "{target_num}" DESC'
                sort_by_label = f"{target_num} DESC"
        elif is_min or any(k in q_lower for k in ["lowest", "least", "bottom", "worst", "asc", "cheapest"]):
            target_num = matched_col if matched_col in numeric_cols else (numeric_cols[0] if numeric_cols else None)
            if target_num:
                order_clause = f' ORDER BY "{target_num}" ASC'
                sort_by_label = f"{target_num} ASC"

        # 3.4 Filter conditions (numeric + text equality + starts with)
        where_conditions = []
        comp_match = re.search(r'([><=]=?)\s*([0-9]+(?:\.[0-9]+)?)', q_lower)
        if comp_match and numeric_cols:
            op = comp_match.group(1)
            val = comp_match.group(2)
            target_num = matched_col if matched_col in numeric_cols else numeric_cols[0]
            where_conditions.append(f'"{target_num}" {op} {val}')

        # Text column specific matching (e.g. "section A", "for section A", "status = pending")
        for tc in text_cols:
            tc_low = tc.lower()
            pattern = rf'\b{tc_low}\s*(?:is\s+|of\s+|for\s+|=)?\s*["\']?([a-zA-Z0-9_-]+)["\']?'
            tc_match = re.search(pattern, q_lower)
            if tc_match:
                val = tc_match.group(1).strip()
                if val.lower() not in ["the", "a", "of", "and", "in", "with", "all"]:
                    where_conditions.append(f'LOWER("{tc}") = \'{val.lower()}\'')
                elif val.upper() in ["A", "B", "C", "D", "E", "F"]:
                    where_conditions.append(f'LOWER("{tc}") = \'{val.lower()}\'')

        # Text starts with
        starts_m = _STARTING_LETTER_RE.search(q_lower)
        if starts_m and (name_col or text_cols):
            target_t = name_col if name_col else text_cols[0]
            letter = starts_m.group(1).lower()
            norm_t = _strip_honorifics_sql(f'"{target_t}"')
            where_conditions.append(f"{norm_t} LIKE '{letter}%'")

        # Check if user explicitly asked for an attribute ("what is the X of Y" or "who is the X of Y")
        # that does not exist in target_table columns, rather than generating an unrelated blind fallback
        attr_query_match = re.search(r'\b(?:what is the|who is the|show the|give me the)\s+([a-zA-Z0-9_\s]{2,25}?)\s+(?:of|for|in)\b', q_lower)
        if attr_query_match:
            cand_attr = attr_query_match.group(1).strip()
            cand_clean = re.sub(r'^(?:the|a|an)\s+', '', cand_attr).strip()
            all_col_names = [c["name"].lower() for c in target_table.get("columns", [])]
            col_match_found = any(c in cand_clean or cand_clean in c for c in all_col_names)
            ignored_generic = ["name", "details", "info", "record", "records", "data", "status", "overview", "list"]
            if not col_match_found and cand_clean not in ignored_generic:
                return {
                    "intent": "Unsupported Attribute",
                    "entities": [table_name, cand_clean],
                    "limit": None,
                    "sort_by": None,
                    "unsupported": True,
                    "explanation": f"Cannot verify: The requested attribute ('{cand_clean}') does not exist in the database schema for {table_name}."
                }

        where_clause = f" WHERE {' AND '.join(where_conditions)}" if where_conditions else ""
        lim_clause = f" LIMIT {limit or settings.max_query_rows}"
        generated_sql = f'SELECT * FROM "{table_name}"{where_clause}{order_clause}{lim_clause};'

        return {
            "intent": "Schema Heuristic Query",
            "entities": [table_name],
            "limit": limit or settings.max_query_rows,
            "sort_by": sort_by_label,
            "sql": generated_sql
        }



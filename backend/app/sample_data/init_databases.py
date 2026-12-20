"""
Initializes sample SQLite databases with rich, realistic data for:
1. College Records (students, departments, courses, enrollments, attendance, faculty)
2. E-Commerce Store (customers, products, orders, order_items, categories)
3. Healthcare Records (patients, doctors, appointments, departments, billings)
"""

import os
import sqlite3
import random

PUBLIC_DEMO = os.getenv("NEURAX_PUBLIC_DEMO") == "1"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if PUBLIC_DEMO:
    BASE_DIR = os.path.join(os.path.dirname(BASE_DIR), "demo_data")

def init_college_db():
    db_path = os.path.join(BASE_DIR, "college_records.db")
    if os.path.exists(db_path):
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Tables
    cursor.execute("""
    CREATE TABLE departments (
        dept_id INTEGER PRIMARY KEY,
        dept_name TEXT NOT NULL,
        hod TEXT NOT NULL,
        building TEXT NOT NULL,
        budget REAL NOT NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE students (
        student_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        dept_id INTEGER NOT NULL,
        cgpa REAL NOT NULL,
        year INTEGER NOT NULL,
        gender TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT NOT NULL,
        city TEXT NOT NULL,
        FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE courses (
        course_id TEXT PRIMARY KEY,
        course_name TEXT NOT NULL,
        dept_id INTEGER NOT NULL,
        credits INTEGER NOT NULL,
        semester INTEGER NOT NULL,
        FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE faculty (
        faculty_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        dept_id INTEGER NOT NULL,
        designation TEXT NOT NULL,
        salary REAL NOT NULL,
        experience_years INTEGER NOT NULL,
        FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE enrollments (
        enrollment_id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        course_id TEXT NOT NULL,
        semester INTEGER NOT NULL,
        grade TEXT NOT NULL,
        marks INTEGER NOT NULL,
        FOREIGN KEY (student_id) REFERENCES students(student_id),
        FOREIGN KEY (course_id) REFERENCES courses(course_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE attendance (
        attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        course_id TEXT NOT NULL,
        total_classes INTEGER NOT NULL,
        attended_classes INTEGER NOT NULL,
        attendance_percentage REAL NOT NULL,
        FOREIGN KEY (student_id) REFERENCES students(student_id),
        FOREIGN KEY (course_id) REFERENCES courses(course_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE sections (
        section TEXT PRIMARY KEY,
        tutor_name TEXT NOT NULL,
        student_strength INTEGER NOT NULL,
        aia_faculty TEXT NOT NULL,
        rdbms_faculty TEXT NOT NULL,
        adt_faculty TEXT NOT NULL,
        os_faculty TEXT NOT NULL,
        java_faculty TEXT NOT NULL,
        avg_pass_pct REAL NOT NULL,
        avg_attendance_pct REAL NOT NULL
    );
    """)

    # Seed Departments
    departments = [
        (1, 'Computer Science and Engineering', 'Dr. Ramesh Kumar', 'Block A', 1500000.0),
        (2, 'Artificial Intelligence and Data Science', 'Dr. Ananya Sharma', 'Block A', 1800000.0),
        (3, 'Information Technology', 'Dr. Senthil Nathan', 'Block B', 1200000.0),
        (4, 'Electronics and Communication', 'Dr. Radhika Menon', 'Block C', 1400000.0),
        (5, 'Mechanical Engineering', 'Dr. Rajesh Patel', 'Block D', 1100000.0)
    ]
    cursor.executemany("INSERT INTO departments VALUES (?, ?, ?, ?, ?)", departments)

    # Seed Sections
    sections = [
        ('A', 'Mrs RAASHMA', 82, 'Mrs SUBASHREE', 'Mrs RAASHMA', 'Mrs KEERTHANA', 'Mrs RENY', 'Mr BALAJI', 78.0, 87.0),
        ('B', 'Mrs SANDHYA', 82, 'Mrs SUBASHREE', 'Mrs MADHUMITHA', 'Mr ANAND', 'Mr PRIYANKA', 'Mrs SUSHILA', 66.0, 82.0),
        ('C', 'Mr SENTHIL KUMAR', 82, 'Mr WAASIM RAJA', 'Mr JOHN', 'Mrs KEERTHANA', 'Mr NIKHIL', 'Mrs STENNI MARTIN', 64.0, 72.0),
        ('D', 'Mr KUMAR', 83, 'Mrs DHARANYA', 'Mr SENTHIL KUMAR', 'Mr THARUN', 'Mrs MADHUMITHA', 'Mr ARUN KUMAR', 60.0, 86.0),
        ('E', 'Mrs SUSHILA', 80, 'Mr DILIP KUMAR', 'Mr WAASIM RAJA', 'Mr THARUN', 'Mrs SUSHILA', 'Mrs MALATHI', 60.0, 70.0),
        ('F', 'Mr PUGALENDHI', 82, 'Mr DILIP KUMAR', 'Mr PUGALENDHI', 'Mrs KEERTHANA', 'Mrs SUJATHA', 'Mrs MADHUMITHA', 62.0, 79.0),
        ('G', 'Mrs SUJATHA', 81, 'Mrs MANOKARI', 'Mr SENTHIL KUMAR', 'Mr ANAND', 'Mrs STENNI MARTIN', 'Mrs SUJATHA', 89.0, 86.0)
    ]
    if PUBLIC_DEMO:
        sections = [
            (label, f"Tutor {label}", 26 + index,
             *(f"Demo Instructor {role}" for role in range(1, 6)),
             70.0 + index, 80.0 + index)
            for index, label in enumerate("ABCDEFG")
        ]
    cursor.executemany("INSERT INTO sections VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", sections)

    # Seed Students (top records specifically match PPT: Arun, Divya, Karthik, Meena, Rohit)
    students = [
        (101, 'Arun', 1, 9.85, 4, 'Male', 'arun@college.edu', '9876543210', 'Chennai'),
        (102, 'Divya', 2, 9.62, 3, 'Female', 'divya@college.edu', '9876543211', 'Coimbatore'),
        (103, 'Karthik', 1, 9.41, 4, 'Male', 'karthik@college.edu', '9876543212', 'Bangalore'),
        (104, 'Meena', 2, 9.32, 2, 'Female', 'meena@college.edu', '9876543213', 'Madurai'),
        (105, 'Rohit', 3, 9.21, 3, 'Male', 'rohit@college.edu', '9876543214', 'Hyderabad'),
        (106, 'Priya', 4, 9.15, 4, 'Female', 'priya@college.edu', '9876543215', 'Chennai'),
        (107, 'Sanjay', 2, 8.95, 2, 'Male', 'sanjay@college.edu', '9876543216', 'Coimbatore'),
        (108, 'Ananya', 1, 8.88, 3, 'Female', 'ananya@college.edu', '9876543217', 'Bangalore'),
        (109, 'Vignesh', 5, 8.75, 4, 'Male', 'vignesh@college.edu', '9876543218', 'Salem'),
        (110, 'Sneha', 3, 8.65, 2, 'Female', 'sneha@college.edu', '9876543219', 'Tiruchirappalli'),
        (111, 'Rahul', 4, 8.45, 1, 'Male', 'rahul@college.edu', '9876543220', 'Madurai'),
        (112, 'Harini', 2, 8.30, 1, 'Female', 'harini@college.edu', '9876543221', 'Chennai'),
        (113, 'Deepak', 5, 7.80, 2, 'Male', 'deepak@college.edu', '9876543222', 'Coimbatore'),
        (114, 'Kavya', 3, 7.65, 1, 'Female', 'kavya@college.edu', '9876543223', 'Hyderabad'),
        (115, 'Manoj', 1, 7.40, 3, 'Male', 'manoj@college.edu', '9876543224', 'Salem'),
        (116, 'Swetha', 4, 7.20, 2, 'Female', 'swetha@college.edu', '9876543225', 'Chennai'),
        (117, 'Naveen', 5, 6.90, 4, 'Male', 'naveen@college.edu', '9876543226', 'Erode'),
        (118, 'Pooja', 2, 8.10, 3, 'Female', 'pooja@college.edu', '9876543227', 'Bangalore'),
        (119, 'Suresh', 3, 6.85, 2, 'Male', 'suresh@college.edu', '9876543228', 'Tiruppur'),
        (120, 'Nithya', 1, 9.05, 4, 'Female', 'nithya@college.edu', '9876543229', 'Coimbatore')
    ]
    if PUBLIC_DEMO:
        students = [
            (*row[:6], f"student{row[0]}@example.invalid", f"DEMO-{row[0]}", row[8])
            for row in students
        ]
    cursor.executemany("INSERT INTO students VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", students)

    # Seed Courses
    courses = [
        ('CS101', 'Data Structures and Algorithms', 1, 4, 3),
        ('CS102', 'Database Management Systems', 1, 4, 4),
        ('AI201', 'Machine Learning Foundations', 2, 4, 5),
        ('AI202', 'Natural Language Processing', 2, 3, 6),
        ('IT301', 'Cloud Computing & DevOps', 3, 3, 5),
        ('EC401', 'Digital Signal Processing', 4, 4, 4),
        ('ME501', 'Thermodynamics & Heat Transfer', 5, 4, 3)
    ]
    cursor.executemany("INSERT INTO courses VALUES (?, ?, ?, ?, ?)", courses)

    # Seed Faculty
    faculty = [
        (1, 'Dr. Ramesh Kumar', 1, 'Professor & HOD', 140000.0, 18),
        (2, 'Dr. Ananya Sharma', 2, 'Associate Professor & HOD', 135000.0, 14),
        (3, 'Dr. Senthil Nathan', 3, 'Professor & HOD', 130000.0, 16),
        (4, 'Dr. Radhika Menon', 4, 'Professor & HOD', 125000.0, 15),
        (5, 'Dr. Rajesh Patel', 5, 'Professor & HOD', 120000.0, 12),
        (6, 'Dr. Malathi Sundaram', 1, 'Assistant Professor', 85000.0, 6),
        (7, 'Dr. Vikram Reddy', 2, 'Assistant Professor', 90000.0, 7),
        (8, 'Dr. Kavitha Chandran', 3, 'Assistant Professor', 82000.0, 5)
    ]
    cursor.executemany("INSERT INTO faculty VALUES (?, ?, ?, ?, ?, ?)", faculty)

    # Seed Enrollments
    for s_id, _, dept_id, cgpa, _, _, _, _, _ in students:
        c_list = ['CS101', 'CS102'] if dept_id == 1 else (['AI201', 'AI202'] if dept_id == 2 else ['IT301', 'CS102'])
        for c_id in c_list:
            if cgpa >= 9.0:
                grade, marks = ('O', 96) if random.random() > 0.3 else ('A+', 89)
            elif cgpa >= 8.0:
                grade, marks = ('A+', 88) if random.random() > 0.5 else ('A', 82)
            else:
                grade, marks = ('B+', 76) if random.random() > 0.4 else ('B', 68)
            cursor.execute("INSERT INTO enrollments (student_id, course_id, semester, grade, marks) VALUES (?, ?, ?, ?, ?)",
                           (s_id, c_id, 4, grade, marks))

    # Seed Attendance (deterministic: Arun 96%, Divya 94%, Karthik 91%, with low attendance < 75% for 117, 119, 115)
    attendance_map = {
        101: (100, 96, 96.0),  # Arun
        102: (100, 94, 94.0),  # Divya
        103: (100, 91, 91.0),  # Karthik
        104: (60, 53, 88.33), # Meena
        105: (60, 52, 86.67), # Rohit
        106: (60, 51, 85.0),  # Priya
        107: (60, 50, 83.33), # Sanjay
        108: (60, 49, 81.67), # Ananya
        109: (60, 48, 80.0),  # Vignesh
        110: (60, 47, 78.33), # Sneha
        111: (60, 46, 76.67), # Rahul
        112: (60, 45, 75.0),  # Harini
        113: (60, 46, 76.67), # Deepak
        114: (60, 47, 78.33), # Kavya
        115: (60, 42, 70.0),  # Manoj (< 75%)
        116: (60, 46, 76.67), # Swetha
        117: (60, 38, 63.33), # Naveen (< 75%)
        118: (60, 49, 81.67), # Pooja
        119: (60, 41, 68.33), # Suresh (< 75%)
        120: (60, 54, 90.0),  # Nithya
    }
    for s_id, _, _, _, _, _, _, _, _ in students:
        total, attended, pct = attendance_map.get(s_id, (60, 48, 80.0))
        cursor.execute("INSERT INTO attendance (student_id, course_id, total_classes, attended_classes, attendance_percentage) VALUES (?, ?, ?, ?, ?)",
                       (s_id, 'CS102', total, attended, pct))

    conn.commit()
    conn.close()
    print(f"Created {db_path}")

def init_ecommerce_db():
    db_path = os.path.join(BASE_DIR, "ecommerce_store.db")
    if os.path.exists(db_path):
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE categories (
        category_id INTEGER PRIMARY KEY,
        category_name TEXT NOT NULL,
        description TEXT
    );
    """)

    cursor.execute("""
    CREATE TABLE products (
        product_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        category_id INTEGER NOT NULL,
        price REAL NOT NULL,
        stock_quantity INTEGER NOT NULL,
        rating REAL NOT NULL,
        FOREIGN KEY (category_id) REFERENCES categories(category_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE customers (
        customer_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        city TEXT NOT NULL,
        membership_tier TEXT NOT NULL,
        join_date TEXT NOT NULL,
        total_spent REAL NOT NULL DEFAULT 0.0
    );
    """)

    cursor.execute("""
    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL,
        order_date TEXT NOT NULL,
        total_amount REAL NOT NULL,
        status TEXT NOT NULL,
        payment_method TEXT NOT NULL,
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE order_items (
        item_id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(order_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id)
    );
    """)

    categories = [
        (1, 'Laptops', 'High performance 2026 laptops, ultrabooks, and workstations'),
        (2, 'Smartphones', 'Latest 2026 5G flagship smartphones'),
        (3, 'Tablets', 'Ultra-thin OLED pro tablets and creative styluses'),
        (4, 'Audio', 'Noise cancelling headphones and premium acoustics')
    ]
    cursor.executemany("INSERT INTO categories VALUES (?, ?, ?)", categories)

    products = [
        (1, 'MacBook Pro M5 Max (2026)', 1, 249900.0, 25, 4.9),
        (2, 'Samsung Galaxy S26 Ultra 5G', 2, 139999.0, 45, 4.9),
        (3, 'iPhone 18 Pro Max (2026)', 2, 159900.0, 35, 4.8),
        (4, 'Dell XPS 16 OLED (2026)', 1, 189990.0, 20, 4.7),
        (5, 'Google Pixel 11 Pro XL', 2, 114999.0, 40, 4.8),
        (6, 'iPhone 18 (2026)', 2, 84900.0, 60, 4.7),
        (7, 'Xiaomi 16 Ultra 5G', 2, 99999.0, 30, 4.6),
        (8, 'OnePlus 15 Pro 5G', 2, 74999.0, 55, 4.7),
        (9, 'Vivo X200 Pro+ (2026)', 2, 89999.0, 38, 4.6),
        (10, 'iPad Pro M5 OLED', 3, 109900.0, 42, 4.8),
        (11, 'Sony WH-1000XM6 Headphones', 4, 34990.0, 80, 4.8)
    ]
    cursor.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?, ?)", products)

    customers = [
        (1, 'Alice Johnson', 'alice@gmail.com', 'Mumbai', 'Platinum', '2026-01-15', 319880.0),
        (2, 'Bob Smith', 'bob@yahoo.com', 'Bengaluru', 'Gold', '2026-02-18', 139999.0),
        (3, 'Charlie Brown', 'charlie@outlook.com', 'Delhi', 'Silver', '2026-03-10', 84900.0),
        (4, 'Diana Prince', 'diana@gmail.com', 'Hyderabad', 'Platinum', '2026-04-05', 269800.0),
        (5, 'Evan Wright', 'evan@gmail.com', 'Chennai', 'Bronze', '2026-05-12', 74999.0),
        (6, 'Fiona Gallagher', 'fiona@gmail.com', 'Pune', 'Gold', '2026-06-18', 189990.0)
    ]
    if PUBLIC_DEMO:
        customers = [
            (*row[:2], f"customer{row[0]}@example.invalid", *row[3:])
            for row in customers
        ]
    cursor.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?)", customers)

    orders = [
        (1001, 1, '2026-09-15', 284890.0, 'Completed', 'Credit Card'),
        (1002, 2, '2026-09-20', 139999.0, 'Completed', 'UPI'),
        (1003, 3, '2026-09-28', 84900.0, 'Completed', 'Net Banking'),
        (1004, 4, '2026-10-01', 269800.0, 'Shipped', 'Credit Card'),
        (1005, 5, '2026-10-05', 74999.0, 'Processing', 'Debit Card'),
        (1006, 1, '2026-10-10', 34990.0, 'Completed', 'UPI'),
        (1007, 6, '2026-10-14', 189990.0, 'Completed', 'Credit Card')
    ]
    cursor.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)", orders)

    order_items = [
        (1, 1001, 1, 1, 249900.0),
        (2, 1001, 11, 1, 34990.0),
        (3, 1002, 2, 1, 139999.0),
        (4, 1003, 6, 1, 84900.0),
        (5, 1004, 3, 1, 159900.0),
        (6, 1004, 10, 1, 109900.0),
        (7, 1005, 8, 1, 74999.0),
        (8, 1006, 11, 1, 34990.0),
        (9, 1007, 4, 1, 189990.0)
    ]
    cursor.executemany("INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                       [(o, p, q, u) for _, o, p, q, u in order_items])

    conn.commit()
    conn.close()
    print(f"Created {db_path}")

def init_healthcare_db():
    db_path = os.path.join(BASE_DIR, "healthcare.db")
    if os.path.exists(db_path):
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE departments (
        dept_id INTEGER PRIMARY KEY,
        dept_name TEXT NOT NULL,
        floor INTEGER NOT NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE doctors (
        doctor_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        dept_id INTEGER NOT NULL,
        specialization TEXT NOT NULL,
        consultation_fee REAL NOT NULL,
        experience_years INTEGER NOT NULL,
        FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE patients (
        patient_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        age INTEGER NOT NULL,
        gender TEXT NOT NULL,
        blood_group TEXT NOT NULL,
        city TEXT NOT NULL,
        admission_status TEXT NOT NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE appointments (
        appointment_id INTEGER PRIMARY KEY,
        patient_id INTEGER NOT NULL,
        doctor_id INTEGER NOT NULL,
        appointment_date TEXT NOT NULL,
        diagnosis TEXT NOT NULL,
        status TEXT NOT NULL,
        FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
        FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE billings (
        bill_id INTEGER PRIMARY KEY,
        appointment_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        insurance_covered REAL NOT NULL,
        payment_status TEXT NOT NULL,
        FOREIGN KEY (appointment_id) REFERENCES appointments(appointment_id)
    );
    """)

    departments = [
        (1, 'Cardiology', 3),
        (2, 'Neurology', 4),
        (3, 'Orthopedics', 2),
        (4, 'Pediatrics', 1),
        (5, 'General Medicine', 1)
    ]
    cursor.executemany("INSERT INTO departments VALUES (?, ?, ?)", departments)

    doctors = [
        (1, 'Dr. Robert Chen', 1, 'Interventional Cardiologist', 1500.0, 15),
        (2, 'Dr. Sarah Jenkins', 2, 'Neurologist', 1800.0, 12),
        (3, 'Dr. Marcus Vance', 3, 'Orthopedic Surgeon', 1600.0, 20),
        (4, 'Dr. Emily Watson', 4, 'Pediatrician', 1000.0, 8),
        (5, 'Dr. Alan Shore', 5, 'General Physician', 800.0, 10)
    ]
    cursor.executemany("INSERT INTO doctors VALUES (?, ?, ?, ?, ?, ?)", doctors)

    patients = [
        (1, 'John Doe', 45, 'Male', 'O+', 'San Jose', 'Outpatient'),
        (2, 'Jane Doe', 34, 'Female', 'A+', 'San Francisco', 'Inpatient'),
        (3, 'Michael Scott', 52, 'Male', 'B+', 'Scranton', 'Outpatient'),
        (4, 'Pam Beesly', 29, 'Female', 'O-', 'Scranton', 'Outpatient'),
        (5, 'Jim Halpert', 32, 'Male', 'AB+', 'Philadelphia', 'Inpatient')
    ]
    cursor.executemany("INSERT INTO patients VALUES (?, ?, ?, ?, ?, ?, ?)", patients)

    appointments = [
        (1, 1, 1, '2026-05-10', 'Hypertension', 'Completed'),
        (2, 2, 2, '2026-05-11', 'Migraine', 'Completed'),
        (3, 3, 3, '2026-05-12', 'Knee Sprain', 'Completed'),
        (4, 4, 4, '2026-05-15', 'Routine Checkup', 'Completed'),
        (5, 5, 5, '2026-05-18', 'Viral Fever', 'Completed')
    ]
    cursor.executemany("INSERT INTO appointments VALUES (?, ?, ?, ?, ?, ?)", appointments)

    billings = [
        (1, 1, 12000.0, 9000.0, 'Paid'),
        (2, 2, 24000.0, 18000.0, 'Paid'),
        (3, 3, 15000.0, 10000.0, 'Pending'),
        (4, 4, 3000.0, 2500.0, 'Paid'),
        (5, 5, 4500.0, 3500.0, 'Paid')
    ]
    cursor.executemany("INSERT INTO billings VALUES (?, ?, ?, ?, ?)", billings)

    conn.commit()
    conn.close()
    print(f"Created {db_path}")

def init_hospital_records_db():
    db_path = os.path.join(BASE_DIR, "hospital_records.db")
    if os.path.exists(db_path):
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE patients (
        patient_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        age INTEGER NOT NULL,
        gender TEXT NOT NULL,
        blood_group TEXT NOT NULL,
        city TEXT NOT NULL,
        admission_status TEXT NOT NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE doctors (
        doctor_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        department TEXT NOT NULL,
        specialization TEXT NOT NULL,
        consultation_fee REAL NOT NULL,
        experience_years INTEGER NOT NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE treatments (
        treatment_id INTEGER PRIMARY KEY,
        patient_id INTEGER NOT NULL,
        doctor_id INTEGER NOT NULL,
        diagnosis TEXT NOT NULL,
        procedure_name TEXT NOT NULL,
        treatment_date TEXT NOT NULL,
        cost REAL NOT NULL,
        FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
        FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE billing (
        bill_id INTEGER PRIMARY KEY,
        treatment_id INTEGER NOT NULL,
        total_amount REAL NOT NULL,
        insurance_covered REAL NOT NULL,
        patient_payable REAL NOT NULL,
        payment_status TEXT NOT NULL,
        FOREIGN KEY (treatment_id) REFERENCES treatments(treatment_id)
    );
    """)

    patients = [
        (1, 'Alice Walker', 32, 'Female', 'O+', 'Boston', 'Inpatient'),
        (2, 'Bob Martinez', 47, 'Male', 'A+', 'Chicago', 'Outpatient'),
        (3, 'Catherine Zhang', 28, 'Female', 'B-', 'Seattle', 'Outpatient'),
        (4, 'David Patel', 61, 'Male', 'AB+', 'New York', 'Inpatient'),
        (5, 'Elena Rostova', 54, 'Female', 'O-', 'Austin', 'Discharged'),
        (6, 'Franklin Moore', 39, 'Male', 'A-', 'Denver', 'Outpatient'),
        (7, 'Grace Hopper', 72, 'Female', 'B+', 'San Francisco', 'Inpatient'),
        (8, 'Henry Cavill', 41, 'Male', 'O+', 'Miami', 'Discharged')
    ]
    cursor.executemany("INSERT INTO patients VALUES (?, ?, ?, ?, ?, ?, ?)", patients)

    doctors = [
        (1, 'Dr. Sarah Connor', 'Cardiology', 'Interventional Cardiologist', 2200.0, 16),
        (2, 'Dr. Gregory House', 'Diagnostics & Internal Med', 'Infectious Disease Specialist', 2800.0, 22),
        (3, 'Dr. Meredith Grey', 'General Surgery', 'Chief General Surgeon', 2500.0, 14),
        (4, 'Dr. Stephen Strange', 'Neurology', 'Neurosurgeon', 3100.0, 18),
        (5, 'Dr. Allison Cameron', 'Immunology', 'Clinical Immunologist', 1900.0, 9)
    ]
    cursor.executemany("INSERT INTO doctors VALUES (?, ?, ?, ?, ?, ?)", doctors)

    treatments = [
        (101, 1, 1, 'Coronary Artery Disease', 'Cardiac Angioplasty', '2026-04-10', 85000.0),
        (102, 2, 2, 'Unexplained Pyrexia', 'Diagnostic Lumbar Puncture', '2026-04-12', 12000.0),
        (103, 3, 5, 'Systemic Lupus', 'Immunosuppressive Infusion', '2026-04-15', 24000.0),
        (104, 4, 1, 'Severe Aortic Stenosis', 'Transcatheter Valve Replacement', '2026-04-18', 145000.0),
        (105, 5, 3, 'Acute Cholecystitis', 'Laparoscopic Cholecystectomy', '2026-04-20', 62000.0),
        (106, 6, 2, 'Lyme Disease', 'Targeted Antibiotic Protocol', '2026-04-22', 8500.0),
        (107, 7, 4, 'Benign Meningioma', 'Craniotomy Tumor Resection', '2026-04-25', 189000.0),
        (108, 8, 3, 'Inguinal Hernia', 'Mesh Hernioplasty', '2026-04-28', 41000.0)
    ]
    cursor.executemany("INSERT INTO treatments VALUES (?, ?, ?, ?, ?, ?, ?)", treatments)

    billing = [
        (201, 101, 85000.0, 68000.0, 17000.0, 'Paid'),
        (202, 102, 12000.0, 9000.0, 3000.0, 'Paid'),
        (203, 103, 24000.0, 18000.0, 6000.0, 'Pending'),
        (204, 104, 145000.0, 116000.0, 29000.0, 'Claimed'),
        (205, 105, 62000.0, 49600.0, 12400.0, 'Paid'),
        (206, 106, 8500.0, 6500.0, 2000.0, 'Paid'),
        (207, 107, 189000.0, 151200.0, 37800.0, 'Claimed'),
        (208, 108, 41000.0, 32000.0, 9000.0, 'Pending')
    ]
    cursor.executemany("INSERT INTO billing VALUES (?, ?, ?, ?, ?, ?)", billing)

    conn.commit()
    conn.close()
    print(f"Created {db_path}")

def init_banking_finance_db():
    db_path = os.path.join(BASE_DIR, "banking_finance.db")
    if os.path.exists(db_path):
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE branches (
        branch_id INTEGER PRIMARY KEY,
        branch_name TEXT NOT NULL,
        city TEXT NOT NULL,
        state TEXT NOT NULL,
        manager_name TEXT NOT NULL,
        total_assets REAL NOT NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE accounts (
        account_id INTEGER PRIMARY KEY,
        customer_name TEXT NOT NULL,
        branch_id INTEGER NOT NULL,
        account_type TEXT NOT NULL,
        balance REAL NOT NULL,
        status TEXT NOT NULL,
        open_date TEXT NOT NULL,
        FOREIGN KEY (branch_id) REFERENCES branches(branch_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE transactions (
        transaction_id INTEGER PRIMARY KEY,
        account_id INTEGER NOT NULL,
        transaction_type TEXT NOT NULL,
        amount REAL NOT NULL,
        transaction_date TEXT NOT NULL,
        channel TEXT NOT NULL,
        FOREIGN KEY (account_id) REFERENCES accounts(account_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE loans (
        loan_id INTEGER PRIMARY KEY,
        customer_name TEXT NOT NULL,
        branch_id INTEGER NOT NULL,
        loan_type TEXT NOT NULL,
        loan_amount REAL NOT NULL,
        interest_rate REAL NOT NULL,
        duration_months INTEGER NOT NULL,
        status TEXT NOT NULL,
        FOREIGN KEY (branch_id) REFERENCES branches(branch_id)
    );
    """)

    branches = [
        (1, 'Downtown Financial Center', 'New York', 'NY', 'Victoria Sterling', 450000000.0),
        (2, 'Silicon Valley Metro', 'San Francisco', 'CA', 'Marcus Chen', 620000000.0),
        (3, 'Magnificent Mile Branch', 'Chicago', 'IL', 'Eleanor Vance', 380000000.0),
        (4, 'Austin Tech Ridge', 'Austin', 'TX', 'Javier Ramos', 290000000.0)
    ]
    cursor.executemany("INSERT INTO branches VALUES (?, ?, ?, ?, ?, ?)", branches)

    accounts = [
        (1001, 'Alexander Hamilton', 1, 'Checking', 145000.50, 'Active', '2021-03-15'),
        (1002, 'Benjamin Franklin', 1, 'Money Market', 985000.00, 'Active', '2020-07-22'),
        (1003, 'Ada Lovelace', 2, 'Savings', 1420000.75, 'Active', '2022-01-10'),
        (1004, 'Grace Hopper', 2, 'Checking', 324000.00, 'Active', '2021-11-05'),
        (1005, 'Alan Turing', 3, 'Savings', 876000.25, 'Active', '2023-02-18'),
        (1006, 'Katherine Johnson', 3, 'Certificate of Deposit', 500000.00, 'Active', '2022-09-30'),
        (1007, 'Nikola Tesla', 4, 'Checking', 123500.00, 'Active', '2023-05-12'),
        (1008, 'Marie Curie', 4, 'Money Market', 764000.00, 'Active', '2022-08-19')
    ]
    cursor.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?, ?, ?, ?)", accounts)

    transactions = [
        (5001, 1001, 'Deposit', 50000.00, '2026-05-01', 'Direct Deposit'),
        (5002, 1001, 'Withdrawal', 12000.00, '2026-05-02', 'ATM'),
        (5003, 1002, 'Transfer', 150000.00, '2026-05-03', 'Online Wire'),
        (5004, 1003, 'Deposit', 250000.00, '2026-05-04', 'Mobile Check'),
        (5005, 1003, 'Withdrawal', 45000.00, '2026-05-06', 'Branch Counter'),
        (5006, 1004, 'Deposit', 82000.00, '2026-05-07', 'Direct Deposit'),
        (5007, 1005, 'Transfer', 30000.00, '2026-05-08', 'ACH Transfer'),
        (5008, 1006, 'Deposit', 100000.00, '2026-05-09', 'Branch Counter'),
        (5009, 1007, 'Withdrawal', 8500.00, '2026-05-10', 'ATM'),
        (5010, 1008, 'Deposit', 125000.00, '2026-05-11', 'Mobile Check'),
        (5011, 1002, 'Withdrawal', 20000.00, '2026-05-12', 'ATM'),
        (5012, 1005, 'Deposit', 64000.00, '2026-05-13', 'Direct Deposit')
    ]
    cursor.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?)", transactions)

    loans = [
        (7001, 'Alexander Hamilton', 1, 'Commercial Loan', 4500000.0, 8.75, 60, 'Approved'),
        (7002, 'Ada Lovelace', 2, 'Home Mortgage', 7500000.0, 8.25, 360, 'Approved'),
        (7003, 'Alan Turing', 3, 'Auto Loan', 380000.0, 8.49, 48, 'Approved'),
        (7004, 'Nikola Tesla', 4, 'Commercial Loan', 2200000.0, 9.85, 84, 'Pending'),
        (7005, 'Marie Curie', 4, 'Personal Loan', 250000.0, 10.50, 36, 'Approved'),
        (7006, 'Benjamin Franklin', 1, 'Home Mortgage', 5800000.0, 8.15, 240, 'Approved')
    ]
    cursor.executemany("INSERT INTO loans VALUES (?, ?, ?, ?, ?, ?, ?, ?)", loans)

    conn.commit()
    conn.close()
    print(f"Created {db_path}")

def init_demo_sections():
    """A small fictional substitute for the locally uploaded CSV."""
    path = os.path.join(BASE_DIR, "demo_sections.db")
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS demo_sections (section TEXT PRIMARY KEY, "
            "enrollment INTEGER NOT NULL, capacity INTEGER NOT NULL, "
            "CHECK(enrollment BETWEEN 0 AND capacity))"
        )
        connection.executemany(
            "INSERT OR IGNORE INTO demo_sections VALUES (?, ?, ?)",
            [("Cedar", 28, 32), ("Maple", 31, 32), ("Elm", 24, 30)],
        )


def init_all():
    os.makedirs(BASE_DIR, exist_ok=True)
    init_college_db()
    init_ecommerce_db()
    init_healthcare_db()
    init_hospital_records_db()
    init_banking_finance_db()
    if os.getenv("NEURAX_PUBLIC_DEMO") == "1":
        init_demo_sections()

if __name__ == "__main__":
    init_all()


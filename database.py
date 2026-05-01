"""
database.py — создание и наполнение базы данных SQLite.

Запуск:
    python database.py
"""

import sqlite3
from datetime import datetime, timedelta
import random

DB_PATH = "company.db"


def create_database(db_path: str = DB_PATH) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.executescript("""
        DROP TABLE IF EXISTS sales;
        DROP TABLE IF EXISTS employees;
        DROP TABLE IF EXISTS departments;

        CREATE TABLE departments (
            id      INTEGER PRIMARY KEY,
            name    TEXT    NOT NULL,
            budget  REAL
        );

        CREATE TABLE employees (
            id            INTEGER PRIMARY KEY,
            name          TEXT    NOT NULL,
            department_id INTEGER REFERENCES departments(id),
            salary        REAL,
            hire_date     TEXT,
            position      TEXT
        );

        CREATE TABLE sales (
            id          INTEGER PRIMARY KEY,
            employee_id INTEGER REFERENCES employees(id),
            amount      REAL,
            product     TEXT,
            sale_date   TEXT
        );
    """)

    # Departments
    departments = [
        ("Sales", 500000),
        ("Engineering", 800000),
        ("Marketing", 300000),
    ]
    cur.executemany("INSERT INTO departments (name, budget) VALUES (?, ?)", departments)

    # Get department IDs
    cur.execute("SELECT id, name FROM departments")
    dept_ids = {name: id_ for id_, name in cur.fetchall()}

    # Employees
    employees = [
        ("Alice Johnson", dept_ids["Sales"], 85000, "2022-01-15", "Sales Manager"),
        ("Bob Smith", dept_ids["Sales"], 65000, "2022-03-20", "Sales Rep"),
        ("Charlie Brown", dept_ids["Engineering"], 120000, "2021-06-10", "Senior Engineer"),
        ("Diana Prince", dept_ids["Engineering"], 95000, "2022-02-01", "Software Engineer"),
        ("Eve Wilson", dept_ids["Marketing"], 70000, "2022-04-12", "Marketing Specialist"),
        ("Frank Miller", dept_ids["Sales"], 58000, "2023-01-05", "Junior Sales Rep"),
        ("Grace Lee", dept_ids["Engineering"], 110000, "2021-11-20", "Tech Lead"),
        ("Henry Davis", dept_ids["Marketing"], 68000, "2022-07-08", "Content Manager"),
    ]
    cur.executemany(
        "INSERT INTO employees (name, department_id, salary, hire_date, position) VALUES (?, ?, ?, ?, ?)",
        employees
    )

    # Get employee IDs
    cur.execute("SELECT id, name FROM employees")
    employees_by_name = {name: id_ for id_, name in cur.fetchall()}

    # Sales — generate 15 sales records
    products = ["Laptop", "Software License", "Consulting", "Maintenance", "Cloud Services"]
    
    sales = []
    start_date = datetime(2024, 1, 1)
    for i in range(15):
        employee = random.choice(list(employees_by_name.items()))
        emp_id = employee[1]
        amount = random.randint(1000, 50000)
        product = random.choice(products)
        sale_date = start_date + timedelta(days=random.randint(0, 120))
        sales.append((emp_id, amount, product, sale_date.strftime("%Y-%m-%d")))

    cur.executemany(
        "INSERT INTO sales (employee_id, amount, product, sale_date) VALUES (?, ?, ?, ?)",
        sales
    )

    conn.commit()
    conn.close()
    print("Database created successfully!")


def verify_database(db_path: str = DB_PATH) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    for table in ("departments", "employees", "sales"):
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        count = cur.fetchone()[0]
        print(f"{table}: {count} rows")
    
    # Show sample data
    print("\n=== Sample data ===")
    cur.execute("SELECT name, salary, position FROM employees LIMIT 3")
    for row in cur.fetchall():
        print(f"  Employee: {row[0]}, Salary: ${row[1]}, Position: {row[2]}")
    
    conn.close()


if __name__ == "__main__":
    create_database()
    verify_database()
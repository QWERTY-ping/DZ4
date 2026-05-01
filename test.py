"""
run_tests.py — быстрый запуск 5 SQL тестов без LLM
"""

import sqlite3

DB_PATH = "company.db"

def execute_sql(query: str) -> list:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    try:
        cur.execute(query)
        rows = cur.fetchall()
        headers = [d[0] for d in cur.description] if cur.description else []
        conn.close()
        return {"headers": headers, "rows": rows}
    except Exception as e:
        conn.close()
        return {"error": str(e)}

print("=" * 70)
print(" 5 ТЕСТОВЫХ SQL ЗАПРОСОВ")
print("=" * 70)

# Вопрос 1: Самая высокая зарплата
print("\n 1. Кто получает самую высокую зарплату?")
result = execute_sql("SELECT name, salary FROM employees ORDER BY salary DESC LIMIT 1")
if "error" in result:
    print(f"   Ошибка: {result['error']}")
else:
    for row in result["rows"]:
        print(f"    {row[0]} — ${row[1]:,.0f}")

# Вопрос 2: Продажи по сотрудникам
print("\n 2. Общая сумма продаж по сотрудникам (сортировка по убыванию):")
result = execute_sql("""
    SELECT e.name, COALESCE(SUM(s.amount), 0) as total_sales 
    FROM employees e 
    LEFT JOIN sales s ON e.id = s.employee_id 
    GROUP BY e.id 
    ORDER BY total_sales DESC
""")
if "error" in result:
    print(f"   Ошибка: {result['error']}")
else:
    for row in result["rows"][:5]:
        print(f"   • {row[0]}: ${row[1]:,.0f}")

# Вопрос 3: Отдел с максимальными зарплатами
print("\n 3. Какой отдел тратит больше всего на зарплаты?")
result = execute_sql("""
    SELECT d.name, SUM(e.salary) as total_salary 
    FROM departments d 
    JOIN employees e ON e.department_id = d.id 
    GROUP BY d.id 
    ORDER BY total_salary DESC LIMIT 1
""")
if "error" in result:
    print(f"   Ошибка: {result['error']}")
else:
    for row in result["rows"]:
        print(f"   ✅ {row[0]} — ${row[1]:,.0f}")

# Вопрос 4: Сотрудники с продажами выше среднего
print("\n 4. Сотрудники с продажами выше среднего:")
result = execute_sql("""
    SELECT e.name, SUM(s.amount) as total_sales, COUNT(s.id) as sales_count
    FROM employees e
    JOIN sales s ON e.id = s.employee_id
    GROUP BY e.id
    HAVING SUM(s.amount) > (SELECT AVG(amount) FROM sales)
    ORDER BY total_sales DESC
""")
if "error" in result:
    print(f"   Ошибка: {result['error']}")
else:
    for row in result["rows"]:
        print(f"   {row[0]}: ${row[1]:,.0f} ({row[2]} продаж)")

# Вопрос 5: Лучший месяц по продажам
print("\n 5. В каком месяце были самые большие продажи?")
result = execute_sql("""
    SELECT strftime('%Y-%m', sale_date) as month, SUM(amount) as total, COUNT(*) as sales_count
    FROM sales
    GROUP BY month
    ORDER BY total DESC LIMIT 1
""")
if "error" in result:
    print(f"   Ошибка: {result['error']}")
else:
    for row in result["rows"]:
        print(f"   ✅ {row[0]}: ${row[1]:,.0f} ({row[2]} продаж)")

print("\n" + "=" * 70)
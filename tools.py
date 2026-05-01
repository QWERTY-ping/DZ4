"""
tools.py — инструменты LangGraph-агента
"""

import sqlite3
from langchain.tools import tool

DB_PATH = "company.db"


@tool
def get_schema() -> str:
    """Возвращает схему всех таблиц"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        tables = [row[0] for row in cur.fetchall()]

        parts = []
        for table in tables:
            cur.execute(f"PRAGMA table_info({table})")
            cols = cur.fetchall()
            col_str = ", ".join(f"{c[1]} {c[2]}" for c in cols)
            parts.append(f"TABLE {table} ({col_str})")
            
            # Показываем пример данных
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            count = cur.fetchone()[0]
            parts.append(f"  → {count} rows")

        conn.close()
        return "\n".join(parts)
    except Exception as e:
        return f"ERROR: {e}"


@tool
def execute_sql(query: str) -> str:
    """Выполняет SQL запрос"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(query)

        if query.strip().upper().startswith("SELECT"):
            rows = cur.fetchall()
            if not rows:
                return "Query returned no rows."
            headers = [d[0] for d in cur.description]
            # Форматируем вывод
            lines = [" | ".join(str(h) for h in headers)]
            lines.append("-" * 50)
            for row in rows[:20]:  # Ограничиваем 20 строками
                lines.append(" | ".join(str(v) for v in row))
            if len(rows) > 20:
                lines.append(f"... and {len(rows) - 20} more rows")
            conn.close()
            return "\n".join(lines)

        conn.commit()
        affected = cur.rowcount
        conn.close()
        return f"OK. Rows affected: {affected}"

    except Exception as exc:
        return f"SQL ERROR: {exc}"


@tool
def get_sample_data(table_name: str) -> str:
    """Возвращает первые 3 строки таблицы"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM {table_name} LIMIT 3")
        rows = cur.fetchall()
        
        if not rows:
            return f"Table '{table_name}' has no rows."
        
        headers = [d[0] for d in cur.description]
        lines = [" | ".join(str(h) for h in headers)]
        lines.append("-" * 40)
        for row in rows:
            lines.append(" | ".join(str(v) for v in row))
        conn.close()
        return "\n".join(lines)
        
    except Exception as exc:
        return f"ERROR: {exc}"
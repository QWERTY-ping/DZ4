"""
ollama_agent.py — SQL-агент на LangGraph с Ollama (локально, бесплатно)
"""

import sqlite3
import time
from typing import Annotated, Optional

from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel

DB_PATH = "company.db"

# Создаём LLM через Ollama
llm = ChatOllama(
    model="llama3.2:3b",
    temperature=0,
    base_url="http://localhost:11434",
    num_predict=2048,
)


# Инструменты (упрощённые для совместимости)
def get_schema() -> str:
    """Получить схему БД"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = [row[0] for row in cur.fetchall()]
    
    result = []
    for table in tables:
        cur.execute(f"PRAGMA table_info({table})")
        cols = [f"{c[1]} {c[2]}" for c in cur.fetchall()]
        result.append(f" Table {table}: {', '.join(cols)}")
        
        # Добавляем количество строк
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        count = cur.fetchone()[0]
        result.append(f"   → {count} rows")
    
    conn.close()
    return "\n".join(result)


def execute_sql(query: str) -> str:
    """Выполнить SQL запрос"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(query)
        
        if query.strip().upper().startswith("SELECT"):
            rows = cur.fetchall()
            if not rows:
                return " Нет данных."
            
            headers = [d[0] for d in cur.description]
            lines = [" | ".join(str(h) for h in headers)]
            lines.append("-" * 50)
            for row in rows[:20]:
                lines.append(" | ".join(str(v) for v in row))
            if len(rows) > 20:
                lines.append(f"... и ещё {len(rows) - 20} строк")
            conn.close()
            return "\n".join(lines)
        
        conn.commit()
        affected = cur.rowcount
        conn.close()
        return f" OK. Изменено строк: {affected}"
    except Exception as e:
        return f" Ошибка SQL: {e}"


# State
class State(BaseModel):
    messages: Annotated[list, add_messages]
    llm_calls: int = 0


# System prompt
SYSTEM_PROMPT = """Ты SQL-агент. Отвечай на русском языке.

Схема базы данных:
- employees (id, name, department_id, salary, hire_date, position)
- departments (id, name, budget)
- sales (id, employee_id, amount, product, sale_date)

ВАЖНО: Ты не можешь выполнять SQL напрямую. Вместо этого используй следующий формат:

Для получения схемы БД выведи: [GET_SCHEMA]
Для выполнения SQL выведи: [EXECUTE_SQL: твой SQL запрос]

Примеры:
1. Сначала получи схему: [GET_SCHEMA]
2. Затем выполни запрос: [EXECUTE_SQL: SELECT name, salary FROM employees ORDER BY salary DESC LIMIT 1]

После выполнения SQL, объясни результат пользователю.

Вопрос пользователя: {question}"""


def parse_response(text: str):
    """Парсит ответ LLM"""
    if "[GET_SCHEMA]" in text:
        return {"action": "get_schema"}
    
    import re
    match = re.search(r'\[EXECUTE_SQL:\s*(.+?)\]', text, re.IGNORECASE | re.DOTALL)
    if match:
        return {"action": "execute_sql", "query": match.group(1).strip()}
    
    return {"action": "answer", "content": text}


def llm_call(state: State) -> dict:
    """Основная нода LLM"""
    # Берём последний вопрос
    last_message = state.messages[-1] if state.messages else None
    question = last_message.content if last_message else ""
    
    # Формируем промпт с историей
    if len(state.messages) > 1:
        # Есть история (результат выполнения)
        prompt = f"{SYSTEM_PROMPT.format(question='')}\n\nИстория:\n"
        for msg in state.messages[:-1]:
            role = "👤 Пользователь" if isinstance(msg, HumanMessage) else "🤖 Ассистент"
            prompt += f"{role}: {msg.content}\n"
        prompt += f"\nВопрос пользователя: {question}\n\nТвой ответ:"
    else:
        # Первый запрос
        prompt = SYSTEM_PROMPT.format(question=question)
    
    response = llm.invoke(prompt)
    parsed = parse_response(response.content)
    
    if parsed["action"] == "get_schema":
        schema = get_schema()
        return {
            "messages": [
                AIMessage(content=f"📚 [Схема БД]\n{schema}"),
                HumanMessage(content=f"Теперь у меня есть схема. Какой SQL запрос мне выполнить? Вопрос: {question}"),
            ],
            "llm_calls": state.llm_calls + 1
        }
    
    elif parsed["action"] == "execute_sql":
        query = parsed["query"]
        print(f"🔍 Выполняется SQL: {query[:100]}...")
        result = execute_sql(query)
        return {
            "messages": [
                AIMessage(content=f"⚡ [Выполнен SQL: {query[:150]}]"),
                HumanMessage(content=f"📊 Результат:\n{result}\n\nОбъясни этот результат пользователю на русском языке в 1-2 предложениях."),
            ],
            "llm_calls": state.llm_calls + 1
        }
    
    else:
        # Финальный ответ
        return {
            "messages": [AIMessage(content=parsed["content"])],
            "llm_calls": state.llm_calls + 1
        }


def should_continue(state: State) -> str:
    """Определяем, нужно ли продолжать"""
    last_message = state.messages[-1]
    content = last_message.content.lower()
    
    if "объясни" in content or "результат" in content:
        return "answer"
    return "continue"


# Создаём граф
builder = StateGraph(State)
builder.add_node("llm", llm_call)
builder.add_edge(START, "llm")
builder.add_edge("llm", END)

agent = builder.compile()


def ask(question: str, question_num: int):
    """Задать вопрос агенту"""
    print(f"\n{'='*70}")
    print(f" Вопрос {question_num}: {question}")
    print('='*70)
    
    try:
        start_time = time.time()
        result = agent.invoke({
            "messages": [HumanMessage(content=question)],
            "llm_calls": 0
        })
        elapsed = time.time() - start_time
        
        # Выводим последний ответ
        for msg in reversed(result["messages"]):
            if isinstance(msg, AIMessage) and msg.content and not msg.content.startswith('[') and not msg.content.startswith('📚'):
                print(f"\n ОТВЕТ:\n{msg.content}")
                break
        
        print(f"\n Статистика: {result['llm_calls']} вызовов LLM | ⏱️ {elapsed:.1f} сек")
        
    except Exception as e:
        print(f" Ошибка: {e}")


def test_direct_sql():
    """Прямое тестирование SQL (без LLM)"""
    print("\n" + "="*70)
    print(" ПРЯМОЕ ТЕСТИРОВАНИЕ SQL (без LLM)")
    print("="*70)
    
    queries = [
        ("1. Самая высокая зарплата", 
         "SELECT name, salary FROM employees ORDER BY salary DESC LIMIT 1"),
        
        ("2. Продажи по сотрудникам (сортировка по сумме)", 
         """SELECT e.name, COALESCE(SUM(s.amount), 0) as total_sales 
         FROM employees e 
         LEFT JOIN sales s ON e.id = s.employee_id 
         GROUP BY e.id 
         ORDER BY total_sales DESC"""),
        
        ("3. Отдел с максимальным бюджетом на зарплаты",
         """SELECT d.name, SUM(e.salary) as total_salary 
         FROM departments d 
         JOIN employees e ON e.department_id = d.id 
         GROUP BY d.id 
         ORDER BY total_salary DESC LIMIT 1"""),
        
        ("4. Сотрудники с продажами выше среднего",
         """SELECT e.name, SUM(s.amount) as total_sales
         FROM employees e
         JOIN sales s ON e.id = s.employee_id
         GROUP BY e.id
         HAVING SUM(s.amount) > (SELECT AVG(amount) FROM sales)
         ORDER BY total_sales DESC"""),
        
        ("5. Месяц с наибольшими продажами",
         """SELECT strftime('%Y-%m', sale_date) as month, SUM(amount) as total
         FROM sales
         GROUP BY month
         ORDER BY total DESC LIMIT 1""")
    ]
    
    for title, query in queries:
        print(f"\n{title}")
        print("-" * 40)
        result = execute_sql(query)
        print(result)


if __name__ == "__main__":
    print("="*70)
    print(" SQL АГЕНТ НА OLLAMA")
    print("="*70)
    
    # Проверяем БД
    from database import create_database, verify_database
    create_database()
    verify_database()
    
    # Проверяем Ollama
    try:
        test_response = llm.invoke("Test")
        print(" Ollama работает!")
    except Exception as e:
        print(f" Ollama не запущен: {e}")
        print("   Пожалуйста, запустите Ollama:")
        print("   1. Откройте командную строку")
        print("   2. Выполните: ollama serve")
        print("   3. В другом окне: ollama pull llama3.2:3b")
        exit(1)
    
    # Тест 1: Прямое выполнение SQL
    test_direct_sql()
    
    # Тест 2: 5 вопросов для LLM агента
    print("\n" + "="*70)
    print(" ТЕСТИРОВАНИЕ LLM АГЕНТА (5 вопросов)")
    print("="*70)
    
    test_questions = [
        "Кто получает самую высокую зарплату? Напиши имя и сумму.",
        
        "Покажи всех сотрудников с их общей суммой продаж, отсортированных от большего к меньшему.",
        
        "Какой отдел тратит больше всего на зарплаты сотрудников?",
        
        "Найди сотрудников, у которых сумма продаж выше средней по всем продажам.",
        
        "В каком месяце 2024 года были самые большие продажи? Покажи месяц и сумму."
    ]
    
    for i, question in enumerate(test_questions, 1):
        ask(question, i)
        time.sleep(2)  # Пауза между вопросами
    
    print("\n" + "="*70)
    print(" ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
    print("="*70)
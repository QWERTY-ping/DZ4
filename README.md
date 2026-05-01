# Домашнее задание 2. SQL-агент на LangGraph

## Описание

Вы строите агента который принимает вопрос на естественном языке,
генерирует SQL-запрос, выполняет его на SQLite базе данных и возвращает
структурированный ответ.

Задание состоит из двух частей:
1. Реализация SQL-агента на LangGraph
2. HTTP API поверх агента на FastAPI

## Стек

- LangGraph — граф агента
- LangChain + langchain-openai — LLM и tools
- SQLite — база данных
- FastAPI + Uvicorn — HTTP API
- OpenRouter — бесплатный доступ к LLM

## Установка

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Запуск агента

```bash
export OPENROUTER_API_KEY="sk-or-..."
python agent.py
```

## Запуск HTTP API

```bash
export OPENROUTER_API_KEY="sk-or-..."
export API_KEY="your-api-key"
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

Swagger UI: http://127.0.0.1:8000/docs

## Структура проекта

```
sql_agent/
    database.py       создание и наполнение SQLite базы
    tools.py          инструменты агента
    agent.py          граф LangGraph
    schemas.py        Pydantic-схемы для HTTP API (не изменять)
    app.py            FastAPI HTTP API
    requirements.txt
    README.md
langgraph_homework.ipynb
```

## Задание 1. SQL-агент

Что нужно реализовать:

1. `database.py` — заполнить таблицы данными
2. `tools.py` — реализовать `get_sample_data`
3. `agent.py`:
   - `State` через Pydantic BaseModel
   - системный промпт `SQL_SYSTEM_PROMPT`
   - ноду `llm_call`
   - ноду `evaluator_node` и условное ребро `should_evaluate`
   - граф `sql_agent` с RetryPolicy
   - граф `sql_agent_eval` с evaluator
   - граф `sql_hitl_agent` с HITL
   - `ask_streaming`, `ask_with_approval`
   - `show_history`, `replay_from_checkpoint`
   - `save_user_preference`, `get_user_preference`, `llm_call_with_memory`

## Задание 2. HTTP API

Что нужно реализовать в `app.py`:

1. `check_api_key` — авторизация через `X-API-Key`
2. `POST /query` без HITL — запустить агента, вернуть ответ
3. `POST /query` с HITL — остановиться перед tool, вернуть `waiting_approval`
4. `POST /approve` — продолжить или отклонить

Пример запроса:

```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"question": "Кто получает самую высокую зарплату?"}'
```

## Задание 3. Собственный агент

Постройте агента на любую тему. Требования:

- минимум 3 инструмента
- State через Pydantic BaseModel
- Checkpointer
- HITL хотя бы на одном шаге
- минимум 3 тестовых вопроса

## Правила выполнения

- Вайбкодинг разрешён только в местах где явно указано.
- Если вайбкодинг использован без разрешения — проверяющий снимает баллы.
- Граф обязательно визуализировать через `draw_mermaid_png()`.
- Все ячейки ноутбука должны быть выполнены, вывод виден.

## Что сдать

1. Заполненные `.py` файлы проекта
2. Ноутбук с выполненными ячейками
3. Визуализация графов через `draw_mermaid_png()`
4. Демо HITL и HTTP API
5. Ответы на аналитические вопросы в ноутбуке

Дедлайн: 25.04 · 23:59

Документация:
- https://docs.langchain.com/oss/python/langgraph/quickstart
- https://docs.langchain.com/oss/python/langgraph/interrupts
- https://docs.langchain.com/oss/python/langgraph/use-time-travel
- https://docs.langchain.com/oss/python/langgraph/add-memory

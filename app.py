"""
app.py — HTTP API поверх SQL-агента.

Запуск:
    export OPENROUTER_API_KEY="sk-or-..."
    export API_KEY="your-api-key"
    uvicorn app:app --host 0.0.0.0 --port 8000 --reload

Swagger UI: http://127.0.0.1:8000/docs
"""

import os
import uuid
from typing import Optional

from fastapi import FastAPI, Header, HTTPException
from langchain_core.messages import HumanMessage

from agent import sql_agent, sql_hitl_agent
from schemas import (
    ApprovalRequest,
    ApprovalResponse,
    PendingToolCall,
    QueryRequest,
    QueryResponse,
)

app = FastAPI(title="SQL Agent API", version="1.0.0")


def check_api_key(x_api_key: Optional[str]) -> None:
    """Проверяет API-ключ из заголовка X-API-Key.

    Ожидаемый ключ читается из переменной окружения API_KEY.
    При неверном или отсутствующем ключе выбрасывает HTTPException 401.
    """
    expected = os.getenv("API_KEY", "change-me")
    
    if x_api_key is None:
        raise HTTPException(status_code=401, detail="API key missing")
    
    if x_api_key != expected:
        raise HTTPException(status_code=401, detail="Invalid API key")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse)
def query(
    request: QueryRequest,
    x_api_key: Optional[str] = Header(default=None),
) -> QueryResponse:
    """Задать вопрос SQL-агенту.

    Если require_approval=False (по умолчанию) — агент отвечает немедленно.
    Если require_approval=True — граф останавливается перед tool_node
    и возвращает status="waiting_approval". Продолжение через POST /approve.
    """
    check_api_key(x_api_key)

    thread_id = request.thread_id or f"thread-{uuid.uuid4().hex[:8]}"
    config = {"configurable": {"thread_id": thread_id}}
    state_input = {
        "messages": [HumanMessage(request.question)],
        "llm_calls": 0,
    }

    if not request.require_approval:
        # Ветка без HITL
        result = sql_agent.invoke(state_input)
        return QueryResponse(
            thread_id=thread_id,
            question=request.question,
            answer=result["messages"][-1].content,
            llm_calls=result["llm_calls"],
            status="done"
        )

    # Ветка с HITL
    sql_hitl_agent.invoke(state_input, config)
    current_state = sql_hitl_agent.get_state(config)
    
    if not current_state.next:
        # Агент ответил сразу (не потребовал tool вызовов)
        return QueryResponse(
            thread_id=thread_id,
            question=request.question,
            answer=current_state.values["messages"][-1].content,
            llm_calls=current_state.values["llm_calls"],
            status="done"
        )
    
    # Ожидаем подтверждения
    return QueryResponse(
        thread_id=thread_id,
        question=request.question,
        answer="Waiting for tool approval...",
        llm_calls=current_state.values["llm_calls"],
        status="waiting_approval"
    )


@app.post("/approve", response_model=ApprovalResponse)
def approve(
    request: ApprovalRequest,
    x_api_key: Optional[str] = Header(default=None),
) -> ApprovalResponse:
    """Одобрить или отклонить tool-вызов агента.

    Вызывается после /query с require_approval=True
    когда вернулся status="waiting_approval".
    """
    check_api_key(x_api_key)

    config = {"configurable": {"thread_id": request.thread_id}}
    
    # Получаем текущее состояние чтобы узнать какой tool ожидает
    current_state = sql_hitl_agent.get_state(config)
    
    if not request.approved:
        # Отклоняем вызов
        return ApprovalResponse(
            thread_id=request.thread_id,
            answer="Tool call rejected by user.",
            status="rejected",
            pending_tool=None
        )
    
    # Одобряем — продолжаем выполнение
    sql_hitl_agent.invoke(None, config)
    new_state = sql_hitl_agent.get_state(config)
    
    if not new_state.next:
        # Агент завершил работу
        return ApprovalResponse(
            thread_id=request.thread_id,
            answer=new_state.values["messages"][-1].content,
            status="done",
            pending_tool=None
        )
    
    # Всё ещё ожидаем следующий tool
    last_msg = new_state.values["messages"][-1]
    pending_tool = None
    if hasattr(last_msg, 'tool_calls') and last_msg.tool_calls:
        tool = last_msg.tool_calls[0]
        pending_tool = PendingToolCall(
            tool_name=tool["name"],
            tool_args=tool["args"]
        )
    
    return ApprovalResponse(
        thread_id=request.thread_id,
        answer=None,
        status="waiting_approval",
        pending_tool=pending_tool
    )
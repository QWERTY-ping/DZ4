"""
schemas.py — Pydantic схемы для HTTP API агента.

Готово. Менять не нужно.
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(
        description="Вопрос на естественном языке",
        min_length=3,
        examples=["Кто из сотрудников получает самую высокую зарплату?"],
    )
    thread_id: Optional[str] = Field(
        default=None,
        description="ID сессии для сохранения контекста между вопросами. "
                    "Если не передан — генерируется автоматически.",
    )
    require_approval: bool = Field(
        default=False,
        description="Если True — агент останавливается перед tool-вызовом "
                    "и ждёт подтверждения через /approve.",
    )


class QueryResponse(BaseModel):
    thread_id: str
    question: str
    answer: str
    llm_calls: int
    status: Literal["done", "waiting_approval"]


class PendingToolCall(BaseModel):
    tool_name: str
    tool_args: dict


class ApprovalRequest(BaseModel):
    thread_id: str = Field(description="ID сессии из QueryResponse")
    approved: bool = Field(description="True — продолжить, False — отклонить")


class ApprovalResponse(BaseModel):
    thread_id: str
    answer: Optional[str] = None
    status: Literal["done", "rejected", "waiting_approval"]
    pending_tool: Optional[PendingToolCall] = None

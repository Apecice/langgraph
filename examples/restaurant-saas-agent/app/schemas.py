"""领域模型与 API 契约 (Pydantic)。

这些模型同时充当：
1. 智能体工具的输入/输出结构；
2. FastAPI 对外暴露的请求/响应契约 (供畅拓 Java/Go 后端调用)。
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


# --------------------------------------------------------------------------- #
# 领域实体
# --------------------------------------------------------------------------- #
class MenuItem(BaseModel):
    """菜单项。"""

    id: str
    name: str
    price: float
    category: str
    tags: list[str] = Field(default_factory=list)
    popularity: int = 0
    spicy: bool = False
    available: bool = True


class OrderLine(BaseModel):
    """订单明细行。"""

    item_id: str
    quantity: int = Field(ge=1, default=1)


class Order(BaseModel):
    """订单。"""

    id: str
    table: str
    lines: list[OrderLine]
    total: float
    status: Literal["created", "preparing", "served", "paid"] = "created"


class Reservation(BaseModel):
    """订座记录。"""

    id: str
    name: str
    time: str
    party_size: int = Field(ge=1)
    table: str
    status: Literal["confirmed", "waitlist"] = "confirmed"


# --------------------------------------------------------------------------- #
# 对外 API 契约
# --------------------------------------------------------------------------- #
class ChatRequest(BaseModel):
    """对话请求。

    畅拓后端只需透传终端用户的一句话与会话 ID，
    会话状态由 LangGraph checkpointer 维护。
    """

    message: str
    session_id: str = "default"


class ToolTrace(BaseModel):
    """单次工具调用的可观测记录 (便于排障与审计)。"""

    tool: str
    args: dict
    result: str


class ChatResponse(BaseModel):
    """对话响应。"""

    session_id: str
    reply: str
    tool_calls: list[ToolTrace] = Field(default_factory=list)

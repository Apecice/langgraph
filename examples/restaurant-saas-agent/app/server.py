"""AI 服务层 (FastAPI)。

对外暴露一个稳定的 HTTP 契约，供畅拓的 Java/Go 后端调用 ——
AI 能力作为独立微服务部署，与现有服务端解耦。
"""

from __future__ import annotations

from fastapi import FastAPI

from .agent import build_agent, run_chat
from .config import get_settings
from .schemas import ChatRequest, ChatResponse


def create_app() -> FastAPI:
    app = FastAPI(
        title="畅拓餐饮 AI 助手服务",
        version="0.1.0",
        description="基于 LangGraph 的餐饮智能体，供 SaaS 后端通过 REST 调用。",
    )

    # 进程内复用同一个已编译的智能体 (含会话 checkpointer)。
    agent = build_agent(get_settings())

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/chat", response_model=ChatResponse)
    def chat(req: ChatRequest) -> ChatResponse:
        return run_chat(agent, message=req.message, session_id=req.session_id)

    return app


app = create_app()

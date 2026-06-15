"""LangGraph 餐饮智能体装配。

使用 ``create_react_agent`` 预构件搭建 ReAct 智能体，并挂载内存
checkpointer 以支持多轮会话 (按 ``session_id`` 隔离)。
"""

from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from .config import Settings, get_settings
from .llm import build_model
from .saas_client import build_saas_client
from .schemas import ChatResponse, ToolTrace
from .tools import build_tools

SYSTEM_PROMPT = (
    "你是畅拓餐饮 SaaS 平台的智能运营助手，服务于餐厅前厅与顾客。"
    "你可以查询菜单、按口味推荐菜品、下单、查询订单状态、预订餐桌。"
    "请用简洁的中文回复，必要时调用工具，不要编造菜品或订单信息。"
)


def build_agent(settings: Settings | None = None):
    """构建并编译智能体图。"""
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.prebuilt import create_react_agent

    settings = settings or get_settings()
    client = build_saas_client(settings)
    tools = build_tools(client)
    model = build_model(settings)

    return create_react_agent(
        model=model,
        tools=tools,
        prompt=SYSTEM_PROMPT,
        checkpointer=MemorySaver(),
    )


def _extract_traces(messages: list) -> list[ToolTrace]:
    """从消息流中还原工具调用轨迹 (调用参数 + 结果)，用于可观测与审计。"""
    pending: dict[str, dict] = {}
    traces: list[ToolTrace] = []
    for msg in messages:
        if isinstance(msg, AIMessage):
            for call in msg.tool_calls or []:
                pending[call["id"]] = {"tool": call["name"], "args": call["args"]}
        elif isinstance(msg, ToolMessage):
            meta = pending.pop(msg.tool_call_id, {"tool": msg.name or "", "args": {}})
            traces.append(
                ToolTrace(tool=meta["tool"], args=meta["args"], result=str(msg.content))
            )
    return traces


def run_chat(agent, message: str, session_id: str = "default") -> ChatResponse:
    """运行一轮对话并返回结构化结果。"""
    config = {"configurable": {"thread_id": session_id}}
    result = agent.invoke({"messages": [HumanMessage(content=message)]}, config)
    # checkpointer 会返回整条会话历史，这里仅截取本轮 (最后一条 HumanMessage 起)
    # 以保证返回的工具轨迹只反映当前请求。
    all_messages = result["messages"]
    start = 0
    for idx in range(len(all_messages) - 1, -1, -1):
        if isinstance(all_messages[idx], HumanMessage):
            start = idx
            break
    messages = all_messages[start:]
    reply = ""
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content:
            reply = msg.content if isinstance(msg.content, str) else str(msg.content)
            break
    return ChatResponse(
        session_id=session_id,
        reply=reply,
        tool_calls=_extract_traces(messages),
    )

"""智能体端到端测试 (离线 fake 模型 + 内存后端)。"""

from __future__ import annotations

from app.agent import build_agent, run_chat
from app.config import Settings


def _agent():
    return build_agent(Settings(llm_provider="fake", saas_mode="memory"))


def test_recommendation_intent_invokes_tool():
    resp = run_chat(_agent(), "有什么招牌菜推荐吗？我喜欢吃辣的", session_id="t1")
    assert resp.tool_calls, "应至少触发一次工具调用"
    assert resp.tool_calls[0].tool == "get_recommendations"
    assert "推荐" in resp.reply


def test_order_intent_places_order():
    resp = run_chat(_agent(), "给我来一份 m1，桌号 T3", session_id="t2")
    assert any(t.tool == "place_order" for t in resp.tool_calls)
    assert "下单成功" in resp.reply


def test_reservation_intent():
    resp = run_chat(_agent(), "帮我订个今晚19:00的位子，4个人", session_id="t3")
    assert any(t.tool == "make_reservation" for t in resp.tool_calls)
    assert "预订成功" in resp.reply


def test_session_state_is_isolated():
    agent = _agent()
    run_chat(agent, "来一份 m1，桌号 T1", session_id="s-A")
    # 不同 session 互不影响，可独立开启新会话
    resp = run_chat(agent, "菜单有什么？", session_id="s-B")
    assert resp.session_id == "s-B"

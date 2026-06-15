"""工具层与推荐引擎单测 (纯逻辑，无需 LLM)。"""

from __future__ import annotations

from app import recommender
from app.saas_client import InMemorySaasClient
from app.tools import build_tools


def _tools_by_name():
    client = InMemorySaasClient()
    return {t.name: t for t in build_tools(client)}, client


def test_search_menu_filters_by_keyword():
    tools, _ = _tools_by_name()
    out = tools["search_menu"].invoke({"keyword": "海鲜"})
    assert "清蒸鲈鱼" in out
    assert "宫保鸡丁" not in out


def test_recommendations_prioritise_preferences():
    tools, _ = _tools_by_name()
    out = tools["get_recommendations"].invoke({"preferences": "海鲜,清淡"})
    assert "清蒸鲈鱼" in out


def test_place_order_and_status_roundtrip():
    tools, _ = _tools_by_name()
    placed = tools["place_order"].invoke(
        {"table": "T3", "item_ids": "m1,m2", "quantities": "2,1"}
    )
    assert "下单成功" in placed
    # 38*2 + 28*1 = 104
    assert "104" in placed

    status = tools["get_order_status"].invoke({"order_id": "o1"})
    assert "o1" in status


def test_reservation_creates_table():
    tools, _ = _tools_by_name()
    out = tools["make_reservation"].invoke(
        {"name": "张三", "time": "今晚19:00", "party_size": 4}
    )
    assert "预订成功" in out
    assert "张三" in out


def test_recommender_scoring_is_explainable():
    menu = InMemorySaasClient().list_menu()
    picks = recommender.recommend(menu, ["辣", "下饭"], top_k=2)
    assert len(picks) == 2
    # 命中两个标签的菜应排在最前
    assert picks[0].name in {"宫保鸡丁", "麻婆豆腐"}

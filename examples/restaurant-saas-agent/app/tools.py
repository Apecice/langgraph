"""智能体工具集。

每个工具都是 AI 与畅拓 SaaS 业务能力之间的一个"动作"。工具仅依赖
``SaasClient`` 抽象，因此在内存模式与真实后端之间可无缝切换。
"""

from __future__ import annotations

from langchain_core.tools import StructuredTool

from . import recommender
from .saas_client import SaasClient
from .schemas import OrderLine


def build_tools(client: SaasClient) -> list[StructuredTool]:
    """基于给定后端客户端构造工具列表。"""

    def search_menu(keyword: str = "") -> str:
        """按关键词搜索菜单 (名称/分类/标签命中)。keyword 为空则返回全部。"""
        menu = client.list_menu()
        kw = keyword.strip().lower()
        if kw:
            menu = [
                m for m in menu
                if kw in " ".join([m.name, m.category, *m.tags]).lower()
            ]
        if not menu:
            return f"未找到与“{keyword}”相关的菜品。"
        return "；".join(f"{m.name}(¥{m.price:g}, {m.category})" for m in menu)

    def get_recommendations(preferences: str = "") -> str:
        """根据用户口味偏好推荐菜品。preferences 形如 '下饭,辣,海鲜'。"""
        prefs = [p for p in preferences.replace("，", ",").split(",") if p]
        picks = recommender.recommend(client.list_menu(), prefs, top_k=3)
        if not picks:
            return "暂无可推荐菜品。"
        return "为您推荐：" + "；".join(
            f"{m.name}(¥{m.price:g})" for m in picks
        )

    def place_order(table: str, item_ids: str, quantities: str = "") -> str:
        """为指定餐桌下单。item_ids/quantities 为逗号分隔，如 'm1,m2' 与 '1,2'。"""
        ids = [i.strip() for i in item_ids.replace("，", ",").split(",") if i.strip()]
        qtys_raw = [q.strip() for q in quantities.replace("，", ",").split(",") if q.strip()]
        lines = [
            OrderLine(
                item_id=item_id,
                quantity=int(qtys_raw[idx]) if idx < len(qtys_raw) else 1,
            )
            for idx, item_id in enumerate(ids)
        ]
        if not lines:
            return "下单失败：未指定任何菜品。"
        order = client.create_order(table=table, lines=lines)
        return (
            f"下单成功！订单号 {order.id}，餐桌 {order.table}，"
            f"合计 ¥{order.total:g}，状态：{order.status}。"
        )

    def get_order_status(order_id: str) -> str:
        """查询订单状态。"""
        order = client.get_order(order_id)
        if order is None:
            return f"未找到订单 {order_id}。"
        return f"订单 {order.id} 当前状态：{order.status}，金额 ¥{order.total:g}。"

    def make_reservation(name: str, time: str, party_size: int) -> str:
        """为客人预订餐桌。time 形如 '今晚19:00'，party_size 为人数。"""
        resv = client.create_reservation(
            name=name, time=time, party_size=int(party_size)
        )
        return (
            f"预订成功！{name} 的 {party_size} 人桌已确认，"
            f"时间 {resv.time}，餐桌 {resv.table}，单号 {resv.id}。"
        )

    return [
        StructuredTool.from_function(search_menu),
        StructuredTool.from_function(get_recommendations),
        StructuredTool.from_function(place_order),
        StructuredTool.from_function(get_order_status),
        StructuredTool.from_function(make_reservation),
    ]

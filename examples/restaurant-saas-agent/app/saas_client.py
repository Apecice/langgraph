"""畅拓 SaaS 服务端集成层。

这是 **AI 智能体与畅拓现有服务端基础设施 (Java/Go) 之间的边界**。
智能体的工具只依赖抽象接口 ``SaasClient``，因此：

* MVP / 演示 / 单测使用 ``InMemorySaasClient`` (无外部依赖)；
* 生产环境切换为 ``HttpSaasClient``，通过 REST 调用畅拓真实后端。

只要后端实现约定的 REST 契约，AI 层无需任何改动即可上线。
"""

from __future__ import annotations

import itertools
from typing import Protocol

import httpx

from .schemas import MenuItem, Order, OrderLine, Reservation


class SaasClient(Protocol):
    """畅拓 SaaS 后端的最小能力契约。"""

    def list_menu(self) -> list[MenuItem]: ...

    def create_order(self, table: str, lines: list[OrderLine]) -> Order: ...

    def get_order(self, order_id: str) -> Order | None: ...

    def create_reservation(
        self, name: str, time: str, party_size: int
    ) -> Reservation: ...


# --------------------------------------------------------------------------- #
# 内存实现：用于 MVP 演示与测试
# --------------------------------------------------------------------------- #
_SEED_MENU = [
    MenuItem(id="m1", name="宫保鸡丁", price=38, category="热菜",
             tags=["招牌", "下饭", "鸡肉"], popularity=95, spicy=True),
    MenuItem(id="m2", name="麻婆豆腐", price=28, category="热菜",
             tags=["素", "下饭", "豆腐"], popularity=88, spicy=True),
    MenuItem(id="m3", name="清蒸鲈鱼", price=68, category="热菜",
             tags=["招牌", "清淡", "海鲜"], popularity=80),
    MenuItem(id="m4", name="蒜蓉西兰花", price=22, category="素菜",
             tags=["素", "清淡", "健康"], popularity=70),
    MenuItem(id="m5", name="酸辣汤", price=18, category="汤品",
             tags=["开胃", "汤"], popularity=65, spicy=True),
    MenuItem(id="m6", name="扬州炒饭", price=26, category="主食",
             tags=["主食", "下饭"], popularity=85),
]


class InMemorySaasClient:
    """内存版后端，行为对齐畅拓 REST 契约。"""

    def __init__(self, menu: list[MenuItem] | None = None) -> None:
        self._menu = list(menu if menu is not None else _SEED_MENU)
        self._orders: dict[str, Order] = {}
        self._reservations: dict[str, Reservation] = {}
        self._order_seq = itertools.count(1)
        self._resv_seq = itertools.count(1)
        self._table_seq = itertools.count(1)

    def list_menu(self) -> list[MenuItem]:
        return [m for m in self._menu if m.available]

    def create_order(self, table: str, lines: list[OrderLine]) -> Order:
        by_id = {m.id: m for m in self._menu}
        total = sum(by_id[ln.item_id].price * ln.quantity
                    for ln in lines if ln.item_id in by_id)
        order = Order(
            id=f"o{next(self._order_seq)}",
            table=table,
            lines=lines,
            total=round(total, 2),
        )
        self._orders[order.id] = order
        return order

    def get_order(self, order_id: str) -> Order | None:
        return self._orders.get(order_id)

    def create_reservation(
        self, name: str, time: str, party_size: int
    ) -> Reservation:
        resv = Reservation(
            id=f"r{next(self._resv_seq)}",
            name=name,
            time=time,
            party_size=party_size,
            table=f"T{next(self._table_seq)}",
        )
        self._reservations[resv.id] = resv
        return resv


# --------------------------------------------------------------------------- #
# HTTP 实现：对接畅拓真实后端 (Java/Go)
# --------------------------------------------------------------------------- #
class HttpSaasClient:
    """通过 REST 调用畅拓 SaaS 后端。

    约定后端提供以下端点 (字段与 ``schemas`` 对齐)::

        GET  /menu                 -> [MenuItem]
        POST /orders               -> Order
        GET  /orders/{order_id}    -> Order
        POST /reservations         -> Reservation
    """

    def __init__(self, base_url: str, api_key: str = "", timeout: float = 10) -> None:
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"), headers=headers, timeout=timeout
        )

    def list_menu(self) -> list[MenuItem]:
        resp = self._client.get("/menu")
        resp.raise_for_status()
        return [MenuItem(**row) for row in resp.json()]

    def create_order(self, table: str, lines: list[OrderLine]) -> Order:
        payload = {"table": table, "lines": [ln.model_dump() for ln in lines]}
        resp = self._client.post("/orders", json=payload)
        resp.raise_for_status()
        return Order(**resp.json())

    def get_order(self, order_id: str) -> Order | None:
        resp = self._client.get(f"/orders/{order_id}")
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return Order(**resp.json())

    def create_reservation(
        self, name: str, time: str, party_size: int
    ) -> Reservation:
        payload = {"name": name, "time": time, "party_size": party_size}
        resp = self._client.post("/reservations", json=payload)
        resp.raise_for_status()
        return Reservation(**resp.json())

    def close(self) -> None:
        self._client.close()


def build_saas_client(settings) -> SaasClient:
    """按配置工厂化创建后端客户端。"""

    if settings.saas_mode == "http":
        return HttpSaasClient(
            base_url=settings.saas_base_url,
            api_key=settings.saas_api_key,
            timeout=settings.request_timeout,
        )
    return InMemorySaasClient()

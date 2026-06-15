"""模拟畅拓 SaaS 后端 (Java/Go) 的 REST 服务。

仅用于本地端到端演示：当把 ``SAAS_MODE`` 设为 ``http`` 时，
``HttpSaasClient`` 可指向本服务，从而验证真实跨服务调用链路。
生产环境下，这一层由畅拓自有的 Java/Go 服务承担。
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException

from .saas_client import InMemorySaasClient
from .schemas import MenuItem, Order, OrderLine, Reservation


class _OrderRequest(OrderLine):  # pragma: no cover - 仅占位
    pass


def create_app() -> FastAPI:
    app = FastAPI(title="Mock 畅拓 SaaS 后端", version="0.1.0")
    store = InMemorySaasClient()

    @app.get("/menu", response_model=list[MenuItem])
    def list_menu() -> list[MenuItem]:
        return store.list_menu()

    @app.post("/orders", response_model=Order)
    def create_order(payload: dict) -> Order:
        lines = [OrderLine(**ln) for ln in payload.get("lines", [])]
        return store.create_order(table=payload["table"], lines=lines)

    @app.get("/orders/{order_id}", response_model=Order)
    def get_order(order_id: str) -> Order:
        order = store.get_order(order_id)
        if order is None:
            raise HTTPException(status_code=404, detail="order not found")
        return order

    @app.post("/reservations", response_model=Reservation)
    def create_reservation(payload: dict) -> Reservation:
        return store.create_reservation(
            name=payload["name"],
            time=payload["time"],
            party_size=int(payload["party_size"]),
        )

    return app


app = create_app()

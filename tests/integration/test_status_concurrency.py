from __future__ import annotations

import asyncio
import uuid
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.schemas.order import OrderCreate, OrderStatus
from app.services.order_repository import InvalidStatusTransition, OrderRepository

pytestmark = pytest.mark.asyncio


async def test_concurrent_cancel_and_confirm_only_one_wins(engine):
    factory = async_sessionmaker(engine, expire_on_commit=False)
    body = OrderCreate.model_validate({
        "customer_id": str(uuid.uuid4()),
        "currency": "USD",
        "items": [{"sku": "SKU-1", "name": "Product", "quantity": 1, "unit_price": Decimal("10.00")}],
    })
    async with factory() as s:
        order = await OrderRepository(s).create(body, idempotency_key=None)
        await s.commit()
        order_id = order.id

    first_locked = asyncio.Event()

    async def transition(target: OrderStatus, hold: bool) -> str:
        async with factory() as s:
            repo = OrderRepository(s)
            try:
                await repo.update_status(order_id, target)
                if hold:
                    # keep the row lock while the other request tries to read it
                    first_locked.set()
                    await asyncio.sleep(0.3)
                await s.commit()
                return "ok"
            except InvalidStatusTransition:
                await s.rollback()
                return "rejected"

    async def second() -> str:
        await first_locked.wait()
        return await transition(OrderStatus.CONFIRMED, hold=False)

    results = await asyncio.gather(transition(OrderStatus.CANCELLED, hold=True), second())

    assert sorted(results) == ["ok", "rejected"]
    async with factory() as s:
        final = await OrderRepository(s).get(order_id)
        assert final.status == OrderStatus.CANCELLED.value

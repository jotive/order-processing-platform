from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.schemas.order import OrderStatus
from app.services.order_repository import InvalidStatusTransition, OrderRepository


class FakeSession:
    def __init__(self, status: str) -> None:
        self.order = SimpleNamespace(status=status, updated_at=None)
        self.get_kwargs: dict = {}

    async def get(self, model, ident, **kwargs):
        self.get_kwargs = kwargs
        return self.order

    async def flush(self) -> None:
        pass

    async def refresh(self, obj, attribute_names=None) -> None:
        pass


@pytest.mark.asyncio
async def test_update_status_reads_the_row_with_a_lock():
    session = FakeSession(OrderStatus.PENDING.value)
    await OrderRepository(session).update_status(uuid4(), OrderStatus.CONFIRMED)

    assert session.get_kwargs.get("with_for_update") is True
    assert session.get_kwargs.get("populate_existing") is True
    assert session.order.status == OrderStatus.CONFIRMED.value


@pytest.mark.asyncio
async def test_locked_read_still_rejects_illegal_transition():
    session = FakeSession(OrderStatus.CANCELLED.value)
    with pytest.raises(InvalidStatusTransition):
        await OrderRepository(session).update_status(uuid4(), OrderStatus.CONFIRMED)

import os
import asyncio
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.app.database import SessionLocal
from backend.app.models import Order, OrderEvent
from backend.app.services.orders import ORDER_STATES


async def order_status_simulator():
    interval = max(1, int(os.getenv("ORDER_STATUS_INTERVAL_SECONDS", "30")))
    while True:
        await asyncio.sleep(interval)
        db: Session = SessionLocal()
        try:
            orders = db.query(Order).filter(Order.status.in_(ORDER_STATES[:-1])).all()
            now = datetime.now(timezone.utc)
            for order in orders:
                next_status = ORDER_STATES[ORDER_STATES.index(order.status) + 1]
                order.status = next_status
                db.add(OrderEvent(order_id=order.id, status=next_status, created_at=now))
            db.commit()
        finally:
            db.close()

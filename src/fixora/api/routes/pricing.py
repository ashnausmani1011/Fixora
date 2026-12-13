from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from fixora.auth.dependencies import require_roles
from fixora.database.enums import UserRole
from fixora.database.pricing import Coupon, PriceQuote
from fixora.database.session import get_db
from fixora.database.users import User
from fixora.services.pricing_service import create_price_quote

router = APIRouter(prefix="/pricing", tags=["Pricing"])


class QuoteRequest(BaseModel):
    task_id: UUID
    coupon_code: str | None = None
    is_emergency: bool = False


class QuoteResponse(BaseModel):
    quote_id: UUID
    task_id: UUID
    category_name: str
    base_min: float
    base_max: float
    discount_amount: float
    emergency_surcharge: float
    final_min: float
    final_max: float
    coupon_code: str | None
    is_emergency: bool
    reason: str
    expires_at: datetime


class CouponResponse(BaseModel):
    code: str
    kind: str
    description: str
    min_booking_value: float
    percent_off: float
    flat_off: float
    max_discount_cap: float | None


@router.post("/quote", response_model=QuoteResponse)
def create_quote(
    request: QuoteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
):
    """Lock a price range for a task. Emergency blocks all discounts."""
    try:
        q = create_price_quote(
            db,
            task_id=request.task_id,
            customer_id=current_user.id,
            coupon_code=request.coupon_code,
            is_emergency=request.is_emergency,
        )
    except LookupError as e:
        raise HTTPException(404, str(e)) from e
    except PermissionError as e:
        raise HTTPException(403, str(e)) from e
    except ValueError as e:
        raise HTTPException(400, str(e)) from e

    return QuoteResponse(
        quote_id=q.id, task_id=q.task_id, category_name=q.category_name,
        base_min=q.base_min, base_max=q.base_max,
        discount_amount=q.discount_amount, emergency_surcharge=q.emergency_surcharge,
        final_min=q.final_min, final_max=q.final_max,
        coupon_code=q.coupon_code, is_emergency=q.is_emergency,
        reason=q.reason, expires_at=q.expires_at,
    )


@router.get("/coupons", response_model=list[CouponResponse])
def list_coupons(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
):
    """List active coupons for the UI picker."""
    coupons = db.query(Coupon).filter(Coupon.active.is_(True)).all()
    return [
        CouponResponse(
            code=c.code, kind=c.kind, description=c.description,
            min_booking_value=c.min_booking_value,
            percent_off=c.percent_off, flat_off=c.flat_off,
            max_discount_cap=c.max_discount_cap,
        )
        for c in coupons
    ]
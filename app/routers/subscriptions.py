import os
from fastapi import APIRouter, Depends, HTTPException, Request, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
import stripe

from ..database import get_db
from ..models import Subscriber, Purchase, Post

router = APIRouter(prefix="/api", tags=["payments"])

stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_PRICE_ID = os.getenv("STRIPE_PRICE_ID", "")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:8000")


class SubscribeIn(BaseModel):
    email: EmailStr


class CheckoutIn(BaseModel):
    email: EmailStr
    slug: str


@router.post("/subscriptions")
def subscribe_free(data: SubscribeIn, db: Session = Depends(get_db)):
    if not db.query(Subscriber).filter(Subscriber.email == data.email).first():
        db.add(Subscriber(email=data.email))
        db.commit()
    return {"message": "Suscrito al boletín gratuito"}


@router.post("/checkout")
def create_checkout(data: CheckoutIn, db: Session = Depends(get_db)):
    if not STRIPE_PRICE_ID:
        raise HTTPException(500, "Stripe no configurado (falta STRIPE_PRICE_ID)")

    post = db.query(Post).filter(Post.slug == data.slug).first()
    if not post:
        raise HTTPException(404, "Post no encontrado")

    already = db.query(Purchase).filter(
        Purchase.email == data.email,
        Purchase.post_id == post.id,
    ).first()
    if already:
        return {"already_purchased": True}

    session = stripe.checkout.Session.create(
        mode="payment",
        payment_method_types=["card"],
        line_items=[{"price": STRIPE_PRICE_ID, "quantity": 1}],
        customer_email=data.email,
        success_url=f"{FRONTEND_URL}/posts/{data.slug}?compra=ok",
        cancel_url=f"{FRONTEND_URL}/posts/{data.slug}?compra=cancel",
        metadata={"slug": data.slug, "post_id": post.id, "email": data.email},
    )
    return {"checkout_url": session.url}


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None),
    db: Session = Depends(get_db),
):
    payload = await request.body()
    if not STRIPE_WEBHOOK_SECRET:
        raise HTTPException(500, "Falta STRIPE_WEBHOOK_SECRET")

    try:
        event = stripe.Webhook.construct_event(
            payload, stripe_signature, STRIPE_WEBHOOK_SECRET
        )
    except Exception:
        raise HTTPException(400, "Firma de webhook inválida")

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        meta = session.get("metadata", {}) or {}
        email = session.get("customer_email") or meta.get("email")
        post_id = int(meta.get("post_id", 0) or 0)
        if email and post_id:
            exists = db.query(Purchase).filter(
                Purchase.email == email,
                Purchase.post_id == post_id,
            ).first()
            if not exists:
                db.add(Purchase(
                    email=email,
                    post_id=post_id,
                    stripe_session_id=session.get("id"),
                    amount_cents=session.get("amount_total", 150),
                ))
                db.commit()

    return {"received": True}
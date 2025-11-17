from fastapi import APIRouter, Depends, HTTPException, Request, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime, timedelta
import stripe
from database import get_db
from models import User, SubscriptionTier
from auth import get_current_user
from config import settings

stripe.api_key = settings.STRIPE_SECRET_KEY

router = APIRouter(prefix="/subscription", tags=["Subscription"])


class CreateCheckoutSession(BaseModel):
    plan: str  # "monthly" or "yearly"


@router.post("/create-checkout-session")
async def create_checkout_session(
    data: CreateCheckoutSession,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a Stripe checkout session for subscription."""

    # Determine price ID
    if data.plan == "monthly":
        price_id = settings.STRIPE_MONTHLY_PRICE_ID
    elif data.plan == "yearly":
        price_id = settings.STRIPE_YEARLY_PRICE_ID
    else:
        raise HTTPException(status_code=400, detail="Invalid plan")

    try:
        # Create or get Stripe customer
        if not current_user.stripe_customer_id:
            customer = stripe.Customer.create(
                email=current_user.email,
                metadata={"user_id": current_user.id}
            )
            current_user.stripe_customer_id = customer.id
            db.commit()
        else:
            customer_id = current_user.stripe_customer_id

        # Create checkout session
        checkout_session = stripe.checkout.Session.create(
            customer=current_user.stripe_customer_id,
            payment_method_types=["card"],
            line_items=[{
                "price": price_id,
                "quantity": 1
            }],
            mode="subscription",
            success_url="budgetbuddy://subscription-success?session_id={CHECKOUT_SESSION_ID}",
            cancel_url="budgetbuddy://subscription-cancel",
            metadata={
                "user_id": current_user.id
            }
        )

        return {
            "session_id": checkout_session.id,
            "url": checkout_session.url
        }

    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/cancel")
async def cancel_subscription(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cancel user's subscription."""

    if not current_user.stripe_subscription_id:
        raise HTTPException(status_code=400, detail="No active subscription")

    try:
        # Cancel at period end
        subscription = stripe.Subscription.modify(
            current_user.stripe_subscription_id,
            cancel_at_period_end=True
        )

        return {
            "message": "Subscription will cancel at period end",
            "cancel_at": datetime.fromtimestamp(subscription.cancel_at)
        }

    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/status")
async def get_subscription_status(
    current_user: User = Depends(get_current_user)
):
    """Get current subscription status."""

    is_premium = False
    status = "free"

    # Check if premium
    if current_user.subscription_tier in ["premium_monthly", "premium_yearly"]:
        if current_user.subscription_expires_at and current_user.subscription_expires_at > datetime.utcnow():
            is_premium = True
            status = "premium"

    # Check trial
    if current_user.trial_ends_at and current_user.trial_ends_at > datetime.utcnow():
        is_premium = True
        status = "trial"

    return {
        "status": status,
        "tier": current_user.subscription_tier,
        "is_premium": is_premium,
        "trial_ends_at": current_user.trial_ends_at,
        "subscription_expires_at": current_user.subscription_expires_at
    }


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None),
    db: Session = Depends(get_db)
):
    """Handle Stripe webhook events."""

    payload = await request.body()

    try:
        event = stripe.Webhook.construct_event(
            payload, stripe_signature, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    # Handle different event types
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        user_id = int(session["metadata"]["user_id"])

        user = db.query(User).filter(User.id == user_id).first()
        if user:
            # Get subscription
            subscription = stripe.Subscription.retrieve(session["subscription"])

            # Determine tier
            price_id = subscription["items"]["data"][0]["price"]["id"]
            if price_id == settings.STRIPE_MONTHLY_PRICE_ID:
                tier = SubscriptionTier.PREMIUM_MONTHLY
            else:
                tier = SubscriptionTier.PREMIUM_YEARLY

            # Update user
            user.subscription_tier = tier
            user.stripe_subscription_id = session["subscription"]
            user.subscription_expires_at = datetime.fromtimestamp(subscription["current_period_end"])
            db.commit()

    elif event["type"] == "customer.subscription.deleted":
        subscription = event["data"]["object"]

        user = db.query(User).filter(
            User.stripe_subscription_id == subscription["id"]
        ).first()

        if user:
            user.subscription_tier = SubscriptionTier.FREE
            user.stripe_subscription_id = None
            user.subscription_expires_at = None
            db.commit()

    elif event["type"] == "invoice.payment_succeeded":
        invoice = event["data"]["object"]
        subscription_id = invoice["subscription"]

        user = db.query(User).filter(
            User.stripe_subscription_id == subscription_id
        ).first()

        if user:
            # Renew subscription
            subscription = stripe.Subscription.retrieve(subscription_id)
            user.subscription_expires_at = datetime.fromtimestamp(subscription["current_period_end"])
            db.commit()

    return {"status": "success"}

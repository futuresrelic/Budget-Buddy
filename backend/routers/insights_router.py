from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta
from database import get_db
from models import User, AIInsight, Alert, Transaction, Account
from auth import get_current_user, require_premium
from ai_engine import FinancialAI

router = APIRouter(prefix="/insights", tags=["AI Insights"])


@router.get("/")
async def get_insights(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get personalized AI insights for the user."""

    # Initialize AI engine
    ai_engine = FinancialAI(db)

    # Generate fresh insights
    insights_data = ai_engine.generate_insights(current_user)

    # Save insights to database
    for insight_data in insights_data:
        # Check if similar insight exists recently
        existing = db.query(AIInsight).filter(
            AIInsight.user_id == current_user.id,
            AIInsight.insight_type == insight_data["type"],
            AIInsight.created_at >= datetime.utcnow() - timedelta(days=7)
        ).first()

        if not existing:
            insight = AIInsight(
                user_id=current_user.id,
                title=insight_data["title"],
                message=insight_data["message"],
                insight_type=insight_data["type"],
                category=insight_data.get("category"),
                amount=insight_data.get("amount"),
                percentage=insight_data.get("percentage"),
                priority=insight_data["priority"]
            )
            db.add(insight)

    db.commit()

    # Return all recent insights
    insights = db.query(AIInsight).filter(
        AIInsight.user_id == current_user.id,
        AIInsight.is_dismissed == False
    ).order_by(AIInsight.priority.desc(), AIInsight.created_at.desc()).limit(10).all()

    return [
        {
            "id": i.id,
            "title": i.title,
            "message": i.message,
            "type": i.insight_type,
            "category": i.category,
            "amount": i.amount,
            "percentage": i.percentage,
            "priority": i.priority,
            "is_read": i.is_read,
            "created_at": i.created_at
        }
        for i in insights
    ]


@router.post("/predict", dependencies=[Depends(require_premium)])
async def predict_cash_flow(
    months_ahead: int = 1,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Predict future cash flow (Premium feature)."""

    ai_engine = FinancialAI(db)
    prediction = ai_engine.predict_monthly_balance(current_user.id, months_ahead)

    return prediction


@router.get("/savings-tips", dependencies=[Depends(require_premium)])
async def get_savings_tips(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get personalized savings recommendations (Premium feature)."""

    ai_engine = FinancialAI(db)
    recommendations = ai_engine.generate_savings_recommendations(current_user.id)

    return {
        "recommendations": recommendations
    }


@router.get("/recurring-transactions", dependencies=[Depends(require_premium)])
async def get_recurring_transactions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Detect recurring transactions and subscriptions (Premium feature)."""

    ai_engine = FinancialAI(db)
    recurring = ai_engine.detect_recurring_transactions(current_user.id)

    return {
        "recurring_transactions": recurring,
        "total_monthly": sum(r["amount"] for r in recurring if r["frequency"] == "monthly")
    }


@router.post("/insights/{insight_id}/mark-read")
async def mark_insight_read(
    insight_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark an insight as read."""

    insight = db.query(AIInsight).filter(
        AIInsight.id == insight_id,
        AIInsight.user_id == current_user.id
    ).first()

    if not insight:
        raise HTTPException(status_code=404, detail="Insight not found")

    insight.is_read = True
    db.commit()

    return {"message": "Insight marked as read"}


@router.post("/insights/{insight_id}/dismiss")
async def dismiss_insight(
    insight_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Dismiss an insight."""

    insight = db.query(AIInsight).filter(
        AIInsight.id == insight_id,
        AIInsight.user_id == current_user.id
    ).first()

    if not insight:
        raise HTTPException(status_code=404, detail="Insight not found")

    insight.is_dismissed = True
    db.commit()

    return {"message": "Insight dismissed"}


@router.get("/alerts")
async def get_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get recent alerts for the user."""

    alerts = db.query(Alert).filter(
        Alert.user_id == current_user.id
    ).order_by(Alert.created_at.desc()).limit(20).all()

    return [
        {
            "id": a.id,
            "type": a.alert_type,
            "title": a.title,
            "message": a.message,
            "amount": a.amount,
            "is_read": a.is_read,
            "created_at": a.created_at
        }
        for a in alerts
    ]

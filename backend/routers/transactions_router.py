from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta
from database import get_db
from models import User, Transaction, Account, TransactionCategory
from auth import get_current_user
from collections import defaultdict

router = APIRouter(prefix="/transactions", tags=["Transactions"])


class TransactionUpdate(BaseModel):
    category: Optional[TransactionCategory] = None
    user_note: Optional[str] = None


@router.get("/")
async def get_transactions(
    account_id: Optional[int] = None,
    category: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = Query(default=100, le=500),
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get transactions with optional filters."""

    # Base query
    query = db.query(Transaction).join(Account).filter(Account.user_id == current_user.id)

    # Apply filters
    if account_id:
        query = query.filter(Transaction.account_id == account_id)

    if category:
        query = query.filter(Transaction.category == category)

    if start_date:
        query = query.filter(Transaction.date >= start_date)

    if end_date:
        query = query.filter(Transaction.date <= end_date)

    # Execute query
    total = query.count()
    transactions = query.order_by(Transaction.date.desc()).offset(offset).limit(limit).all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "transactions": [
            {
                "id": t.id,
                "account_id": t.account_id,
                "amount": t.amount,
                "date": t.date,
                "name": t.name,
                "merchant_name": t.merchant_name,
                "category": t.category,
                "pending": t.pending,
                "user_note": t.user_note
            }
            for t in transactions
        ]
    }


@router.get("/summary")
async def get_summary(
    month: Optional[int] = None,
    year: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get spending summary for a month."""

    # Default to current month
    if not month or not year:
        now = datetime.utcnow()
        month = now.month
        year = now.year

    # Get transactions for the month
    start_date = datetime(year, month, 1)
    if month == 12:
        end_date = datetime(year + 1, 1, 1)
    else:
        end_date = datetime(year, month + 1, 1)

    transactions = db.query(Transaction).join(Account).filter(
        Account.user_id == current_user.id,
        Transaction.date >= start_date,
        Transaction.date < end_date
    ).all()

    # Calculate summary
    total_income = 0
    total_expenses = 0
    by_category = defaultdict(float)

    for t in transactions:
        if t.amount > 0:
            total_income += t.amount
        else:
            total_expenses += abs(t.amount)
            by_category[t.category.value] += abs(t.amount)

    # Get previous month for comparison
    if month == 1:
        prev_month = 12
        prev_year = year - 1
    else:
        prev_month = month - 1
        prev_year = year

    prev_start = datetime(prev_year, prev_month, 1)
    prev_end = datetime(year, month, 1)

    prev_transactions = db.query(Transaction).join(Account).filter(
        Account.user_id == current_user.id,
        Transaction.date >= prev_start,
        Transaction.date < prev_end
    ).all()

    prev_expenses = sum(abs(t.amount) for t in prev_transactions if t.amount < 0)

    # Calculate change
    if prev_expenses > 0:
        change_pct = ((total_expenses - prev_expenses) / prev_expenses) * 100
    else:
        change_pct = 0

    return {
        "month": month,
        "year": year,
        "total_income": round(total_income, 2),
        "total_expenses": round(total_expenses, 2),
        "net_cash_flow": round(total_income - total_expenses, 2),
        "by_category": {k: round(v, 2) for k, v in by_category.items()},
        "vs_previous_month_pct": round(change_pct, 2),
        "transaction_count": len(transactions)
    }


@router.get("/{transaction_id}")
async def get_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific transaction."""

    transaction = db.query(Transaction).join(Account).filter(
        Transaction.id == transaction_id,
        Account.user_id == current_user.id
    ).first()

    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")

    return {
        "id": transaction.id,
        "account_id": transaction.account_id,
        "amount": transaction.amount,
        "date": transaction.date,
        "name": transaction.name,
        "merchant_name": transaction.merchant_name,
        "category": transaction.category,
        "pending": transaction.pending,
        "user_note": transaction.user_note,
        "city": transaction.city,
        "region": transaction.region,
        "country": transaction.country
    }


@router.patch("/{transaction_id}")
async def update_transaction(
    transaction_id: int,
    update: TransactionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a transaction (category, notes)."""

    transaction = db.query(Transaction).join(Account).filter(
        Transaction.id == transaction_id,
        Account.user_id == current_user.id
    ).first()

    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if update.category:
        transaction.category = update.category

    if update.user_note is not None:
        transaction.user_note = update.user_note

    db.commit()

    return {"message": "Transaction updated successfully"}

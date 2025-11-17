from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
from database import get_db
from models import User, Account, Transaction
from auth import get_current_user, check_premium_access
from plaid_service import plaid_service
from ai_engine import FinancialAI
from config import settings

router = APIRouter(prefix="/plaid", tags=["Plaid Integration"])


class LinkTokenRequest(BaseModel):
    pass


class ExchangeTokenRequest(BaseModel):
    public_token: str


@router.post("/create-link-token")
async def create_link_token(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a Plaid Link token for bank account connection."""

    # Check free tier limits
    if current_user.subscription_tier == "free":
        account_count = db.query(Account).filter(Account.user_id == current_user.id).count()
        if account_count >= settings.FREE_TIER_MAX_ACCOUNTS:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Free tier limited to {settings.FREE_TIER_MAX_ACCOUNTS} account. Upgrade to Premium for unlimited accounts."
            )

    try:
        result = plaid_service.create_link_token(current_user.id, current_user.email)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/exchange-token")
async def exchange_token(
    request: ExchangeTokenRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Exchange public token for access token and fetch accounts."""

    try:
        # Exchange token
        token_data = plaid_service.exchange_public_token(request.public_token)
        access_token = token_data["access_token"]
        item_id = token_data["item_id"]

        # Get accounts
        plaid_accounts = plaid_service.get_accounts(access_token)

        # Save accounts to database
        saved_accounts = []
        for plaid_account in plaid_accounts:
            account = Account(
                user_id=current_user.id,
                plaid_account_id=plaid_account["account_id"],
                plaid_item_id=item_id,
                plaid_access_token=access_token,  # TODO: Encrypt this
                account_name=plaid_account["name"],
                account_type=plaid_account["type"],
                account_subtype=plaid_account["subtype"],
                mask=plaid_account["mask"],
                current_balance=plaid_account["current_balance"],
                available_balance=plaid_account["available_balance"],
                currency=plaid_account["currency"],
                last_synced=datetime.utcnow()
            )
            db.add(account)
            saved_accounts.append(account)

        db.commit()

        return {
            "message": "Bank account linked successfully",
            "accounts": [
                {
                    "id": acc.id,
                    "name": acc.account_name,
                    "type": acc.account_type,
                    "mask": acc.mask,
                    "balance": acc.current_balance
                }
                for acc in saved_accounts
            ]
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to link account: {str(e)}"
        )


@router.post("/sync-transactions/{account_id}")
async def sync_transactions(
    account_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Sync transactions for a specific account."""

    # Get account
    account = db.query(Account).filter(
        Account.id == account_id,
        Account.user_id == current_user.id
    ).first()

    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )

    try:
        # Sync transactions from Plaid
        plaid_transactions = plaid_service.sync_transactions(
            account.plaid_access_token,
            account.plaid_account_id,
            account.last_synced
        )

        # Initialize AI engine
        ai_engine = FinancialAI(db)

        # Save transactions
        new_count = 0
        for plaid_txn in plaid_transactions:
            # Check if transaction exists
            existing = db.query(Transaction).filter(
                Transaction.plaid_transaction_id == plaid_txn["transaction_id"]
            ).first()

            if existing:
                # Update existing transaction
                existing.amount = plaid_txn["amount"]
                existing.pending = plaid_txn["pending"]
            else:
                # Categorize transaction
                category = ai_engine.categorize_transaction(
                    plaid_txn["name"],
                    plaid_txn.get("merchant_name"),
                    plaid_txn.get("category")
                )

                # Create new transaction
                transaction = Transaction(
                    account_id=account.id,
                    plaid_transaction_id=plaid_txn["transaction_id"],
                    amount=plaid_txn["amount"],
                    date=plaid_txn["date"],
                    authorized_date=plaid_txn.get("authorized_date"),
                    name=plaid_txn["name"],
                    merchant_name=plaid_txn.get("merchant_name"),
                    category=category,
                    plaid_category=str(plaid_txn.get("category", [])),
                    pending=plaid_txn["pending"],
                    city=plaid_txn["location"].get("city"),
                    region=plaid_txn["location"].get("region"),
                    country=plaid_txn["location"].get("country")
                )
                db.add(transaction)
                new_count += 1

        # Update last synced
        account.last_synced = datetime.utcnow()
        db.commit()

        return {
            "message": f"Synced {new_count} new transactions",
            "new_transactions": new_count,
            "total_transactions": len(plaid_transactions)
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to sync transactions: {str(e)}"
        )


@router.get("/accounts")
async def get_accounts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all linked accounts for current user."""

    accounts = db.query(Account).filter(
        Account.user_id == current_user.id,
        Account.is_active == True
    ).all()

    return [
        {
            "id": acc.id,
            "name": acc.account_name,
            "type": acc.account_type,
            "subtype": acc.account_subtype,
            "mask": acc.mask,
            "current_balance": acc.current_balance,
            "available_balance": acc.available_balance,
            "currency": acc.currency,
            "last_synced": acc.last_synced
        }
        for acc in accounts
    ]

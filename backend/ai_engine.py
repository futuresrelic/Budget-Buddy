"""
AI Financial Analysis Engine
Provides transaction categorization, predictions, and personalized insights.
"""

from typing import List, Dict, Any, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import re
import numpy as np
from sklearn.linear_model import LinearRegression
from models import Transaction, TransactionCategory, User, Account
from sqlalchemy.orm import Session


# Merchant categorization keywords
CATEGORY_KEYWORDS = {
    TransactionCategory.FOOD_DINING: [
        "restaurant", "cafe", "coffee", "pizza", "burger", "starbucks", "mcdonald",
        "subway", "chipotle", "domino", "taco", "sushi", "bar", "pub", "dining"
    ],
    TransactionCategory.GROCERIES: [
        "grocery", "market", "whole foods", "trader joe", "safeway", "kroger",
        "walmart", "target", "costco", "sam's club", "aldi", "publix", "supermarket"
    ],
    TransactionCategory.TRANSPORTATION: [
        "uber", "lyft", "taxi", "gas", "fuel", "shell", "chevron", "exxon", "bp",
        "parking", "transit", "metro", "train", "airline", "flight", "car wash"
    ],
    TransactionCategory.ENTERTAINMENT: [
        "netflix", "spotify", "hulu", "disney", "amazon prime", "youtube", "apple music",
        "movie", "theater", "cinema", "concert", "ticket", "game", "playstation", "xbox"
    ],
    TransactionCategory.SHOPPING: [
        "amazon", "ebay", "etsy", "mall", "retail", "store", "shop", "boutique",
        "nike", "adidas", "zara", "h&m", "best buy", "apple store"
    ],
    TransactionCategory.UTILITIES: [
        "electric", "power", "water", "gas utility", "internet", "comcast", "at&t",
        "verizon", "t-mobile", "sprint", "phone bill", "waste management"
    ],
    TransactionCategory.HEALTHCARE: [
        "pharmacy", "cvs", "walgreens", "hospital", "doctor", "medical", "health",
        "dental", "vision", "clinic", "urgent care"
    ],
    TransactionCategory.RENT_MORTGAGE: [
        "rent", "mortgage", "lease", "property management", "apartment"
    ],
    TransactionCategory.INSURANCE: [
        "insurance", "geico", "progressive", "state farm", "allstate", "policy"
    ],
    TransactionCategory.SUBSCRIPTIONS: [
        "subscription", "membership", "recurring", "monthly fee", "annual fee",
        "adobe", "microsoft 365", "icloud", "dropbox"
    ],
}


class FinancialAI:
    """Main AI engine for financial analysis."""

    def __init__(self, db: Session):
        self.db = db

    def categorize_transaction(self, transaction_name: str, merchant_name: str = None,
                               plaid_category: List[str] = None) -> TransactionCategory:
        """
        Categorize a transaction using rule-based system.

        Args:
            transaction_name: Transaction description
            merchant_name: Merchant name if available
            plaid_category: Plaid's categorization

        Returns:
            TransactionCategory enum
        """
        # Combine text for analysis
        text = f"{transaction_name} {merchant_name or ''}".lower()

        # Check keywords
        for category, keywords in CATEGORY_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text:
                    return category

        # Use Plaid category as fallback
        if plaid_category:
            category_map = {
                "Food and Drink": TransactionCategory.FOOD_DINING,
                "Shops": TransactionCategory.SHOPPING,
                "Travel": TransactionCategory.TRANSPORTATION,
                "Recreation": TransactionCategory.ENTERTAINMENT,
                "Healthcare": TransactionCategory.HEALTHCARE,
                "Payment": TransactionCategory.RENT_MORTGAGE,
                "Service": TransactionCategory.UTILITIES,
            }
            for plaid_cat in plaid_category:
                if plaid_cat in category_map:
                    return category_map[plaid_cat]

        return TransactionCategory.OTHER

    def detect_recurring_transactions(self, user_id: int) -> List[Dict[str, Any]]:
        """
        Detect recurring transactions (subscriptions, bills).

        Returns:
            List of recurring transaction patterns
        """
        # Get transactions from last 6 months
        six_months_ago = datetime.utcnow() - timedelta(days=180)
        transactions = self.db.query(Transaction).join(Account).filter(
            Account.user_id == user_id,
            Transaction.date >= six_months_ago
        ).order_by(Transaction.date).all()

        # Group by merchant and amount
        merchant_amounts = defaultdict(list)
        for t in transactions:
            key = (t.merchant_name or t.name, round(t.amount, 2))
            merchant_amounts[key].append(t.date)

        # Detect recurring patterns
        recurring = []
        for (merchant, amount), dates in merchant_amounts.items():
            if len(dates) >= 3:  # At least 3 occurrences
                # Calculate average interval
                intervals = []
                for i in range(1, len(dates)):
                    interval = (dates[i] - dates[i - 1]).days
                    intervals.append(interval)

                avg_interval = np.mean(intervals)
                std_interval = np.std(intervals)

                # If intervals are consistent (low std dev)
                if std_interval < 5 and 25 <= avg_interval <= 35:
                    frequency = "monthly"
                    confidence = 0.9
                elif std_interval < 3 and 6 <= avg_interval <= 8:
                    frequency = "weekly"
                    confidence = 0.85
                elif std_interval < 15 and 360 <= avg_interval <= 370:
                    frequency = "yearly"
                    confidence = 0.8
                else:
                    continue

                # Predict next date
                last_date = max(dates)
                if frequency == "monthly":
                    next_date = last_date + timedelta(days=30)
                elif frequency == "weekly":
                    next_date = last_date + timedelta(days=7)
                else:
                    next_date = last_date + timedelta(days=365)

                recurring.append({
                    "merchant": merchant,
                    "amount": amount,
                    "frequency": frequency,
                    "confidence": confidence,
                    "next_expected_date": next_date,
                    "last_date": last_date,
                    "occurrence_count": len(dates)
                })

        return recurring

    def predict_monthly_balance(self, user_id: int, months_ahead: int = 1) -> Dict[str, Any]:
        """
        Predict future monthly balance using historical trends.

        Args:
            user_id: User ID
            months_ahead: Number of months to predict

        Returns:
            Prediction data including amounts and confidence
        """
        # Get last 6 months of data
        summaries = []
        for i in range(6, 0, -1):
            target_date = datetime.utcnow() - timedelta(days=30 * i)
            month_transactions = self.db.query(Transaction).join(Account).filter(
                Account.user_id == user_id,
                Transaction.date >= target_date,
                Transaction.date < target_date + timedelta(days=30)
            ).all()

            income = sum(t.amount for t in month_transactions if t.amount > 0)
            expenses = sum(abs(t.amount) for t in month_transactions if t.amount < 0)
            net = income - expenses

            summaries.append({
                "month": target_date.month,
                "year": target_date.year,
                "income": income,
                "expenses": expenses,
                "net": net
            })

        if len(summaries) < 3:
            return {"error": "Insufficient data for prediction"}

        # Simple linear regression for expenses
        X = np.array([[i] for i in range(len(summaries))])
        y_expenses = np.array([s["expenses"] for s in summaries])
        y_income = np.array([s["income"] for s in summaries])

        model_expenses = LinearRegression().fit(X, y_expenses)
        model_income = LinearRegression().fit(X, y_income)

        # Predict
        future_x = [[len(summaries) + months_ahead - 1]]
        predicted_expenses = model_expenses.predict(future_x)[0]
        predicted_income = model_income.predict(future_x)[0]
        predicted_net = predicted_income - predicted_expenses

        # Calculate confidence (based on R² score)
        confidence = max(0.5, min(0.95, model_expenses.score(X, y_expenses)))

        return {
            "predicted_income": round(predicted_income, 2),
            "predicted_expenses": round(predicted_expenses, 2),
            "predicted_net": round(predicted_net, 2),
            "confidence": round(confidence, 2),
            "months_ahead": months_ahead
        }

    def generate_insights(self, user: User) -> List[Dict[str, Any]]:
        """
        Generate personalized financial insights.

        Returns:
            List of insight objects
        """
        insights = []

        # Get current month and last month data
        now = datetime.utcnow()
        current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_month_start = (current_month_start - timedelta(days=1)).replace(day=1)

        current_month_txns = self.db.query(Transaction).join(Account).filter(
            Account.user_id == user.id,
            Transaction.date >= current_month_start
        ).all()

        last_month_txns = self.db.query(Transaction).join(Account).filter(
            Account.user_id == user.id,
            Transaction.date >= last_month_start,
            Transaction.date < current_month_start
        ).all()

        # Category spending analysis
        current_by_category = defaultdict(float)
        last_by_category = defaultdict(float)

        for t in current_month_txns:
            if t.amount < 0:
                current_by_category[t.category] += abs(t.amount)

        for t in last_month_txns:
            if t.amount < 0:
                last_by_category[t.category] += abs(t.amount)

        # Overspending insights
        for category, amount in current_by_category.items():
            last_amount = last_by_category.get(category, 0)
            if last_amount > 0:
                pct_change = ((amount - last_amount) / last_amount) * 100
                if pct_change > 20:
                    insights.append({
                        "title": f"Overspending Alert: {category.value.replace('_', ' ').title()}",
                        "message": f"You've spent ${amount:.2f} on {category.value.replace('_', ' ')} "
                                  f"this month, {pct_change:.0f}% more than last month (${last_amount:.2f}).",
                        "type": "overspending",
                        "category": category.value,
                        "amount": amount,
                        "percentage": pct_change,
                        "priority": 4
                    })

        # Savings opportunities
        total_current = sum(current_by_category.values())
        total_last = sum(last_by_category.values())

        if total_current < total_last:
            savings = total_last - total_current
            insights.append({
                "title": "Great Job! You're Saving Money",
                "message": f"You've spent ${savings:.2f} less this month compared to last month. Keep it up!",
                "type": "savings_opportunity",
                "amount": savings,
                "priority": 3
            })

        # Recurring transaction insights
        recurring = self.detect_recurring_transactions(user.id)
        total_subscriptions = sum(r["amount"] for r in recurring if r["frequency"] == "monthly")

        if total_subscriptions > 0:
            insights.append({
                "title": "Subscription Spending",
                "message": f"You're spending approximately ${total_subscriptions:.2f}/month on "
                          f"{len([r for r in recurring if r['frequency'] == 'monthly'])} recurring subscriptions.",
                "type": "subscription_tracking",
                "amount": total_subscriptions,
                "priority": 2
            })

        # Budget comparison
        if user.monthly_budget > 0:
            pct_used = (total_current / user.monthly_budget) * 100
            if pct_used > 80:
                insights.append({
                    "title": "Budget Alert",
                    "message": f"You've used {pct_used:.0f}% of your monthly budget "
                              f"(${total_current:.2f} of ${user.monthly_budget:.2f}).",
                    "type": "budget_warning",
                    "percentage": pct_used,
                    "priority": 5
                })

        return insights

    def generate_savings_recommendations(self, user_id: int) -> List[str]:
        """Generate actionable savings recommendations."""
        recommendations = []

        # Analyze spending patterns
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        transactions = self.db.query(Transaction).join(Account).filter(
            Account.user_id == user_id,
            Transaction.date >= thirty_days_ago,
            Transaction.amount < 0
        ).all()

        by_category = defaultdict(float)
        for t in transactions:
            by_category[t.category] += abs(t.amount)

        # Food & dining recommendations
        if by_category[TransactionCategory.FOOD_DINING] > 400:
            potential_savings = by_category[TransactionCategory.FOOD_DINING] * 0.3
            recommendations.append(
                f"Cut dining out by 30% to save ${potential_savings:.0f}/month. "
                f"Try meal prepping!"
            )

        # Transportation recommendations
        if by_category[TransactionCategory.TRANSPORTATION] > 300:
            recommendations.append(
                "Consider carpooling or public transit to reduce transportation costs."
            )

        # Subscription recommendations
        subscriptions = self.detect_recurring_transactions(user_id)
        if len(subscriptions) > 3:
            recommendations.append(
                f"You have {len(subscriptions)} recurring subscriptions. "
                f"Review and cancel unused ones to save money."
            )

        return recommendations

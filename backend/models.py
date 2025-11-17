from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

Base = declarative_base()


class SubscriptionTier(str, enum.Enum):
    FREE = "free"
    PREMIUM_MONTHLY = "premium_monthly"
    PREMIUM_YEARLY = "premium_yearly"


class TransactionCategory(str, enum.Enum):
    FOOD_DINING = "food_dining"
    GROCERIES = "groceries"
    TRANSPORTATION = "transportation"
    ENTERTAINMENT = "entertainment"
    SHOPPING = "shopping"
    UTILITIES = "utilities"
    HEALTHCARE = "healthcare"
    RENT_MORTGAGE = "rent_mortgage"
    INSURANCE = "insurance"
    SUBSCRIPTIONS = "subscriptions"
    INCOME = "income"
    TRANSFER = "transfer"
    OTHER = "other"


class AlertType(str, enum.Enum):
    LOW_BALANCE = "low_balance"
    OVERSPENDING = "overspending"
    UNUSUAL_EXPENSE = "unusual_expense"
    SUBSCRIPTION_RENEWAL = "subscription_renewal"
    BILL_DUE = "bill_due"
    SAVINGS_OPPORTUNITY = "savings_opportunity"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    phone_number = Column(String(20))

    # Subscription
    subscription_tier = Column(SQLEnum(SubscriptionTier), default=SubscriptionTier.FREE)
    stripe_customer_id = Column(String(255), unique=True)
    stripe_subscription_id = Column(String(255))
    subscription_expires_at = Column(DateTime)
    trial_ends_at = Column(DateTime)

    # Settings
    push_token = Column(String(255))
    notification_enabled = Column(Boolean, default=True)
    monthly_budget = Column(Float, default=0.0)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime)

    # Relationships
    accounts = relationship("Account", back_populates="user", cascade="all, delete-orphan")
    insights = relationship("AIInsight", back_populates="user", cascade="all, delete-orphan")
    savings_goals = relationship("SavingsGoal", back_populates="user", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="user", cascade="all, delete-orphan")


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Plaid Integration
    plaid_account_id = Column(String(255), unique=True, nullable=False)
    plaid_item_id = Column(String(255), nullable=False)
    plaid_access_token = Column(Text, nullable=False)  # Encrypted

    # Account Details
    account_name = Column(String(255))
    account_type = Column(String(50))  # checking, savings, credit, etc.
    account_subtype = Column(String(50))
    mask = Column(String(10))  # Last 4 digits

    # Balance
    current_balance = Column(Float, default=0.0)
    available_balance = Column(Float, default=0.0)
    currency = Column(String(10), default="USD")

    # Status
    is_active = Column(Boolean, default=True)
    last_synced = Column(DateTime)
    sync_error = Column(Text)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="accounts")
    transactions = relationship("Transaction", back_populates="account", cascade="all, delete-orphan")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)

    # Plaid Transaction ID
    plaid_transaction_id = Column(String(255), unique=True, nullable=False)

    # Transaction Details
    amount = Column(Float, nullable=False)
    date = Column(DateTime, nullable=False)
    authorized_date = Column(DateTime)
    merchant_name = Column(String(255))
    name = Column(String(255), nullable=False)

    # Categorization
    category = Column(SQLEnum(TransactionCategory), default=TransactionCategory.OTHER)
    plaid_category = Column(Text)  # JSON array from Plaid
    is_recurring = Column(Boolean, default=False)

    # Location
    city = Column(String(100))
    region = Column(String(100))
    country = Column(String(10))

    # Status
    pending = Column(Boolean, default=False)

    # Notes
    user_note = Column(Text)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    account = relationship("Account", back_populates="transactions")


class MonthlySummary(Base):
    __tablename__ = "monthly_summaries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Period
    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)  # 1-12

    # Summary Stats
    total_income = Column(Float, default=0.0)
    total_expenses = Column(Float, default=0.0)
    net_cash_flow = Column(Float, default=0.0)

    # Category Breakdown (stored as JSON in practice, but simplified here)
    food_dining = Column(Float, default=0.0)
    groceries = Column(Float, default=0.0)
    transportation = Column(Float, default=0.0)
    entertainment = Column(Float, default=0.0)
    shopping = Column(Float, default=0.0)
    utilities = Column(Float, default=0.0)
    healthcare = Column(Float, default=0.0)
    rent_mortgage = Column(Float, default=0.0)
    insurance = Column(Float, default=0.0)
    subscriptions = Column(Float, default=0.0)
    other = Column(Float, default=0.0)

    # Comparison
    vs_previous_month_pct = Column(Float, default=0.0)
    vs_budget_pct = Column(Float, default=0.0)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AIInsight(Base):
    __tablename__ = "ai_insights"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Insight Content
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    insight_type = Column(String(50))  # overspending, savings, prediction, etc.

    # Data
    category = Column(String(50))
    amount = Column(Float)
    percentage = Column(Float)

    # Status
    is_read = Column(Boolean, default=False)
    is_dismissed = Column(Boolean, default=False)
    priority = Column(Integer, default=1)  # 1-5, 5 being highest

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)  # Some insights expire

    # Relationships
    user = relationship("User", back_populates="insights")


class SavingsGoal(Base):
    __tablename__ = "savings_goals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Goal Details
    name = Column(String(255), nullable=False)
    target_amount = Column(Float, nullable=False)
    current_amount = Column(Float, default=0.0)
    deadline = Column(DateTime)

    # Progress
    is_completed = Column(Boolean, default=False)
    completed_at = Column(DateTime)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="savings_goals")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Alert Details
    alert_type = Column(SQLEnum(AlertType), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)

    # Data
    amount = Column(Float)
    threshold = Column(Float)

    # Status
    is_read = Column(Boolean, default=False)
    is_sent = Column(Boolean, default=False)
    sent_at = Column(DateTime)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="alerts")


class RecurringTransaction(Base):
    __tablename__ = "recurring_transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Recurring Details
    merchant_name = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    frequency = Column(String(20))  # weekly, monthly, yearly
    next_expected_date = Column(DateTime)

    # Detection
    confidence_score = Column(Float, default=0.0)  # 0.0 - 1.0
    last_transaction_date = Column(DateTime)
    occurrence_count = Column(Integer, default=0)

    # Status
    is_active = Column(Boolean, default=True)
    is_subscription = Column(Boolean, default=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

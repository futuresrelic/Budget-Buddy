"""
AI Engine Tests
"""

import pytest
from ai_engine import FinancialAI
from models import TransactionCategory


def test_categorize_transaction():
    """Test transaction categorization"""
    ai = FinancialAI(None)

    # Test food categorization
    category = ai.categorize_transaction("Starbucks Coffee", "Starbucks")
    assert category == TransactionCategory.FOOD_DINING

    # Test groceries
    category = ai.categorize_transaction("Whole Foods Market", "Whole Foods")
    assert category == TransactionCategory.GROCERIES

    # Test transportation
    category = ai.categorize_transaction("Uber Trip", "Uber")
    assert category == TransactionCategory.TRANSPORTATION

    # Test subscriptions
    category = ai.categorize_transaction("Netflix Subscription", "Netflix")
    assert category == TransactionCategory.ENTERTAINMENT

    # Test unknown
    category = ai.categorize_transaction("Unknown Merchant")
    assert category == TransactionCategory.OTHER


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

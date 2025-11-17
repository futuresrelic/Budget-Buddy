"""
Plaid Integration Service
Handles bank account linking and transaction syncing.
"""

from typing import List, Dict, Any
from datetime import datetime, timedelta
import plaid
from plaid.api import plaid_api
from plaid.model.products import Products
from plaid.model.country_code import CountryCode
from plaid.model.link_token_create_request import LinkTokenCreateRequest
from plaid.model.link_token_create_request_user import LinkTokenCreateRequestUser
from plaid.model.item_public_token_exchange_request import ItemPublicTokenExchangeRequest
from plaid.model.transactions_get_request import TransactionsGetRequest
from plaid.model.transactions_get_request_options import TransactionsGetRequestOptions
from plaid.model.accounts_get_request import AccountsGetRequest
from config import settings
import logging

logger = logging.getLogger(__name__)


class PlaidService:
    """Service for interacting with Plaid API."""

    def __init__(self):
        # Configure Plaid client
        configuration = plaid.Configuration(
            host=self._get_plaid_host(),
            api_key={
                'clientId': settings.PLAID_CLIENT_ID,
                'secret': settings.PLAID_SECRET,
            }
        )

        api_client = plaid.ApiClient(configuration)
        self.client = plaid_api.PlaidApi(api_client)

    def _get_plaid_host(self) -> str:
        """Get Plaid API host based on environment."""
        env_map = {
            'sandbox': plaid.Environment.Sandbox,
            'development': plaid.Environment.Development,
            'production': plaid.Environment.Production
        }
        return env_map.get(settings.PLAID_ENV, plaid.Environment.Sandbox)

    def create_link_token(self, user_id: int, user_email: str) -> Dict[str, str]:
        """
        Create a Link token for initializing Plaid Link.

        Args:
            user_id: User's ID
            user_email: User's email

        Returns:
            Dict containing link_token and expiration
        """
        try:
            request = LinkTokenCreateRequest(
                user=LinkTokenCreateRequestUser(client_user_id=str(user_id)),
                client_name="Budget Buddy+",
                products=[Products(p) for p in settings.PLAID_PRODUCTS.split(',')],
                country_codes=[CountryCode(c) for c in settings.PLAID_COUNTRY_CODES.split(',')],
                language='en',
                redirect_uri=settings.PLAID_REDIRECT_URI if settings.PLAID_REDIRECT_URI else None
            )

            response = self.client.link_token_create(request)
            return {
                "link_token": response['link_token'],
                "expiration": response['expiration']
            }

        except plaid.ApiException as e:
            logger.error(f"Error creating link token: {e}")
            raise Exception(f"Failed to create link token: {str(e)}")

    def exchange_public_token(self, public_token: str) -> Dict[str, str]:
        """
        Exchange public token for access token.

        Args:
            public_token: Public token from Plaid Link

        Returns:
            Dict containing access_token and item_id
        """
        try:
            request = ItemPublicTokenExchangeRequest(public_token=public_token)
            response = self.client.item_public_token_exchange(request)

            return {
                "access_token": response['access_token'],
                "item_id": response['item_id']
            }

        except plaid.ApiException as e:
            logger.error(f"Error exchanging public token: {e}")
            raise Exception(f"Failed to exchange token: {str(e)}")

    def get_accounts(self, access_token: str) -> List[Dict[str, Any]]:
        """
        Get all accounts for an access token.

        Args:
            access_token: Plaid access token

        Returns:
            List of account objects
        """
        try:
            request = AccountsGetRequest(access_token=access_token)
            response = self.client.accounts_get(request)

            accounts = []
            for account in response['accounts']:
                accounts.append({
                    "account_id": account['account_id'],
                    "name": account['name'],
                    "type": account['type'],
                    "subtype": account['subtype'],
                    "mask": account.get('mask'),
                    "current_balance": account['balances']['current'],
                    "available_balance": account['balances'].get('available'),
                    "currency": account['balances']['iso_currency_code'] or 'USD'
                })

            return accounts

        except plaid.ApiException as e:
            logger.error(f"Error getting accounts: {e}")
            raise Exception(f"Failed to get accounts: {str(e)}")

    def get_transactions(
        self,
        access_token: str,
        start_date: datetime,
        end_date: datetime,
        account_ids: List[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get transactions for an access token.

        Args:
            access_token: Plaid access token
            start_date: Start date for transactions
            end_date: End date for transactions
            account_ids: Optional list of specific account IDs

        Returns:
            List of transaction objects
        """
        try:
            options = TransactionsGetRequestOptions()
            if account_ids:
                options.account_ids = account_ids

            request = TransactionsGetRequest(
                access_token=access_token,
                start_date=start_date.date(),
                end_date=end_date.date(),
                options=options
            )

            response = self.client.transactions_get(request)
            transactions = response['transactions']

            # Handle pagination
            while len(transactions) < response['total_transactions']:
                options.offset = len(transactions)
                request.options = options
                response = self.client.transactions_get(request)
                transactions.extend(response['transactions'])

            # Format transactions
            formatted_transactions = []
            for txn in transactions:
                formatted_transactions.append({
                    "transaction_id": txn['transaction_id'],
                    "account_id": txn['account_id'],
                    "amount": -txn['amount'],  # Plaid uses negative for expenses
                    "date": datetime.strptime(txn['date'], '%Y-%m-%d'),
                    "authorized_date": datetime.strptime(txn['authorized_date'], '%Y-%m-%d') if txn.get('authorized_date') else None,
                    "name": txn['name'],
                    "merchant_name": txn.get('merchant_name'),
                    "category": txn.get('category', []),
                    "pending": txn['pending'],
                    "location": {
                        "city": txn.get('location', {}).get('city'),
                        "region": txn.get('location', {}).get('region'),
                        "country": txn.get('location', {}).get('country')
                    }
                })

            return formatted_transactions

        except plaid.ApiException as e:
            logger.error(f"Error getting transactions: {e}")
            raise Exception(f"Failed to get transactions: {str(e)}")

    def sync_transactions(self, access_token: str, account_id: str, last_sync: datetime = None) -> List[Dict[str, Any]]:
        """
        Sync transactions since last sync.

        Args:
            access_token: Plaid access token
            account_id: Account ID to sync
            last_sync: Last sync datetime, defaults to 30 days ago

        Returns:
            List of new/updated transactions
        """
        if last_sync is None:
            last_sync = datetime.utcnow() - timedelta(days=30)

        end_date = datetime.utcnow()
        return self.get_transactions(access_token, last_sync, end_date, [account_id])


# Singleton instance
plaid_service = PlaidService()

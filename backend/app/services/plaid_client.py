from __future__ import annotations

from datetime import date, timedelta
import json
from typing import Any
from urllib import request

from app.config import Settings
from app.models import Account, Transaction, TransactionDirection


PLAID_BASE_URLS = {
    "sandbox": "https://sandbox.plaid.com",
    "development": "https://development.plaid.com",
    "production": "https://production.plaid.com",
}


class PlaidClient:
    """Minimal Plaid adapter kept behind the backend security boundary."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = PLAID_BASE_URLS.get(settings.plaid_environment, PLAID_BASE_URLS["sandbox"])

    def create_link_token(self, user_id: str) -> str:
        if self.settings.demo_mode or not self._has_credentials():
            return "link-sandbox-demo-token"

        payload = {
            "client_id": self.settings.plaid_client_id,
            "secret": self.settings.plaid_secret,
            "client_name": self.settings.app_name,
            "country_codes": ["US"],
            "language": "en",
            "user": {"client_user_id": user_id},
            "products": ["transactions"],
        }
        response = self._post("/link/token/create", payload)
        return response["link_token"]

    def fetch_accounts_and_transactions(self) -> tuple[list[Account], list[Transaction]]:
        if self.settings.demo_mode or not self._has_credentials() or not self.settings.plaid_access_token:
            return demo_accounts(), demo_transactions()

        payload = {
            "client_id": self.settings.plaid_client_id,
            "secret": self.settings.plaid_secret,
            "access_token": self.settings.plaid_access_token,
            "start_date": (date.today() - timedelta(days=30)).isoformat(),
            "end_date": date.today().isoformat(),
        }
        data = self._post("/transactions/get", payload)
        accounts = [
            Account(
                id=item["account_id"],
                name=item["name"],
                mask=item.get("mask"),
                type=item["type"],
                subtype=item.get("subtype"),
                current_balance=item["balances"].get("current") or 0.0,
            )
            for item in data.get("accounts", [])
        ]
        transactions = [
            Transaction(
                id=item["transaction_id"],
                account_id=item["account_id"],
                date=date.fromisoformat(item["date"]),
                merchant_name=item.get("merchant_name") or item["name"],
                amount=abs(float(item["amount"])),
                direction=(
                    TransactionDirection.outgoing
                    if float(item["amount"]) > 0
                    else TransactionDirection.incoming
                ),
                category=(item.get("personal_finance_category") or {}).get("primary"),
                pending=bool(item.get("pending", False)),
            )
            for item in data.get("transactions", [])
        ]
        return accounts, transactions

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        plaid_request = request.Request(
            f"{self.base_url}{path}",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with request.urlopen(plaid_request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))

    def _has_credentials(self) -> bool:
        return bool(self.settings.plaid_client_id and self.settings.plaid_secret)


def demo_accounts() -> list[Account]:
    return [
        Account(
            id="demo-checking",
            name="Dragon Hoard Checking",
            mask="0000",
            type="depository",
            subtype="checking",
            current_balance=1842.37,
        ),
        Account(
            id="demo-savings",
            name="Treasure Vault Savings",
            mask="1111",
            type="depository",
            subtype="savings",
            current_balance=6200.0,
        ),
    ]


def demo_transactions() -> list[Transaction]:
    today = date.today()
    return [
        Transaction(
            id=f"demo-{today.isoformat()}-coffee",
            account_id="demo-checking",
            date=today,
            merchant_name="Goblin Grounds Coffee",
            amount=6.75,
            direction=TransactionDirection.outgoing,
            category="Dining",
        ),
        Transaction(
            id=f"demo-{(today - timedelta(days=1)).isoformat()}-market",
            account_id="demo-checking",
            date=today - timedelta(days=1),
            merchant_name="Village Market",
            amount=84.19,
            direction=TransactionDirection.outgoing,
            category="Groceries",
        ),
        Transaction(
            id=f"demo-{(today - timedelta(days=2)).isoformat()}-payroll",
            account_id="demo-checking",
            date=today - timedelta(days=2),
            merchant_name="Payroll",
            amount=2400.0,
            direction=TransactionDirection.incoming,
            category="Income",
        ),
        Transaction(
            id=f"demo-{(today - timedelta(days=3)).isoformat()}-savings",
            account_id="demo-savings",
            date=today - timedelta(days=3),
            merchant_name="Automatic Savings Transfer",
            amount=150.0,
            direction=TransactionDirection.incoming,
            category="Savings",
        ),
    ]

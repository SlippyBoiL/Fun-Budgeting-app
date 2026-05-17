from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import settings
from app.database import BudgetRepository, initialize_database
from app.models import (
    BossStatus,
    Budget,
    CategoryUpdate,
    Dashboard,
    PlayerProfile,
    SyncSummary,
    Transaction,
)
from app.services.gamification import boss_status, calculate_streak, xp_for_categorization
from app.services.plaid_client import PlaidClient


router = APIRouter()
repository = BudgetRepository(settings.database_path)
plaid = PlaidClient(settings)


class LinkTokenResponse(BaseModel):
    link_token: str


@router.on_event("startup")
def startup() -> None:
    initialize_database(settings.database_path)


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/plaid/link-token", response_model=LinkTokenResponse)
def create_link_token() -> LinkTokenResponse:
    return LinkTokenResponse(link_token=plaid.create_link_token(user_id="local-user"))


@router.post("/sync", response_model=SyncSummary)
def sync_transactions() -> SyncSummary:
    initialize_database(settings.database_path)
    accounts, transactions = plaid.fetch_accounts_and_transactions()
    repository.upsert_accounts(accounts)
    imported_transactions = repository.upsert_transactions(transactions)

    current_transactions = repository.list_transactions(limit=10_000)
    repository.set_streak(calculate_streak([item.date for item in current_transactions]))

    return SyncSummary(
        imported_transactions=imported_transactions,
        total_transactions=len(current_transactions),
        xp_awarded=0,
    )


@router.get("/dashboard", response_model=Dashboard)
def dashboard() -> Dashboard:
    initialize_database(settings.database_path)
    transactions = repository.list_transactions()
    budgets = repository.list_budgets()
    today = date.today()
    spent = repository.spent_by_category_for_month(today.year, today.month)
    bosses = [
        BossStatus(**boss_status(budget.category, budget.monthly_limit, spent.get(budget.category, 0.0)).__dict__)
        for budget in budgets
    ]
    return Dashboard(
        accounts=repository.list_accounts(),
        transactions=transactions,
        budgets=budgets,
        bosses=bosses,
        player=PlayerProfile(**repository.player_profile()),
    )


@router.get("/transactions", response_model=list[Transaction])
def transactions(limit: int = 50) -> list[Transaction]:
    return repository.list_transactions(limit=limit)


@router.patch("/transactions/{transaction_id}/category", response_model=Transaction)
def categorize_transaction(transaction_id: str, update: CategoryUpdate) -> Transaction:
    try:
        previous_category = repository.transaction_category(transaction_id)
        repository.update_transaction_category(transaction_id, update.category.strip())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="transaction not found") from exc

    xp_event = xp_for_categorization(previous_category, update.category)
    if xp_event:
        repository.award_xp(xp_event.points)

    for transaction in repository.list_transactions(limit=10_000):
        if transaction.id == transaction_id:
            return transaction
    raise HTTPException(status_code=404, detail="transaction not found")


@router.put("/budgets/{category}", response_model=Budget)
def upsert_budget(category: str, budget: Budget) -> Budget:
    if budget.category != category:
        raise HTTPException(status_code=400, detail="path category must match body category")
    repository.upsert_budget(budget)
    return budget

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from math import floor


XP_PER_LEVEL = 500
XP_CATEGORIZED_TRANSACTION = 10
XP_UNDER_BUDGET = 75
XP_SAVINGS_DEPOSIT = 25


@dataclass(frozen=True)
class BudgetProgress:
    category: str
    monthly_limit: float
    spent: float
    health_percent: int
    defeated: bool


@dataclass(frozen=True)
class XpEvent:
    code: str
    points: int
    description: str


def level_for_xp(xp: int) -> int:
    if xp < 0:
        raise ValueError("xp cannot be negative")
    return floor(xp / XP_PER_LEVEL) + 1


def boss_status(category: str, monthly_limit: float, spent: float) -> BudgetProgress:
    if monthly_limit <= 0:
        raise ValueError("monthly_limit must be positive")

    remaining_ratio = max(0.0, (monthly_limit - spent) / monthly_limit)
    health_percent = round(remaining_ratio * 100)
    return BudgetProgress(
        category=category,
        monthly_limit=monthly_limit,
        spent=spent,
        health_percent=health_percent,
        defeated=spent <= monthly_limit,
    )


def calculate_streak(transaction_dates: list[date], today: date | None = None) -> int:
    """Return consecutive days with at least one tracked transaction.

    Categorization streaks are intentionally computed from dates instead of
    login events so the backend can award consistency without phone telemetry.
    """

    if not transaction_dates:
        return 0

    day = today or date.today()
    unique_dates = set(transaction_dates)
    if day not in unique_dates:
        day -= timedelta(days=1)

    streak = 0
    while day in unique_dates:
        streak += 1
        day -= timedelta(days=1)
    return streak


def xp_for_categorization(previous_category: str | None, new_category: str) -> XpEvent | None:
    if previous_category or not new_category.strip():
        return None
    return XpEvent(
        code="categorized_transaction",
        points=XP_CATEGORIZED_TRANSACTION,
        description="Categorized a transaction",
    )


def xp_for_month_end_budget(spent: float, monthly_limit: float) -> XpEvent | None:
    if spent > monthly_limit:
        return None
    return XpEvent(
        code="boss_defeated",
        points=XP_UNDER_BUDGET,
        description="Finished the month under budget",
    )


def xp_for_savings_deposit(amount: float, category: str | None) -> XpEvent | None:
    if amount <= 0 or (category or "").lower() != "savings":
        return None
    return XpEvent(
        code="savings_deposit",
        points=XP_SAVINGS_DEPOSIT,
        description="Moved money into savings",
    )

from datetime import date, datetime
from enum import StrEnum
from pydantic import BaseModel, Field


class TransactionDirection(StrEnum):
    incoming = "incoming"
    outgoing = "outgoing"


class Account(BaseModel):
    id: str
    name: str
    mask: str | None = None
    type: str
    subtype: str | None = None
    current_balance: float


class Transaction(BaseModel):
    id: str
    account_id: str
    date: date
    merchant_name: str
    amount: float
    direction: TransactionDirection
    category: str | None = None
    pending: bool = False


class Budget(BaseModel):
    category: str
    monthly_limit: float = Field(gt=0)


class BossStatus(BaseModel):
    category: str
    monthly_limit: float
    spent: float
    health_percent: int
    defeated: bool


class Achievement(BaseModel):
    code: str
    title: str
    description: str
    unlocked_at: datetime | None = None


class PlayerProfile(BaseModel):
    xp: int
    level: int
    streak_days: int
    unlocked_achievements: list[Achievement]


class Dashboard(BaseModel):
    accounts: list[Account]
    transactions: list[Transaction]
    budgets: list[Budget]
    bosses: list[BossStatus]
    player: PlayerProfile


class CategoryUpdate(BaseModel):
    category: str = Field(min_length=1, max_length=64)


class SyncSummary(BaseModel):
    imported_transactions: int
    total_transactions: int
    xp_awarded: int

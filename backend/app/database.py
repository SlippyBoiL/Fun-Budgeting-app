from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Iterator

from app.models import Account, Achievement, Budget, Transaction, TransactionDirection
from app.services.gamification import level_for_xp


SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    mask TEXT,
    type TEXT NOT NULL,
    subtype TEXT,
    current_balance REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL,
    posted_date TEXT NOT NULL,
    merchant_name TEXT NOT NULL,
    amount REAL NOT NULL,
    direction TEXT NOT NULL,
    category TEXT,
    pending INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY(account_id) REFERENCES accounts(id)
);

CREATE TABLE IF NOT EXISTS budgets (
    category TEXT PRIMARY KEY,
    monthly_limit REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS player_profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    xp INTEGER NOT NULL,
    streak_days INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS achievements (
    code TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    unlocked_at TEXT
);
"""


@contextmanager
def connect(database_path: Path) -> Iterator[sqlite3.Connection]:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def initialize_database(database_path: Path) -> None:
    with connect(database_path) as connection:
        connection.executescript(SCHEMA)
        connection.execute(
            "INSERT OR IGNORE INTO player_profile (id, xp, streak_days) VALUES (1, 0, 0)"
        )
        connection.executemany(
            "INSERT OR IGNORE INTO budgets (category, monthly_limit) VALUES (?, ?)",
            [("Dining", 350.0), ("Groceries", 600.0), ("Entertainment", 150.0)],
        )


class BudgetRepository:
    def __init__(self, database_path: Path):
        self.database_path = database_path

    def upsert_accounts(self, accounts: list[Account]) -> None:
        with connect(self.database_path) as connection:
            connection.executemany(
                """
                INSERT INTO accounts (id, name, mask, type, subtype, current_balance)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    mask = excluded.mask,
                    type = excluded.type,
                    subtype = excluded.subtype,
                    current_balance = excluded.current_balance
                """,
                [
                    (
                        account.id,
                        account.name,
                        account.mask,
                        account.type,
                        account.subtype,
                        account.current_balance,
                    )
                    for account in accounts
                ],
            )

    def upsert_transactions(self, transactions: list[Transaction]) -> int:
        imported = 0
        with connect(self.database_path) as connection:
            for transaction in transactions:
                cursor = connection.execute(
                    """
                    INSERT OR IGNORE INTO transactions
                        (id, account_id, posted_date, merchant_name, amount, direction, category, pending)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        transaction.id,
                        transaction.account_id,
                        transaction.date.isoformat(),
                        transaction.merchant_name,
                        transaction.amount,
                        transaction.direction.value,
                        transaction.category,
                        int(transaction.pending),
                    ),
                )
                imported += cursor.rowcount
        return imported

    def list_accounts(self) -> list[Account]:
        with connect(self.database_path) as connection:
            rows = connection.execute("SELECT * FROM accounts ORDER BY name").fetchall()
        return [
            Account(
                id=row["id"],
                name=row["name"],
                mask=row["mask"],
                type=row["type"],
                subtype=row["subtype"],
                current_balance=row["current_balance"],
            )
            for row in rows
        ]

    def list_transactions(self, limit: int = 50) -> list[Transaction]:
        with connect(self.database_path) as connection:
            rows = connection.execute(
                "SELECT * FROM transactions ORDER BY posted_date DESC, merchant_name ASC LIMIT ?",
                (limit,),
            ).fetchall()
        return [self._transaction_from_row(row) for row in rows]

    def transaction_category(self, transaction_id: str) -> str | None:
        with connect(self.database_path) as connection:
            row = connection.execute(
                "SELECT category FROM transactions WHERE id = ?",
                (transaction_id,),
            ).fetchone()
        if row is None:
            raise KeyError(transaction_id)
        return row["category"]

    def update_transaction_category(self, transaction_id: str, category: str) -> None:
        with connect(self.database_path) as connection:
            cursor = connection.execute(
                "UPDATE transactions SET category = ? WHERE id = ?",
                (category, transaction_id),
            )
            if cursor.rowcount == 0:
                raise KeyError(transaction_id)

    def list_budgets(self) -> list[Budget]:
        with connect(self.database_path) as connection:
            rows = connection.execute("SELECT * FROM budgets ORDER BY category").fetchall()
        return [Budget(category=row["category"], monthly_limit=row["monthly_limit"]) for row in rows]

    def upsert_budget(self, budget: Budget) -> None:
        with connect(self.database_path) as connection:
            connection.execute(
                """
                INSERT INTO budgets (category, monthly_limit) VALUES (?, ?)
                ON CONFLICT(category) DO UPDATE SET monthly_limit = excluded.monthly_limit
                """,
                (budget.category, budget.monthly_limit),
            )

    def spent_by_category_for_month(self, year: int, month: int) -> dict[str, float]:
        month_start = date(year, month, 1).isoformat()
        next_month = date(year + int(month == 12), 1 if month == 12 else month + 1, 1).isoformat()
        with connect(self.database_path) as connection:
            rows = connection.execute(
                """
                SELECT category, SUM(amount) AS spent
                FROM transactions
                WHERE direction = ? AND category IS NOT NULL AND posted_date >= ? AND posted_date < ?
                GROUP BY category
                """,
                (TransactionDirection.outgoing.value, month_start, next_month),
            ).fetchall()
        return {row["category"]: row["spent"] for row in rows}

    def award_xp(self, points: int) -> None:
        if points <= 0:
            return
        with connect(self.database_path) as connection:
            connection.execute(
                "UPDATE player_profile SET xp = xp + ? WHERE id = 1",
                (points,),
            )

    def set_streak(self, streak_days: int) -> None:
        with connect(self.database_path) as connection:
            connection.execute(
                "UPDATE player_profile SET streak_days = ? WHERE id = 1",
                (streak_days,),
            )

    def player_profile(self) -> dict[str, int | list[Achievement]]:
        with connect(self.database_path) as connection:
            profile = connection.execute(
                "SELECT xp, streak_days FROM player_profile WHERE id = 1"
            ).fetchone()
            achievement_rows = connection.execute(
                "SELECT * FROM achievements WHERE unlocked_at IS NOT NULL ORDER BY unlocked_at DESC"
            ).fetchall()
        xp = profile["xp"]
        return {
            "xp": xp,
            "level": level_for_xp(xp),
            "streak_days": profile["streak_days"],
            "unlocked_achievements": [
                Achievement(
                    code=row["code"],
                    title=row["title"],
                    description=row["description"],
                    unlocked_at=datetime.fromisoformat(row["unlocked_at"]),
                )
                for row in achievement_rows
            ],
        }

    @staticmethod
    def _transaction_from_row(row: sqlite3.Row) -> Transaction:
        return Transaction(
            id=row["id"],
            account_id=row["account_id"],
            date=date.fromisoformat(row["posted_date"]),
            merchant_name=row["merchant_name"],
            amount=row["amount"],
            direction=TransactionDirection(row["direction"]),
            category=row["category"],
            pending=bool(row["pending"]),
        )

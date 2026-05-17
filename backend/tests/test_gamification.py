from datetime import date, timedelta
import unittest

from app.services.gamification import (
    boss_status,
    calculate_streak,
    level_for_xp,
    xp_for_categorization,
    xp_for_savings_deposit,
)


class GamificationTests(unittest.TestCase):
    def test_level_for_xp_starts_at_one_and_advances_every_500_xp(self) -> None:
        self.assertEqual(level_for_xp(0), 1)
        self.assertEqual(level_for_xp(499), 1)
        self.assertEqual(level_for_xp(500), 2)

    def test_boss_status_maps_remaining_budget_to_health(self) -> None:
        status = boss_status("Dining", monthly_limit=200, spent=50)

        self.assertEqual(status.health_percent, 75)
        self.assertTrue(status.defeated)

    def test_boss_status_reaches_zero_when_overspent(self) -> None:
        status = boss_status("Dining", monthly_limit=200, spent=250)

        self.assertEqual(status.health_percent, 0)
        self.assertFalse(status.defeated)

    def test_calculate_streak_accepts_yesterday_when_today_has_no_activity(self) -> None:
        today = date(2026, 5, 17)
        self.assertEqual(
            calculate_streak(
                [today - timedelta(days=1), today - timedelta(days=2)],
                today=today,
            ),
            2,
        )

    def test_first_categorization_awards_xp_once(self) -> None:
        event = xp_for_categorization(previous_category=None, new_category="Dining")

        self.assertIsNotNone(event)
        self.assertIsNone(xp_for_categorization(previous_category="Dining", new_category="Groceries"))

    def test_savings_deposit_awards_xp_for_positive_savings_transfer(self) -> None:
        event = xp_for_savings_deposit(amount=50, category="Savings")

        self.assertIsNotNone(event)
        self.assertIsNone(xp_for_savings_deposit(amount=-50, category="Savings"))


if __name__ == "__main__":
    unittest.main()

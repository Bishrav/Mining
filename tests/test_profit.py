from __future__ import annotations

import unittest

from app.strategy.profit import ProfitInput, evaluate_daily_profit


class ProfitTests(unittest.TestCase):
    def test_profit_decision_accounts_for_power_and_pool_fee(self) -> None:
        decision = evaluate_daily_profit(
            ProfitInput(
                coin_symbol="SIM",
                coin_price_usd=10,
                expected_coin_per_day=2,
                power_watts=500,
                electricity_usd_per_kwh=0.1,
                pool_fee_percent=1,
            ),
            minimum_net_usd_per_day=1,
        )

        self.assertTrue(decision.should_mine)
        self.assertAlmostEqual(decision.gross_usd_per_day, 20)
        self.assertAlmostEqual(decision.electricity_usd_per_day, 1.2)
        self.assertAlmostEqual(decision.pool_fee_usd_per_day, 0.2)
        self.assertAlmostEqual(decision.net_usd_per_day, 18.6)


if __name__ == "__main__":
    unittest.main()


from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProfitInput:
    coin_symbol: str
    coin_price_usd: float
    expected_coin_per_day: float
    power_watts: float
    electricity_usd_per_kwh: float
    pool_fee_percent: float


@dataclass(frozen=True)
class ProfitDecision:
    coin_symbol: str
    gross_usd_per_day: float
    electricity_usd_per_day: float
    pool_fee_usd_per_day: float
    net_usd_per_day: float
    should_mine: bool
    reason: str


def evaluate_daily_profit(data: ProfitInput, minimum_net_usd_per_day: float = 0) -> ProfitDecision:
    gross = data.coin_price_usd * data.expected_coin_per_day
    pool_fee = gross * (data.pool_fee_percent / 100)
    electricity = (data.power_watts / 1000) * 24 * data.electricity_usd_per_kwh
    net = gross - pool_fee - electricity
    should_mine = net >= minimum_net_usd_per_day
    reason = "profitable" if should_mine else "below minimum net profit threshold"
    return ProfitDecision(
        coin_symbol=data.coin_symbol,
        gross_usd_per_day=gross,
        electricity_usd_per_day=electricity,
        pool_fee_usd_per_day=pool_fee,
        net_usd_per_day=net,
        should_mine=should_mine,
        reason=reason,
    )


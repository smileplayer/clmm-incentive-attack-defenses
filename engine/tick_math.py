from __future__ import annotations

import math

CO_SO = 1.0001
_LOG_CO_SO = math.log(CO_SO)
MIN_TICK = -887272
MAX_TICK = 887272


def sqrt_price_at_tick(i: int) -> float:
    if not MIN_TICK <= i <= MAX_TICK:
        raise ValueError(f"tick {i} ngoài [{MIN_TICK}, {MAX_TICK}]")
    return CO_SO ** (i / 2)


def tick_at_sqrt_price(z: float) -> int:
    if z <= 0:
        raise ValueError("√P phải dương")
    i = math.floor(2 * math.log(z) / _LOG_CO_SO)
    if i + 1 <= MAX_TICK and sqrt_price_at_tick(i + 1) <= z:
        i += 1
    elif sqrt_price_at_tick(i) > z:
        i -= 1
    return i


def amount0_delta(za: float, zb: float, L: float) -> float:
    za, zb = min(za, zb), max(za, zb)
    return L * (zb - za) / (za * zb)


def amount1_delta(za: float, zb: float, L: float) -> float:
    za, zb = min(za, zb), max(za, zb)
    return L * (zb - za)


def amounts_for_liquidity(z: float, z_lower: float, z_upper: float, L: float) -> tuple[float, float]:
    if z <= z_lower:
        return amount0_delta(z_lower, z_upper, L), 0.0
    if z >= z_upper:
        return 0.0, amount1_delta(z_lower, z_upper, L)
    return amount0_delta(z, z_upper, L), amount1_delta(z_lower, z, L)


def liquidity_for_amounts(z: float, z_lower: float, z_upper: float,
                          amount0: float, amount1: float) -> float:
    if z <= z_lower:
        return amount0 * z_lower * z_upper / (z_upper - z_lower)
    if z >= z_upper:
        return amount1 / (z_upper - z_lower)
    L0 = amount0 * z * z_upper / (z_upper - z)
    L1 = amount1 / (z - z_lower)
    return min(L0, L1)

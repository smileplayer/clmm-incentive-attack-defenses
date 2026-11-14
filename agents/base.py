from __future__ import annotations

from typing import Any, Protocol


class Market(Protocol):
    def external_price(self, t: int) -> float:
        ...


class Agent(Protocol):
    owner: str

    def act(self, t: int, pool: Any, market: Market) -> None:
        ...


class ThiTruongCoDinh:

    def __init__(self, gia: float):
        self.gia = gia

    def external_price(self, t: int) -> float:
        return self.gia


def role(owner: str) -> str:
    return owner.split(":", 1)[0]


def tick_chua_gia(pool: Any) -> int:
    from engine import sqrt_price_at_tick
    if pool.sqrt_price >= sqrt_price_at_tick(pool.tick + 1):
        return pool.tick + 1
    return pool.tick


def khoang_quanh_gia(pool: Any, w: int, vi_tri: str = "tren") -> tuple[int, int]:
    s = getattr(pool, "tick_spacing", 1)
    tl = tick_chua_gia(pool)
    tl -= tl % s
    n = -(-w // s)
    lui = {"tren": 0, "giua": n // 2, "duoi": n - 1}[vi_tri] * s
    return tl - lui, tl - lui + n * s

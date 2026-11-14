from __future__ import annotations

import math
from typing import Any

from agents.base import Market


class Arbitrageur:

    def __init__(self, owner: str = "arb:0", nguong: float = 1e-12, bat: bool = True,
                 von: float | None = None):
        self.owner = owner
        self.nguong = nguong
        self.bat = bat
        self.von = von
        self.da_chi = 0.0

    def act(self, t: int, pool: Any, market: Market) -> None:
        if not self.bat:
            return
        z_e = math.sqrt(market.external_price(t))
        if abs(pool.sqrt_price / z_e - 1) <= self.nguong:
            return
        ban = pool.sqrt_price > z_e
        if self.von is None or ban:
            kq = pool.swap(self.owner, zero_for_one=ban, sqrt_price_limit=z_e)
            if not ban:
                self.da_chi += kq.amount_in
            return
        con = self.von - self.da_chi
        if con <= 0:
            return
        kq = pool.swap(self.owner, zero_for_one=False, amount_in=con, sqrt_price_limit=z_e)
        self.da_chi += kq.amount_in

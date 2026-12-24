from __future__ import annotations

import math
from typing import Any

from agents.base import Market


class Arbitrageur:

    def __init__(self, owner: str = "arb:0", nguong: float = 1e-12, bat: bool = True,
                 von: float | None = None, theo_phi: bool = False):
        """theo_phi: chỉ giao dịch phần có lời sau phí, tức dừng khi giá bể còn lệch giá ngoài đúng một lần phí; mặc định kéo về đúng
        giá ngoài dù phần cuối lỗ phí."""
        self.owner = owner
        self.nguong = nguong
        self.bat = bat
        self.von = von
        self.theo_phi = theo_phi
        self.da_chi = 0.0

    def act(self, t: int, pool: Any, market: Market) -> None:
        if not self.bat:
            return
        z_e = math.sqrt(market.external_price(t))
        if self.theo_phi:
            g = math.sqrt(1 - pool.fee)
            z_e = min(max(pool.sqrt_price, z_e * g), z_e / g)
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

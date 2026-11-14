from __future__ import annotations

import math
from typing import Any


class SanNgoai:

    def __init__(self, do_sau: float, P0: float):
        if do_sau <= 0:
            raise ValueError("do_sau phải > 0")
        self.z = math.sqrt(P0)
        self.L = do_sau / self.z
        self.ban0 = 0.0
        self.arb0 = 0.0

    @property
    def gia(self) -> float:
        return self.z * self.z

    def soc(self, vol: float, eps: float) -> None:
        self.z *= math.exp(0.5 * vol * eps)

    def ban_token0(self, dx: float) -> None:
        if dx > 0:
            self.z = self.L / (self.L / self.z + dx)

    def mua_token0(self, dx: float) -> None:
        if dx > 0:
            x = self.L / self.z - dx
            if x <= 0:
                raise ValueError("mua quá kho token0 của sàn ngoài")
            self.z = self.L / x

    def token0_de_toi(self, z_dich: float) -> float:
        return abs(self.L / self.z - self.L / z_dich)


def can_bang(pool: Any, san: SanNgoai, owner: str = "arb:0", nguong: float = 1e-12, so_vong: int = 60) -> float:
    z_p, z_s = pool.sqrt_price, san.z
    if abs(z_p / z_s - 1.0) <= nguong:
        return 0.0
    ban_vao_be = z_p > z_s

    def lech(z: float) -> float:
        q = pool.quote_swap(ban_vao_be, sqrt_price_limit=z)
        be = q.amount_in if ban_vao_be else q.amount_out
        return be - san.token0_de_toi(z)

    lo, hi = (z_s, z_p) if ban_vao_be else (z_p, z_s)
    for _ in range(so_vong):
        mid = math.sqrt(lo * hi)
        d = lech(mid)
        if (d > 0) == ban_vao_be:
            lo = mid
        else:
            hi = mid
    z_star = math.sqrt(lo * hi)
    r = pool.swap(owner, zero_for_one=ban_vao_be, sqrt_price_limit=z_star)
    if ban_vao_be:
        san.mua_token0(r.amount_in)
        san.arb0 += r.amount_in
        return r.amount_in
    san.ban_token0(r.amount_out)
    san.arb0 -= r.amount_out
    return -r.amount_out

"""PLD: bộ phát hiện theo vị thế (bài TDSC Sec. 4.3, supp S3).

Tại mỗi Mint, cho mỗi tick lệnh mint phủ, tính sau mint:
- r = thanh khoản các lot trẻ hơn H (mọi độ rộng, mọi địa chỉ) / thanh khoản các lot già hơn;
- q = thanh khoản tick / median trên N tick quanh nó của thanh khoản cũ hơn H_D (bể trẻ hơn H_D: thanh khoản mint trong
  24 h đầu của bể);
- ι = token0 của cụm tài trợ / X(d), X(d) theo Lemma 7 (lượng token0 cần để đẩy giá xuống d).
Báo động nếu r ≥ m, hoặc q ≥ D, hoặc (r ≥ 1 và ι ≥ 1); trong 24 h đầu của bể chỉ có nhánh tồn kho.
Engine không có lệnh tăng thanh khoản nên mỗi vị thế là một lot, tuổi tính từ t_mint.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np


class PLD:

    def __init__(self, H: int = 168, m: float = 3.0, D: float = 100.0, H_D: int = 720, N: int = 201,
                 d: float = 0.30, gio_dau: int = 24):
        if N < 1 or N % 2 == 0:
            raise ValueError("N phải lẻ và ≥ 1")
        if not 0.0 < d < 1.0:
            raise ValueError("d phải trong (0, 1)")
        self.H, self.m, self.D, self.H_D, self.N, self.d, self.gio_dau = H, m, D, H_D, N, d, gio_dau

    # --- tiện ích trên các lot đang mở ---

    @staticmethod
    def _lot(pool: Any) -> list:
        return [st for st in pool._positions.values() if st.pos.liquidity > 0]

    @staticmethod
    def tuoi_be(pool: Any) -> int:
        return pool.t - min(st.t_mint for st in pool._positions.values())

    @staticmethod
    def _phu(st, tick: int) -> bool:
        return st.pos.tick_lower <= tick < st.pos.tick_upper

    # --- r ---

    def r(self, pool: Any, tick: int) -> float:
        tre = gia = 0.0
        for st in self._lot(pool):
            if self._phu(st, tick):
                if pool.t - st.t_mint < self.H:
                    tre += st.pos.liquidity
                else:
                    gia += st.pos.liquidity
        if gia > 0:
            return tre / gia
        return math.inf if tre > 0 else 0.0

    # --- q ---

    def _lot_cu(self, pool: Any) -> list:
        lots = self._lot(pool)
        if self.tuoi_be(pool) >= self.H_D:
            return [st for st in lots if pool.t - st.t_mint >= self.H_D]
        t_tao = min(st.t_mint for st in pool._positions.values())
        return [st for st in lots if st.t_mint < t_tao + self.gio_dau]

    def q(self, pool: Any, tick: int) -> float:
        cu = self._lot_cu(pool)
        nua = self.N // 2
        ticks = np.arange(tick - nua, tick + nua + 1)
        sau = np.zeros(len(ticks))
        for st in cu:
            sau += st.pos.liquidity * ((st.pos.tick_lower <= ticks) & (ticks < st.pos.tick_upper))
        trung_vi = float(np.median(sau))
        L = sum(st.pos.liquidity for st in self._lot(pool) if self._phu(st, tick))
        if trung_vi > 0:
            return L / trung_vi
        return math.inf if L > 0 else 0.0

    # --- X(d), ι ---

    def X(self, pool: Any) -> float:
        z_cuoi = pool.sqrt_price * math.sqrt(1.0 - self.d)
        return pool.quote_swap(zero_for_one=True, sqrt_price_limit=z_cuoi).amount_in

    @staticmethod
    def token0_cum(pool: Any, cum: set[str], so_du0: float) -> float:
        return so_du0 + sum(pool.position_amounts(st.pos.id)[0] for st in PLD._lot(pool) if st.pos.owner in cum)

    def iota(self, pool: Any, token0: float) -> float:
        X = self.X(pool)
        return token0 / X if X > 0 else math.inf

    # --- luật ---

    def bao_dong(self, r: float, q: float, iota: float, tuoi_be: int) -> bool:
        ton_kho = r >= 1.0 and iota >= 1.0
        if tuoi_be < self.gio_dau:
            return ton_kho
        return r >= self.m or q >= self.D or ton_kho

    def danh_gia_mint(self, pool: Any, tick_lower: int, tick_upper: int, token0: float) -> list[int]:
        """Gọi ngay sau mint; trả các tick bị gắn cờ trong [tick_lower, tick_upper)."""
        tuoi = self.tuoi_be(pool)
        io = self.iota(pool, token0) if token0 > 0 else 0.0
        return [j for j in range(tick_lower, tick_upper) if self.bao_dong(self.r(pool, j), self.q(pool, j), io, tuoi)]

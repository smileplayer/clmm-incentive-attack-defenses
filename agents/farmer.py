from __future__ import annotations

import math
from typing import Any, Callable

from agents.base import Market

Thuong = Callable[[float], float]


def thuong_tuyen_tinh(sigma: float, Q: float) -> Thuong:
    return lambda v: sigma * min(v, Q)


def thuong_log(sigma: float, Q: float) -> Thuong:
    return lambda v: sigma * Q * math.log2(1 + v / Q)


class Farmer:

    def __init__(self, owner: str, thuong: Thuong, Q: float | None = None, window: int = 24,
                 v_tran: float | None = None, so_vong: int = 100, pwr: Any = None):
        if Q is None and v_tran is None:
            raise ValueError("cần Q hoặc v_tran để chặn miền tìm kiếm")
        self.owner = owner
        self.thuong = thuong
        self.Q = Q
        self.window = window
        self.v_tran = v_tran if v_tran is not None else 10 * Q
        self.so_vong = so_vong
        self.v_cua_so = 0.0
        # pwr (defenses.pwr.PWR): thưởng tính trên khối lượng được ghi e = v − δ·y, trần áp lên e.
        # Farmer biết trước π của swap (nền tảng công bố phần trẻ-hẹp của mỗi tick, Sec. 4.2).
        self.pwr = pwr
        self.e_cua_so = 0.0
        self.lich_su_ghi: list[tuple[int, int, float]] = []
        # thưởng PWR giữ lại (đơn vị khối lượng, nhân σ ra thưởng): tổng và phần do lot của tường khớp
        self.chu_tuong = "attacker:0"
        self.pwr_bong: Any = None  # PWR chỉ để đo (không đổi thưởng) khi lượt không có PWR
        self.giu_lai_tong = self.giu_lai_tuong = 0.0  # (t, seq của dòng swap, e) để phản thực dùng lại
        self._cua_so = None

    @property
    def v_thuong(self) -> float:
        """Khối lượng tính thưởng trong cửa sổ: e khi có PWR, v khi không."""
        return self.v_cua_so if self.pwr is None else self.e_cua_so

    def loi_ich(self, pool: Any, p_e: float, v: float) -> float:
        if v <= 0:
            return 0.0
        r = pool.quote_swap(zero_for_one=False, amount_in=v)
        vao = r.amount_in
        ghi = vao if self.pwr is None else self.pwr.du_dieu_kien(pool, r)
        return (self.thuong(self.v_thuong + ghi) - self.thuong(self.v_thuong)) - (vao - p_e * r.amount_out)

    def dao_ham(self, pool: Any, p_e: float, v: float) -> float:
        r = pool.quote_swap(zero_for_one=False, amount_in=v)
        if r.amount_in < v * (1 - 1e-12):
            return -1.0
        h = 1e-7 * max(v, 1.0)
        if self.pwr is None:
            thuong_bien = (self.thuong(self.v_cua_so + v) - self.thuong(self.v_cua_so + v - h)) / h
        else:
            e = self.e_cua_so + self.pwr.du_dieu_kien(pool, r)
            thuong_bien = (self.thuong(e) - self.thuong(e - h)) / h * self.pwr.ty_le_bien(pool, r)
        return thuong_bien - 1 + p_e * (1 - pool.fee) / r.sqrt_price_after ** 2

    def ke_hoach(self, pool: Any, p_e: float) -> tuple[float, float]:
        # Trần Q áp lên khối lượng tính thưởng; v_tran (khối lượng mỗi bước) vẫn chặn v như cũ.
        hi = self.v_tran if self.Q is None else max(0.0, min(self.v_tran, self.Q - self.v_thuong))
        if hi <= 0:
            return 0.0, 0.0
        a, b = 1e-9 * hi, hi
        if self.dao_ham(pool, p_e, a) <= 0:
            return 0.0, 0.0
        if self.dao_ham(pool, p_e, b) >= 0:
            v = b
        else:
            for _ in range(self.so_vong):
                m = (a + b) / 2
                if self.dao_ham(pool, p_e, m) > 0:
                    a = m
                else:
                    b = m
            v = (a + b) / 2
        u = self.loi_ich(pool, p_e, v)
        return (v, u) if u > 0 else (0.0, 0.0)

    def _ghi_giu_lai(self, pool: Any, r: Any) -> None:
        """Phần khối lượng PWR không ghi (v − e = min(v, δ·y)) và phần do lot của tường khớp."""
        pw = self.pwr if self.pwr is not None else self.pwr_bong
        if pw is None:
            return
        y = pw.y_cua(pool, r)
        if y <= 0:
            return
        giu = min(r.amount_in, pw.delta * y)
        self.giu_lai_tong += giu
        self.giu_lai_tuong += giu * pw.y_cua_chu(pool, r, self.chu_tuong) / y

    def act(self, t: int, pool: Any, market: Market) -> None:
        if t // self.window != self._cua_so:
            self._cua_so, self.v_cua_so, self.e_cua_so = t // self.window, 0.0, 0.0
        v, u = self.ke_hoach(pool, market.external_price(t))
        if v > 1e-9 and u > 0:
            r = pool.swap(self.owner, zero_for_one=False, amount_in=v)
            self.v_cua_so += r.amount_in
            if self.pwr is not None:
                # Swap không đổi sổ lot, nên π tính từ các đoạn của chính swap vừa khớp.
                e = self.pwr.du_dieu_kien(pool, r)
                self.e_cua_so += e
                self.lich_su_ghi.append((t, int(pool.log.rows[-1]["seq"]), e))
            self._ghi_giu_lai(pool, r)

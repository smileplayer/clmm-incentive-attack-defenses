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
                 v_tran: float | None = None, so_vong: int = 100, pwr: Any = None, hai_chieu: bool = False,
                 khu_hoi: bool = False):
        """hai_chieu: tính cả phí của lượt bán lại số token vừa mua trong cùng bể (ví cày thật mua rồi bán); mặc định chỉ tính lượt mua.
        khu_hoi: bán lại ngay trong bể bằng một lệnh thật, nên chỉ tốn hai lần phí: lượt bán lấy lại phần trượt giá của lượt mua và
        farmer không ăn chênh giá ngoài. Tắt (mặc định): số token mua được tính theo giá ngoài.
        Q: trần của chương trình, đếm khối lượng giao dịch trong cửa sổ kể cả phần PWR không ghi."""
        if Q is None and v_tran is None:
            raise ValueError("cần Q hoặc v_tran để chặn miền tìm kiếm")
        self.owner = owner
        self.thuong = thuong
        self.Q = Q
        self.window = window
        self.v_tran = v_tran if v_tran is not None else 10 * Q
        self.so_vong = so_vong
        self.v_cua_so = 0.0
        self.pwr = pwr
        self.hai_chieu = hai_chieu
        self.khu_hoi = khu_hoi
        self.e_cua_so = 0.0
        self.lich_su_ghi: list[tuple[int, int, float]] = []
        self.chu_tuong = "attacker:0"
        self.pwr_bong: Any = None
        self.giu_lai_tong = self.giu_lai_tuong = 0.0
        self.tien_to_theo: str | None = None
        self.giu_lai_theo = 0.0
        self._cua_so = None
        self.gioi_han_gia: float | None = None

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
        ban_lai = p_e * r.amount_out
        if self.hai_chieu:
            ban_lai *= 1 - pool.fee
        if self.khu_hoi:
            ban_lai = vao * (1 - pool.fee) ** 2
        return (self.thuong(self.v_thuong + ghi) - self.thuong(self.v_thuong)) - (vao - ban_lai)

    def dao_ham(self, pool: Any, p_e: float, v: float) -> float:
        hoi = getattr(pool, "hoi_gia_mua", None) if self.pwr is None else None
        if hoi is not None:
            vao, z = hoi(v)
        else:
            r = pool.quote_swap(zero_for_one=False, amount_in=v)
            vao, z = r.amount_in, r.sqrt_price_after
        if vao < v * (1 - 1e-9):
            return -1.0
        h = 1e-7 * max(v, 1.0)
        if self.pwr is None:
            thuong_bien = (self.thuong(self.v_cua_so + v) - self.thuong(self.v_cua_so + v - h)) / h
        else:
            e = self.e_cua_so + self.pwr.du_dieu_kien(pool, r)
            thuong_bien = (self.thuong(e) - self.thuong(e - h)) / h * self.pwr.ty_le_bien(pool, r)
        ban_lai = p_e * (1 - pool.fee) / z ** 2
        if self.hai_chieu:
            ban_lai *= 1 - pool.fee
        if self.khu_hoi:
            ban_lai = (1 - pool.fee) ** 2
        return thuong_bien - 1 + ban_lai

    def ke_hoach(self, pool: Any, p_e: float) -> tuple[float, float]:
        """Chia đôi tối đa so_vong vòng. Khi a và b đã là hai số thực liền nhau thì các vòng sau không đổi gì nên dừng."""
        hi = self.v_tran if self.Q is None else max(0.0, min(self.v_tran, self.Q - self.v_cua_so))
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
                if m == a or m == b:
                    break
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
        if self.tien_to_theo is not None:
            self.giu_lai_theo += giu * pw.y_cua_tien_to(pool, r, self.tien_to_theo) / y

    def ban_lai(self, pool: Any, r: Any) -> None:
        """Lượt bán của farmer khứ hồi: bán hết số token vừa mua, không giới hạn giá. Không khứ hồi thì không làm gì."""
        if self.khu_hoi and r.amount_out > 0:
            pool.swap(self.owner, zero_for_one=True, amount_in=r.amount_out)

    def act(self, t: int, pool: Any, market: Market) -> None:
        if t // self.window != self._cua_so:
            self._cua_so, self.v_cua_so, self.e_cua_so = t // self.window, 0.0, 0.0
        v, u = self.ke_hoach(pool, market.external_price(t))
        if v > 1e-9 and u > 0:
            z_max = None if self.gioi_han_gia is None else math.sqrt(market.external_price(t) * (1 + self.gioi_han_gia))
            if z_max is not None and pool.sqrt_price >= z_max:
                return
            r = pool.swap(self.owner, zero_for_one=False, amount_in=v, sqrt_price_limit=z_max)
            self.v_cua_so += r.amount_in
            if self.pwr is not None:
                e = self.pwr.du_dieu_kien(pool, r)
                self.e_cua_so += e
                self.lich_su_ghi.append((t, int(pool.log.rows[-1]["seq"]), e))
            self._ghi_giu_lai(pool, r)
            self.ban_lai(pool, r)

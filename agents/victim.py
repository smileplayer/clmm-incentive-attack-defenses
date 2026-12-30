from __future__ import annotations

import math
from collections import deque
from typing import Any

from agents.base import Market, khoang_quanh_gia, tick_chua_gia

U_VAO_THAT = (0.0, 0.011, 0.025, 0.072, 0.103, 0.144, 0.238, 0.251, 0.254, 0.306, 0.393, 0.469, 0.527, 0.574, 0.631,
              0.701, 0.729, 0.816, 0.898, 0.94, 1.0)


def mau_u_vao(rng, n: int):
    """Lấy n mẫu u = (giờ vào − t_m)/(t_b − t_m) của nạn nhân thật (U_VAO_THAT: phân vị 0, 5, …, 100%).

    Nguồn: 268 ví nạn nhân hẹp (≤ 10 tick, mint đầu sau t_m, còn ở tường lúc sập) ở 16 vụ BSC có ví, mỗi vụ trọng số như
    nhau (`03_empirical/agent_validation/nan_nhan_that.py`). Lấy mẫu nghịch đảo hàm phân phối, nội suy tuyến tính."""
    import numpy as np
    return np.interp(rng.random(n), np.linspace(0.0, 1.0, len(U_VAO_THAT)), U_VAO_THAT)


def rut_phan_ung(cau_hinh: dict | None, rng, n: int) -> list[tuple[bool, int]] | None:
    """Rút thăm phản ứng của n nạn nhân khi tường bị rút. cau_hinh = {"p": xác suất nhận ra, "d": trễ (bước) cố định
    hoặc danh sách để lấy mẫu đều}. None (mặc định) = không phản ứng, như bản cũ. Trả [(thay, d)] theo thứ tự nạn nhân.
    Thăm rút từ rng riêng (run.py), không chạm dòng ngẫu nhiên nền/giá. Hai khóa bool dong_bang, trong_khoang không
    ảnh hưởng thăm; run.py gắn chúng vào ví."""
    if cau_hinh is None:
        return None
    la = set(cau_hinh) - {"p", "d", "dong_bang", "trong_khoang"}
    if la:
        raise ValueError(f"victim_phan_ung có khóa lạ: {sorted(la)}")
    if "p" not in cau_hinh or "d" not in cau_hinh:
        raise ValueError("victim_phan_ung cần cả p và d")
    p = float(cau_hinh["p"])
    if not 0.0 <= p <= 1.0:
        raise ValueError("victim_phan_ung.p phải trong [0, 1]")
    d = cau_hinh["d"]
    ds = list(d) if isinstance(d, (list, tuple)) else [d]
    if not ds or any(int(x) != x or x < 0 for x in ds):
        raise ValueError("victim_phan_ung.d phải là số nguyên ≥ 0 hoặc danh sách khác rỗng các số đó")
    u = rng.random(n)
    chon = rng.integers(0, len(ds), n)
    return [(bool(u[k] < p), int(ds[int(chon[k])])) for k in range(n)]


def l_v_sao(f: float, V: float, L_A: float, c_V: float) -> float:
    if L_A <= 0:
        return 0.0
    return max(0.0, math.sqrt(f * V * L_A / c_V) - L_A)


def l_cung(f: float, V: float, L_khac: float, c_V: float, eps: float, S0: float, q: float) -> float:
    """Nghiệm L của L = S0·(f·V / ((L_khac + L)·c_V·q))^eps: tổng thanh khoản LP đưa vào khi lợi suất trên mỗi đơn vị L đổi, eps là độ
    co giãn của cung. S0 và c_V·q là mức L và lợi suất lúc hiệu chỉnh; eps rất lớn thì lợi suất bị kéo về đúng c_V·q."""
    if V <= 0:
        return 0.0
    y = f * V / (c_V * q)
    lo, hi = 0.0, max(S0, y)
    while hi - S0 * (y / (L_khac + hi)) ** eps < 0:
        hi *= 2
    for _ in range(200):
        m = (lo + hi) / 2
        if m == lo or m == hi:
            break
        if m == 0 or math.log(m / S0) < eps * math.log(y / (L_khac + m)):
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


class VictimToanTri:
    """Dưới PWR hoặc trả trễ có chiết khấu, V chỉ còn `V_nen` (khối lượng không nhạy thưởng, mặc định 0) khi thưởng biên của farmer
    không lớn hơn phí. farmer_hai_chieu: farmer trả phí cả lượt mua lẫn lượt bán lại, ngưỡng thành 1 − (1 − phí)², xét cả khi không có biện pháp."""

    def __init__(self, owner: str, V: float, c_V: float, w: int = 1, t_vao: int = 0,
                 nguong: float = 0.01, c_von: float | None = None, vi_tri: str = "tren",
                 he_so_phi: float = 1.0, pwr: Any = None, sigma_bien: float | None = None,
                 cong_bo: Any = None, L_tran: float | None = None, chiet_khau_thuong: float = 1.0,
                 V_nen: float = 0.0, farmer_hai_chieu: bool = False):
        self.he_so_phi = he_so_phi
        self.farmer_hai_chieu = farmer_hai_chieu
        self.V_nen = V_nen
        self.L_tran = L_tran
        self.cong_bo = cong_bo
        self.dem: Any = None
        self.pwr, self.sigma_bien = pwr, sigma_bien
        self.chiet_khau_thuong = chiet_khau_thuong
        if (pwr is not None or chiet_khau_thuong < 1.0 or farmer_hai_chieu) and sigma_bien is None:
            raise ValueError("cần sigma_bien khi có pwr, chiết khấu thưởng hoặc farmer_hai_chieu")
        self.owner = owner
        self.V, self.c_V, self.w = V, c_V, w
        self.t_vao, self.nguong = t_vao, nguong
        self.c_von, self.vi_tri = c_von, vi_tri
        self.l_von: float | None = None
        self.tick_lower: int | None = None
        self.tick_upper: int | None = None
        self.vi_the: list[int] = []
        self.t_phan_ung: int | None = None
        self.da_rut_het = False
        self.t_dong_bang: int | None = None
        self.trong_khoang = False
        self.dung_yen = False
        self.chi_nap = False
        self.cung: tuple[float, float, float] | None = None
        self.nhom: list | None = None
        self.ti_trong: float | None = None

    def rut_het(self, pool: Any) -> None:
        for pid in list(self.vi_the):
            L_p = next((p.liquidity for p in pool.positions(self.owner) if p.id == pid), 0.0)
            if L_p > 0:
                pool.burn(pid)
            self.vi_the.remove(pid)
        self.da_rut_het = True

    def L_hien_tai(self, pool: Any) -> float:
        return sum(p.liquidity for p in pool.positions(self.owner) if p.id in self.vi_the)

    def L_phu(self, pool: Any, tick: int) -> float:
        return sum(p.liquidity for p in pool.positions(self.owner)
                   if p.id in self.vi_the and p.tick_lower <= tick < p.tick_upper)

    def phi_farmer(self, pool: Any) -> float:
        return 1 - (1 - pool.fee) ** 2 if self.farmer_hai_chieu else pool.fee

    def uoc_V(self, t: int, pool: Any) -> float | None:
        if self.pwr is None:
            if (self.chiet_khau_thuong < 1.0 or self.farmer_hai_chieu) and self.sigma_bien * self.chiet_khau_thuong <= self.phi_farmer(pool):
                return self.V_nen
            return self.V
        tick = tick_chua_gia(pool)
        L = (pool.liquidity if tick == pool.tick else pool.liquidity_at(tick)) - self.L_hien_tai(pool)
        if L <= 0:
            return self.V
        Y = sum(l for lo, hi, l in self.pwr.lot_tre_hep(pool, bo_owner=self.owner) if lo <= tick < hi)
        pi = min(1.0, Y / L)
        return self.V if self.sigma_bien * (1.0 - self.pwr.delta * pi) > self.phi_farmer(pool) else self.V_nen

    def quan_sat(self, t: int, pool: Any) -> None:
        pass

    def act(self, t: int, pool: Any, market: Market) -> None:
        self.quan_sat(t, pool)
        if self.t_phan_ung is not None and t >= self.t_phan_ung:
            if not (self.da_rut_het or self.dung_yen):
                if self.trong_khoang and self.tick_lower is not None \
                        and not self.tick_lower <= tick_chua_gia(pool) < self.tick_upper:
                    self.dung_yen = True
                else:
                    self.rut_het(pool)
            return
        if self.t_dong_bang is not None and t >= self.t_dong_bang:
            return
        if t < self.t_vao:
            return
        V = self.uoc_V(t, pool)
        if V is None:
            return
        if self.tick_lower is None:
            self.tick_lower, self.tick_upper = khoang_quanh_gia(pool, self.w, self.vi_tri)
            if self.c_von is not None:
                from agents.do_rong import von_tren_L
                self.l_von = 1.0 / von_tren_L(pool.sqrt_price, self.tick_lower, self.tick_upper)
        tick = tick_chua_gia(pool)
        if not self.tick_lower <= tick < self.tick_upper:
            return
        L_minh = self.L_hien_tai(pool)
        he = 1.0 if self.cong_bo is None else self.cong_bo(pool, self.tick_lower, self.tick_upper)
        if self.dem is not None:
            self.dem.ghi(pool, self.tick_lower, self.tick_upper, self.owner, he)
        if self.c_von is None:
            L_tick = pool.liquidity if tick == pool.tick else pool.liquidity_at(tick)
            n = 1
            if self.nhom is None:
                L_khac = L_tick - L_minh
            else:
                L_khac, n = L_tick - sum(v.L_phu(pool, tick) for v in self.nhom), len(self.nhom)
            muc_tieu = self.muc_tieu_L(pool, V, L_khac, he, n)
        else:
            muc_tieu = self.muc_tieu_theo_von(pool, V, tick, he)
        if self.L_tran is not None:
            muc_tieu = min(muc_tieu, self.L_tran)
        if muc_tieu > L_minh * (1 + self.nguong) and muc_tieu - L_minh > 0:
            pid, _, _ = pool.mint(self.owner, self.tick_lower, self.tick_upper, muc_tieu - L_minh)
            self.vi_the.append(pid)
        elif muc_tieu < L_minh * (1 - self.nguong) and not self.chi_nap:
            can_rut = L_minh - muc_tieu
            for pid in reversed(list(self.vi_the)):
                if can_rut <= 0:
                    break
                L_p = next((p.liquidity for p in pool.positions(self.owner) if p.id == pid), None)
                if L_p is None:
                    self.vi_the.remove(pid)
                    continue
                rut = min(L_p, can_rut)
                pool.burn(pid, None if rut >= L_p else rut)
                can_rut -= rut
                if rut >= L_p:
                    self.vi_the.remove(pid)


    def muc_tieu_L(self, pool: Any, V: float, L_khac: float, he: float, n: int) -> float:
        f, c = pool.fee * self.he_so_phi, self.c_V * he
        T = l_v_sao(f, V, L_khac, c) if self.cung is None else l_cung(f, V, L_khac, c, *self.cung)
        return T / n if self.ti_trong is None else self.ti_trong * T

    def muc_tieu_theo_von(self, pool: Any, V: float, tick: int, he: float = 1.0) -> float:
        phi = pool.fee_weight or (lambda w: 1.0)
        W = sum(p.liquidity * phi(p.tick_upper - p.tick_lower) for p in pool.positions()
                if p.tick_lower <= tick < p.tick_upper and p.id not in self.vi_the)
        if W <= 0:
            return 0.0
        ph = phi(self.tick_upper - self.tick_lower)
        g = ph * self.l_von
        return max(0.0, math.sqrt(pool.fee * self.he_so_phi * V * W * g / (self.c_von * he)) - W) / ph


class VictimThichNghi(VictimToanTri):

    def __init__(self, owner: str, c_V: float, window: int = 24, H: int = 24, w: int = 1, t_vao: int = 0,
                 nguong: float = 0.10, c_von: float | None = None, vi_tri: str = "tren",
                 cach_uoc: str = "tat_ca", luat: str = "cua_so24", nua_doi: float = 72.0,
                 he_so_phi: float = 1.0, cong_bo: Any = None, L_tran: float | None = None):
        super().__init__(owner, V=float("nan"), c_V=c_V, w=w, t_vao=t_vao, nguong=nguong, c_von=c_von,
                         vi_tri=vi_tri, he_so_phi=he_so_phi, cong_bo=cong_bo, L_tran=L_tran)
        if luat not in ("cua_so24", "ewma72", "bo_arb"):
            raise ValueError(f"luật ước không hợp lệ: {luat}")
        if luat == "bo_arb":
            cach_uoc = "bo_arb"
        if cach_uoc not in ("tat_ca", "chi_mua", "bo_arb"):
            raise ValueError(f"cach_uoc không hợp lệ: {cach_uoc}")
        self.luat = luat
        self._a_ew = 1.0 - 0.5 ** (1.0 / nua_doi)
        self._ew, self._ew_n, self._ew_t = 0.0, 0, 0
        self._cho: dict[int, float] = {}
        self.window, self.H, self.cach_uoc = window, H, cach_uoc
        self._doc_den = 0
        self._phi_buoc: deque[tuple[int, float]] = deque()
        self.V_uoc: float | None = None

    def quan_sat(self, t: int, pool: Any) -> None:
        rows = pool.log.rows
        while self._doc_den < len(rows) and rows[self._doc_den]["t"] < t:
            r = rows[self._doc_den]
            self._doc_den += 1
            if r["kind"] != "swap":
                continue
            if self.cach_uoc == "chi_mua" and not (r["amount1"] > 0 and r["amount0"] < 0):
                continue
            if self.cach_uoc == "bo_arb" and str(r["owner"]).startswith("arb"):
                continue
            phi = r["fee1"] + r["fee0"] * r["sqrt_price_after"] ** 2
            if self.luat == "ewma72":
                self._cho[r["t"]] = self._cho.get(r["t"], 0.0) + phi
                continue
            if self._phi_buoc and self._phi_buoc[-1][0] == r["t"]:
                self._phi_buoc[-1] = (r["t"], self._phi_buoc[-1][1] + phi)
            else:
                self._phi_buoc.append((r["t"], phi))
        if self.luat == "ewma72":
            for b in range(self._ew_t, t):
                self._ew = self._a_ew * self._cho.pop(b, 0.0) + (1.0 - self._a_ew) * self._ew
                self._ew_n += 1
            self._ew_t = max(self._ew_t, t)
            return
        while self._phi_buoc and self._phi_buoc[0][0] < t - self.H:
            self._phi_buoc.popleft()

    def uoc_V(self, t: int, pool: Any) -> float | None:
        if t < self.H or pool.fee <= 0:
            return None
        if self.luat == "ewma72":
            if self._ew_n == 0:
                return None
            self.V_uoc = self._ew / (1.0 - (1.0 - self._a_ew) ** self._ew_n) / pool.fee * self.window
            return self.V_uoc
        tong = sum(phi for _, phi in self._phi_buoc)
        self.V_uoc = tong / pool.fee * self.window / self.H
        return self.V_uoc

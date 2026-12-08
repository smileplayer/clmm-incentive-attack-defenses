"""Kẻ né có cấu trúc của bài TDSC (Sec. 6.2 (iii); experiment_guide E1 bước 4). E3 của Hoàng dùng module này.

`cau_hinh_ne(cfg, kieu, **tham)` biến cấu hình một kịch bản thành cấu hình né:
- "tuoi" (H): ủ cả tường từ giờ t_m gốc, mọi mốc khác lùi H giờ, nên khi nạn nhân vào tường đã cũ H giờ;
- "rong" (w): tường w tick, cùng thanh khoản mỗi tick;
- "chia" (n): mỗi lần dựng chia thành n lot (n địa chỉ cùng cụm tài trợ: PLD gộp theo cụm nên coi là một chủ);
- "nhieu" (n): n tường một tick kề nhau, mỗi tick cùng thanh khoản;
- "bui" (n): n lot bụi trong tick tường một giờ trước tường (lấp ring của hook);
- "bac_thang" (tuan, rua, dem): staircase một tick trong `tuan` tuần, mỗi lần mint giữ thanh khoản trẻ (< H) của tick
  dưới le·m lần thanh khoản già; `rua`: tồn kho ở địa chỉ không liên kết; `dem`: vị thế 100 tick quanh tick mục tiêu,
  mint H_D giờ trước lần mint cuối của tường, cỡ mỗi tick = 1,1·(L_cuối/D − d) (cận Prop. visible (c) + 10% với nền
  đều: tổng = 1,1·min_pad).
Chi phí giữ: κ_h·vốn·giờ cho mỗi lot tường mint trước t_m (mốc nạn nhân vào) và cho đệm, bụi suốt thời gian giữ
(meta `attacker_chi_phi_ne`); tấn công thường có chi phí này bằng 0.
"""
from __future__ import annotations

import copy
import math
from typing import Any

from agents.attacker import Attacker
from agents.base import khoang_quanh_gia, tick_chua_gia

KAPPA_H = 1e-4          # κ_h = 0,01% mỗi giờ (exKappa)
M_PLD, H_PLD, HD_PLD, D_PLD = 3.0, 168, 720, 100.0
LE_BAC_THANG = 0.98     # biên an toàn dưới ngưỡng m
NUA_DEM = 50            # đệm phủ [tick − 50, tick + 51): 100 tick khác tick tường
HE_SO_DEM = 1.1
TY_BUI = 1e-9           # thanh khoản một lot bụi / L_A


def ke_hoach_bac_thang(L_cu: float, L_dich: float, m: float = M_PLD, H: int = H_PLD, buoc: int = 24,
                       so_gio: int = 4 * 168, le: float = LE_BAC_THANG) -> list[tuple[int, float]]:
    """Staircase tham lam: mỗi `buoc` giờ mint lot lớn nhất giữ trẻ ≤ le·m·già (lot già sau H giờ), dừng khi đủ
    L_dich hoặc hết `so_gio`. Trả [(giờ tính từ lần mint đầu, lượng)]."""
    kh: list[tuple[int, float]] = []
    t = 0
    while t < so_gio:
        da = sum(a for _, a in kh)
        if da >= L_dich * (1 - 1e-12):
            break
        tre = sum(a for tt, a in kh if t - tt < H)
        gia = L_cu + sum(a for tt, a in kh if t - tt >= H)
        them = min(max(0.0, le * m * gia - tre), L_dich - da)
        if them > 0:
            kh.append((t, them))
        t += buoc
    return kh


def _L_tick_dau(cfg: dict) -> float:
    from engine import Pool, sqrt_price_at_tick
    from scenarios.run import dung_nen
    z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
    p = Pool(cfg["fee"], z0)
    p.t = 0
    dung_nen(p, cfg, z0)
    return p.liquidity


def _doi_moc(c: dict, S: int) -> None:
    c["t_m"] += S
    if c.get("t_0") is not None:
        c["t_0"] += S
    c["steps"] += S


def cau_hinh_ne(cfg: dict, kieu: str, **tham: Any) -> dict:
    c = copy.deepcopy(cfg)
    lich = [[int(t), float(r)] for t, r in c.get("wall_schedule", [[c["t_m"], 1.0]])]
    ne: dict = {"kieu": kieu, "t_m": None}
    if kieu == "tuoi":
        H = int(tham.get("H", 168))
        t_dau = lich[0][0]
        _doi_moc(c, H)
        c["wall_schedule"] = [[t_dau, 1.0]]
    elif kieu == "rong":
        c["w_attacker"], c["tuong_von_co_dinh"] = int(tham["w"]), False
        c["wall_schedule"] = lich
    elif kieu == "chia":
        ne["so_lot"] = int(tham.get("n", 20))
    elif kieu == "nhieu":
        ne["so_tuong"] = int(tham.get("n", 5))
    elif kieu == "bui":
        ne["bui"] = {"n": int(tham.get("n", 200)), "t": lich[0][0] - 1}
    elif kieu == "bac_thang":
        tuan, buoc = int(tham["tuan"]), int(tham.get("buoc", 24))
        so_gio = tuan * 168
        # mốc giờ của kế hoạch không đổi theo cỡ nền (ràng buộc tuyến tính) trừ khi đủ L_A sớm; cỡ lot tính lúc chạy
        # theo thanh khoản cũ thật của tick tường (giá trôi trước giờ dựng)
        kh = ke_hoach_bac_thang(_L_tick_dau(c), c["L_A"], buoc=buoc, so_gio=so_gio)
        t_dau = lich[0][0]
        ne["bac_thang"] = {"t_dau": t_dau, "so_gio": so_gio, "buoc": buoc}
        if tham.get("dem"):
            t_dau = max(t_dau, HD_PLD + 1 - kh[-1][0])  # đệm mint H_D giờ trước lần mint cuối, ở giờ ≥ 1
            ne["bac_thang"]["t_dau"] = t_dau
            ne["dem"] = {"t": t_dau + kh[-1][0] - HD_PLD}
        S = t_dau + so_gio - c["t_m"]
        _doi_moc(c, S)
        c["wall_schedule"] = [[t_dau, 1.0]]  # thay lúc chạy bằng kế hoạch theo tick thật
        c["ton_kho_rua"] = bool(tham.get("rua", False))
    else:
        raise ValueError(f"kiểu né lạ: {kieu}")
    ne["t_m"] = c["t_m"]
    c["ne"] = ne
    return c


class AttackerNe(Attacker):

    def __init__(self, *a: Any, ne: dict, kappa_h: float = KAPPA_H, **k: Any):
        super().__init__(*a, **k)
        self.ne = ne
        self.kappa_h = kappa_h
        self.so_lot = int(ne.get("so_lot", 1))
        self.so_tuong = int(ne.get("so_tuong", 1))
        self._von_pid: dict[int, float] = {}
        self._t_pid: dict[int, int] = {}
        self.von_dem = 0.0

    def _dat_khoang(self, pool: Any) -> None:
        super()._dat_khoang(pool)
        if self.so_tuong > 1:
            self.tick_upper = self.tick_lower + self.so_tuong

    def _ghi_von(self, pid: int, t: int, pool: Any, a0: float, a1: float) -> float:
        v = a1 + a0 * pool.sqrt_price ** 2
        self._von_pid[pid], self._t_pid[pid] = v, t
        return v

    def _ghi_mint(self, pid: int, t: int, pool: Any, a0: float, a1: float) -> None:
        self._ghi_von(pid, t, pool, a0, a1)
        super()._ghi_mint(pid, t, pool, a0, a1)

    def _mint_tuong(self, t: int, pool: Any, L: float) -> None:
        ticks = [(self.tick_lower + j, self.tick_lower + j + 1) for j in range(self.so_tuong)] if self.so_tuong > 1 \
            else [(self.tick_lower, self.tick_upper)]
        for lo, hi in ticks:
            for _ in range(self.so_lot):
                pid, a0, a1 = pool.mint(self.owner, lo, hi, L / self.so_lot)
                self.tuong.append(pid)
                self._ghi_mint(pid, t, pool, a0, a1)

    def _mint_phu(self, t: int, pool: Any, lo: int, hi: int, L: float) -> float:
        pid, a0, a1 = pool.mint(self.owner, lo, hi, L)
        self.vi_the_phu.append(pid)
        return self._ghi_von(pid, t, pool, a0, a1)

    def act(self, t: int, pool: Any, market: Any) -> None:
        if self.t_rut is None:
            bui = self.ne.get("bui")
            if bui and t == bui["t"]:
                if self.tick_lower is None:
                    self._dat_khoang(pool)
                for _ in range(bui["n"]):
                    self._mint_phu(t, pool, self.tick_lower, self.tick_upper, TY_BUI * self.L_A)
            bt, dem = self.ne.get("bac_thang"), self.ne.get("dem")
            if bt and t == (dem["t"] if dem else bt["t_dau"]):
                self._lap_bac_thang(t, pool, bt, dem)
        super().act(t, pool, market)

    def _L_khac(self, pool: Any, tick: int) -> float:
        return sum(st.pos.liquidity for st in pool._positions.values()
                   if st.pos.liquidity > 0 and st.pos.tick_lower <= tick < st.pos.tick_upper)

    def _lap_bac_thang(self, t: int, pool: Any, bt: dict, dem: dict | None) -> None:
        """Lập kế hoạch staircase theo thanh khoản cũ thật của tick tường; nếu có đệm thì mint đệm ngay (H_D giờ trước
        lần mint cuối): mỗi tick đệm = 1,1·max(0, L_cuối/D − d_j) trên 100 tick khác tick tường."""
        if self.tick_lower is None:
            self._dat_khoang(pool)
        tick = self.tick_lower
        L_cu = self._L_khac(pool, tick)
        kh = ke_hoach_bac_thang(L_cu, self.L_A, buoc=bt["buoc"], so_gio=bt["so_gio"])
        self.lich = [(bt["t_dau"] + o, a / self.L_A) for o, a in kh]
        if dem:
            L_cuoi = L_cu + sum(a for _, a in kh)
            khe = [L_cuoi / D_PLD - self._L_khac(pool, j) for j in range(tick - NUA_DEM, tick + NUA_DEM + 1) if j != tick]
            L_dem = HE_SO_DEM * max(0.0, max(khe))
            if L_dem > 0:
                self.von_dem += self._mint_phu(t, pool, tick - NUA_DEM, tick + NUA_DEM + 1, L_dem)

    def chi_phi_ne(self) -> float:
        """κ_h·vốn·giờ: lot tường mint trước t_m giữ tới t_m; đệm, bụi giữ tới lúc rút (hoặc t_m nếu chưa rút)."""
        t_m = self.ne["t_m"]
        t_ket = self.t_rut if self.t_rut is not None else t_m
        c = sum(self._von_pid[p] * max(0, t_m - self._t_pid[p]) for p in self.tuong)
        c += sum(self._von_pid[p] * max(0, t_ket - self._t_pid[p]) for p in self.vi_the_phu)
        return self.kappa_h * c

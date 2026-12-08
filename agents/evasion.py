"""Kẻ né có cấu trúc của bài TDSC (Sec. 6.2 (iii); experiment_guide E1 bước 4). E3 của Hoàng dùng module này.

`cau_hinh_ne(cfg, kieu, **tham)` biến cấu hình một kịch bản thành cấu hình né:
- "tuoi" (H): ủ cả tường từ giờ t_m gốc, mọi mốc khác lùi H giờ, nên khi nạn nhân vào tường đã cũ H giờ;
- "rong" (w): tường w tick, cùng thanh khoản mỗi tick;
- "chia" (n): mỗi lần dựng chia thành n lot (n địa chỉ cùng cụm tài trợ: PLD gộp theo cụm nên coi là một chủ);
- "nhieu" (n): n tường một tick kề nhau, mỗi tick cùng thanh khoản;
- "bui" (n): n lot bụi trong tick tường một giờ trước tường (lấp ring của hook);
- "bac_thang" (tuan, rua, dem): staircase một tick trong `tuan` tuần, mỗi lần mint giữ thanh khoản trẻ (< H) của tick
  dưới le·m lần thanh khoản già; `rua`: tồn kho ở địa chỉ không liên kết; `dem`: đệm trên 101 tick [tick − 100, tick]
  (100 tick dưới giá cộng tick tường, nên gần như không giữ token0), cỡ mỗi tick = 1,1·(L_cuối/D − d)/(1 − 1/D)
  (cận Prop. visible (c) + 10%, tính cả phần đệm trên chính tick tường). Đệm phải già ≥ H_D ở MỌI lần mint tường
  làm tick vượt LE_Q·D lần nền (không chỉ lần cuối), nên xong H_D giờ trước lần mint đầu tiên như vậy; đệm lớn hơn
  le·m lần nền thì cũng dựng dần như staircase để chính nó không bật nhánh r.
Chi phí giữ: κ_h·vốn·giờ cho mỗi lot tường mint trước t_m (mốc nạn nhân vào) và cho đệm, bụi suốt thời gian giữ
(meta `attacker_chi_phi_ne`); tấn công thường có chi phí này bằng 0.
"""
from __future__ import annotations

import copy
import math
from typing import Any

from agents.attacker import Attacker
from agents.base import khoang_quanh_gia, tick_chua_gia

KAPPA_H = 1e-4
M_PLD, H_PLD, HD_PLD, D_PLD = 3.0, 168, 720, 100.0
LE_BAC_THANG = 0.98
SO_TICK_DEM = 100
LE_Q = 0.9
TUAN_DEM_MAX = 52
HE_SO_DEM = 1.1
TY_BUI = 1e-9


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


def L_dem_moi_tick(L_cuoi: float, d: list[float] | float) -> float:
    """Cỡ đệm mỗi tick để median già trên tick vượt (L_cuối + đệm)/D, cộng 10%."""
    d_min = min(d) if isinstance(d, list) else float(d)
    return HE_SO_DEM * max(0.0, L_cuoi / D_PLD - d_min) / (1.0 - 1.0 / D_PLD)


def lich_dem(L_nen: float, kh: list[tuple[int, float]], buoc: int = 24) -> dict | None:
    """Đệm cho staircase `kh` trên nền đều L_nen: o_can = lần mint tường đầu tiên làm tick vượt LE_Q·D·L_nen (từ đó
    đệm phải già ≥ H_D); đệm dựng dần (giữ r < m) mất `dai` giờ. None nếu không lần mint nào cần đệm."""
    cong, o_can = L_nen, None
    for o, a in kh:
        cong += a
        if cong >= LE_Q * D_PLD * L_nen:
            o_can = o
            break
    if o_can is None:
        return None
    L_dem = L_dem_moi_tick(L_nen + sum(a for _, a in kh), L_nen)
    kh_dem = ke_hoach_bac_thang(L_nen, L_dem, buoc=buoc, so_gio=TUAN_DEM_MAX * 168)
    return {"o_can": o_can, "L_dem": L_dem, "dai": kh_dem[-1][0] if kh_dem else 0}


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
        L_nen = _L_tick_dau(c)
        kh = ke_hoach_bac_thang(L_nen, c["L_A"], buoc=buoc, so_gio=so_gio)
        t_dau = lich[0][0]
        bt = {"t_dau": t_dau, "so_gio": so_gio, "buoc": buoc}
        dk = lich_dem(L_nen, kh, buoc) if tham.get("dem") else None
        if dk:
            bat_dau = dk["o_can"] - HD_PLD - dk["dai"]
            t_dau = max(t_dau, 1 - bat_dau)
            bt["t_dau"] = t_dau
            ne["dem"] = {"t": t_dau + bat_dau, "t_xong": t_dau + dk["o_can"] - HD_PLD}
        ne["bac_thang"] = bt
        S = t_dau + so_gio - c["t_m"]
        _doi_moc(c, S)
        c["wall_schedule"] = [[t_dau, 1.0]]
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
        self.L_nen_tuong: float | None = None
        self._lich_dem: list[tuple[int, float]] = []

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
            if bt and t == (min(dem["t"], bt["t_dau"]) if dem else bt["t_dau"]):
                self._lap_bac_thang(t, pool, bt, dem)
            for td, a in self._lich_dem:
                if td == t and a > 0:
                    self.von_dem += self._mint_phu(t, pool, self.tick_lower - SO_TICK_DEM, self.tick_lower + 1, a)
        super().act(t, pool, market)

    def _L_khac(self, pool: Any, tick: int) -> float:
        return sum(st.pos.liquidity for st in pool._positions.values()
                   if st.pos.liquidity > 0 and st.pos.tick_lower <= tick < st.pos.tick_upper)

    def _lap_bac_thang(self, t: int, pool: Any, bt: dict, dem: dict | None) -> None:
        """Lập staircase theo thanh khoản thật của tick tường; nếu có đệm thì lập luôn lịch đệm trên [tick − 100, tick]
        trong cửa sổ [dem.t, dem.t_xong] (dựng dần, giữ r < m trên tick đệm nông nhất)."""
        if self.tick_lower is None:
            self._dat_khoang(pool)
        tick = self.tick_lower
        L_cu = self._L_khac(pool, tick)
        self.L_nen_tuong = L_cu
        kh = ke_hoach_bac_thang(L_cu, self.L_A, buoc=bt["buoc"], so_gio=bt["so_gio"])
        self.lich = [(bt["t_dau"] + o, a / self.L_A) for o, a in kh]
        if dem:
            d = [self._L_khac(pool, j) for j in range(tick - SO_TICK_DEM, tick + 1)]
            L_dem = L_dem_moi_tick(L_cu + sum(a for _, a in kh), d)
            if L_dem > 0:
                kh_dem = ke_hoach_bac_thang(min(d), L_dem, buoc=bt["buoc"], so_gio=dem["t_xong"] - dem["t"] + 1)
                self._lich_dem = [(dem["t"] + o, a) for o, a in kh_dem]

    def chi_phi_ne(self) -> float:
        """κ_h·vốn·giờ: lot tường mint trước t_m giữ tới t_m; đệm, bụi giữ tới lúc rút (hoặc t_m nếu chưa rút)."""
        t_m = self.ne["t_m"]
        t_ket = self.t_rut if self.t_rut is not None else t_m
        c = sum(self._von_pid[p] * max(0, t_m - self._t_pid[p]) for p in self.tuong)
        c += sum(self._von_pid[p] * max(0, t_ket - self._t_pid[p]) for p in self.vi_the_phu)
        return self.kappa_h * c

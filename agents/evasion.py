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
`cau_hinh_ne_ghep` ghép ủ, nới, độn, staircase, rửa, đệm trong một cấu hình (không gian tìm kiếm của E3); ủ ở đây giữ lịch
dựng tường gốc, còn kiểu "tuoi" dồn cả tường vào lần dựng đầu.
Chi phí giữ: κ_h·vốn·giờ cho mỗi lot tường mint trước t_m (mốc nạn nhân vào) và cho đệm, bụi suốt thời gian giữ
(meta `attacker_chi_phi_ne`); tấn công thường có chi phí này bằng 0.
Chi phí vốn thêm: c_K·(vốn tường − vốn tường một tick cùng thanh khoản + vốn đệm) (meta `attacker_chi_phi_von_them`,
Prop. evasion (b), Prop. visible (c)). Chi phí né đầy đủ là tổng hai khoản.
"""
from __future__ import annotations

import copy
import math
from typing import Any

from agents.attacker import Attacker
from agents.base import khoang_quanh_gia, tick_chua_gia
from engine import amounts_for_liquidity, sqrt_price_at_tick

KAPPA_H = 1e-4
C_K = 0.01
M_PLD, H_PLD, HD_PLD, D_PLD = 3.0, 168, 720, 100.0
LE_BAC_THANG = 0.98
SO_TICK_DEM = 100
LE_Q = 0.9
TUAN_DEM_MAX = 52
HE_SO_DEM = 1.1
TY_BUI = 1e-9
TY_DON = 0.26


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


def L_dem_moi_tick(L_cuoi: float, d: list[float] | float, he_so: float = 1.0) -> float:
    """Cỡ đệm mỗi tick để median già trên tick vượt (L_cuối + đệm)/D, cộng 10%, nhân `he_so`. L_cuối không gồm thanh
    khoản nạn nhân sẽ nạp; `he_so` > 1 để chỗ cho phần đó, nếu không chính lệnh nạp của nạn nhân bật nhánh dominance."""
    d_min = min(d) if isinstance(d, list) else float(d)
    return he_so * HE_SO_DEM * max(0.0, L_cuoi / D_PLD - d_min) / (1.0 - 1.0 / D_PLD)


def bac_thang_co_dem(L_min: float, L_max: float, d: list[float] | float, L_A: float, buoc: int, so_gio: int,
                     he_so: float) -> tuple[list[tuple[int, float]], float]:
    """(staircase, cỡ đệm mỗi tick). Đệm phủ cả tick tường và già ≥ H khi tường bắt đầu, nên cộng vào thanh khoản già của
    staircase; cỡ đệm lại theo thanh khoản cuối của tường, nên lặp từ 0 tới khi đệm không tăng nữa. L_min, L_max: nền
    của tick tường mỏng nhất, dày nhất; d: nền các tick lân cận."""
    L_dem = 0.0
    for _ in range(50):
        kh = ke_hoach_bac_thang(L_min + L_dem, L_A, buoc=buoc, so_gio=so_gio)
        moi = L_dem_moi_tick(L_max + sum(a for _, a in kh), d, he_so)
        if moi <= L_dem * (1 + 1e-9):
            break
        L_dem = moi
    return kh, L_dem


def lich_dem(L_nen: float, L_A: float, buoc: int, so_gio: int, he_so: float = 1.0) -> dict | None:
    """Staircase sau đệm trên nền đều L_nen. xong: giờ mint đệm cuối tính từ lần mint tường đầu, sao cho đệm già ≥ H_D ở
    lần mint tường đầu tiên làm tick vượt LE_Q·D·L_nen và già ≥ H khi tường bắt đầu; đệm dựng dần (giữ r < m) mất `dai`
    giờ. None nếu tường không cần đệm."""
    kh, L_dem = bac_thang_co_dem(L_nen, L_nen, L_nen, L_A, buoc, so_gio, he_so)
    if L_dem <= 0:
        return None
    cong, o_can = L_nen + L_dem, 0
    for o, a in kh:
        cong += a
        if cong >= LE_Q * D_PLD * L_nen:
            o_can = o
            break
    kh_dem = ke_hoach_bac_thang(L_nen, L_dem, buoc=buoc, so_gio=TUAN_DEM_MAX * 168)
    return {"kh": kh, "L_dem": L_dem, "xong": min(o_can - HD_PLD, -H_PLD), "dai": kh_dem[-1][0]}


def _L_tick_dau(cfg: dict, w: int = 1) -> float:
    """Thanh khoản nền của tick tường lúc đầu; tường w > 1 tick thì lấy tick mỏng nhất."""
    from engine import Pool
    from scenarios.run import dung_nen
    z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
    p = Pool(cfg["fee"], z0)
    p.t = 0
    dung_nen(p, cfg, z0)
    return min([p.liquidity] + [p.liquidity_at(j) for j in range(1, w)])


def _doi_moc(c: dict, S: int) -> None:
    c["t_m"] += S
    if c.get("t_0") is not None:
        c["t_0"] += S
    c["steps"] += S


def _lich_goc(c: dict) -> list[list]:
    return [[int(t), float(r)] for t, r in c.get("wall_schedule", [[c["t_m"], 1.0]])]


def _dat_bac_thang(c: dict, ne: dict, t_dau: int, tuan: int, buoc: int, rua: bool, dem: float, w: int = 1) -> None:
    """Ghi staircase tối đa `tuan` tuần vào cấu hình c và ne. t_m lùi tới hết `tuan` tuần, hoặc tới lúc lần mint cuối già
    đủ H giờ nếu tường đủ cỡ sớm hơn."""
    so_gio = tuan * 168
    L_nen = _L_tick_dau(c, w)
    bt = {"t_dau": t_dau, "so_gio": so_gio, "buoc": buoc}
    dk = lich_dem(L_nen, c["L_A"], buoc, so_gio, dem) if dem else None
    kh = dk["kh"] if dk else ke_hoach_bac_thang(L_nen, c["L_A"], buoc=buoc, so_gio=so_gio)
    if dk:
        t_dau = max(t_dau, 1 - (dk["xong"] - dk["dai"]))
        bt["t_dau"] = t_dau
        ne["dem"] = {"t": t_dau + dk["xong"] - dk["dai"], "t_xong": t_dau + dk["xong"], "he_so": dem}
    ne["bac_thang"] = bt
    _doi_moc(c, t_dau + min(so_gio, kh[-1][0] + H_PLD) - c["t_m"])
    c["wall_schedule"] = [[t_dau, 1.0]]
    c["ton_kho_rua"] = rua


def cau_hinh_ne_ghep(cfg: dict, tuoi: int = 0, w: int = 1, bac_thang: int = 0, buoc: int = 24, rua: bool = False,
                     dem: float = 0.0, don: int = 0) -> dict:
    """Ghép nhiều kiểu né; mọi tham số ở mặc định thì trả bản sao cfg không có khóa `ne`.

    tuoi: lùi t_m, t_0, steps thêm `tuoi` giờ và giữ lịch dựng tường gốc (hoặc staircase), nên lần dựng ở giờ 72 trẻ hơn
    lần ở giờ 48 đúng 24 giờ. w: tường w tick, cùng thanh khoản mỗi tick. bac_thang: số tuần dựng staircase, thay lịch
    gốc, mỗi `buoc` giờ một lần mint. rua: tồn kho ở địa chỉ không liên kết. dem: đệm trước staircase, k = k lần cỡ
    đệm của bài (cận Prop. visible (c) + 10%), 0 = không đệm. Staircase của
    tường w > 1 lập theo tick mỏng nhất, đệm phủ [tick − 100, tick + w). don = W: mỗi lần dựng để 74% thanh khoản ở một tick
    và 26% ở [tick tường, tick tường + W), vừa đủ để phần hẹp dưới 75%; không đi cùng w > 1 hay staircase."""
    tuoi, w, bac_thang, buoc, rua, dem, don = int(tuoi), int(w), int(bac_thang), int(buoc), bool(rua), float(dem), int(don)
    if tuoi < 0 or w < 1 or bac_thang < 0 or buoc < 1 or dem < 0 or don < 0 or don == 1:
        raise ValueError(f"tham số né sai: tuoi={tuoi}, w={w}, bac_thang={bac_thang}, buoc={buoc}, dem={dem}, don={don}")
    if don and (w > 1 or bac_thang):
        raise ValueError("don không đi cùng w > 1 hoặc bac_thang")
    if dem and not bac_thang:
        raise ValueError("dem chỉ dùng cùng bac_thang > 0")
    c = copy.deepcopy(cfg)
    kieu = [ten for ten, co in (("tuoi", tuoi), ("rong", w > 1), ("don", don), ("bac_thang", bac_thang), ("rua", rua)) if co]
    if not kieu:
        return c
    lich = _lich_goc(c)
    ne: dict = {"kieu": "+".join(kieu), "t_m": None}
    if w > 1:
        c["w_attacker"], c["tuong_von_co_dinh"] = w, False
    if don:
        ne["don"] = don
    if bac_thang:
        _dat_bac_thang(c, ne, lich[0][0], bac_thang, buoc, rua, dem, w)
    else:
        c["wall_schedule"] = lich
        if rua:
            c["ton_kho_rua"] = True
    _doi_moc(c, tuoi)
    ne["t_m"] = c["t_m"]
    c["ne"] = ne
    return c


def cau_hinh_ne(cfg: dict, kieu: str, **tham: Any) -> dict:
    c = copy.deepcopy(cfg)
    lich = _lich_goc(c)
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
        _dat_bac_thang(c, ne, lich[0][0], int(tham["tuan"]), int(tham.get("buoc", 24)), bool(tham.get("rua", False)),
                       float(tham.get("dem", 0)))
    else:
        raise ValueError(f"kiểu né lạ: {kieu}")
    ne["t_m"] = c["t_m"]
    c["ne"] = ne
    return c


class AttackerNe(Attacker):

    def __init__(self, *a: Any, ne: dict, kappa_h: float = KAPPA_H, c_K: float = C_K, **k: Any):
        super().__init__(*a, **k)
        self.ne = ne
        self.kappa_h = kappa_h
        self.c_K = c_K
        self.so_lot = int(ne.get("so_lot", 1))
        self.so_tuong = int(ne.get("so_tuong", 1))
        self.don = int(ne.get("don", 0))
        self._von_pid: dict[int, float] = {}
        self._t_pid: dict[int, int] = {}
        self.von_dem = 0.0
        self._von_them_tuong = 0.0
        self._khoang_1: tuple[int, int] | None = None
        self.L_nen_tuong: float | None = None
        self._lich_dem: list[tuple[int, float]] = []

    def _dat_khoang(self, pool: Any) -> None:
        super()._dat_khoang(pool)
        self._khoang_1 = khoang_quanh_gia(pool, 1, self.vi_tri)
        if self.so_tuong > 1:
            self.tick_upper = self.tick_lower + self.so_tuong

    def _ghi_von(self, pid: int, t: int, pool: Any, a0: float, a1: float) -> float:
        v = a1 + a0 * pool.sqrt_price ** 2
        self._von_pid[pid], self._t_pid[pid] = v, t
        return v

    def _ghi_mint(self, pid: int, t: int, pool: Any, a0: float, a1: float) -> None:
        self._von_them_tuong += self._phan_vuot_mot_tick(pool, pid, self._ghi_von(pid, t, pool, a0, a1))
        super()._ghi_mint(pid, t, pool, a0, a1)

    def _phan_vuot_mot_tick(self, pool: Any, pid: int, von: float) -> float:
        """Vốn lot tường vượt vốn của một vị thế một tick cùng thanh khoản ở chỗ tường một tick mặc định, cùng giá lúc
        mint. Tường nhiều tick kề nhau (so_tuong): chỉ lot ở chỗ mặc định được trừ, các lot khác là vốn thêm trọn vẹn."""
        p, (lo, hi) = pool._positions[pid].pos, self._khoang_1
        if (p.tick_lower, p.tick_upper) == (lo, hi):
            return 0.0
        if not (p.tick_lower <= lo and hi <= p.tick_upper):
            return von
        z = pool.sqrt_price
        a0, a1 = amounts_for_liquidity(z, sqrt_price_at_tick(lo), sqrt_price_at_tick(hi), p.liquidity)
        return von - (a1 + a0 * z ** 2)

    def khoang_tuong(self) -> tuple[int | None, int | None]:
        if self.don and self.tick_lower is not None:
            return self.tick_lower, self.tick_lower + self.don
        return super().khoang_tuong()

    def _mint_tuong(self, t: int, pool: Any, L: float) -> None:
        if self.don:
            for hi, l in ((self.tick_upper, (1 - TY_DON) * L), (self.tick_lower + self.don, TY_DON * L)):
                pid, a0, a1 = pool.mint(self.owner, self.tick_lower, hi, l)
                self.tuong.append(pid)
                self._ghi_mint(pid, t, pool, a0, a1)
            return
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
                    self.von_dem += self._mint_phu(t, pool, self.tick_lower - SO_TICK_DEM, self.tick_upper, a)
        super().act(t, pool, market)

    def _L_khac(self, pool: Any, tick: int) -> float:
        return sum(st.pos.liquidity for st in pool._positions.values()
                   if st.pos.liquidity > 0 and st.pos.tick_lower <= tick < st.pos.tick_upper)

    def _lap_bac_thang(self, t: int, pool: Any, bt: dict, dem: dict | None) -> None:
        """Lập staircase theo thanh khoản thật của tick tường (tường nhiều tick: tick mỏng nhất, để r < m ở mọi tick); nếu
        có đệm thì lập luôn lịch đệm trên [tick − 100, mép trên tường) trong cửa sổ [dem.t, dem.t_xong] (dựng dần, giữ
        r < m trên tick đệm nông nhất; cỡ đệm theo tick tường sâu nhất, để q < D ở mọi tick)."""
        if self.tick_lower is None:
            self._dat_khoang(pool)
        L_tuong = [self._L_khac(pool, j) for j in range(self.tick_lower, self.tick_upper)]
        L_cu = min(L_tuong)
        self.L_nen_tuong = L_cu
        if not dem:
            kh = ke_hoach_bac_thang(L_cu, self.L_A, buoc=bt["buoc"], so_gio=bt["so_gio"])
        else:
            d = [self._L_khac(pool, j) for j in range(self.tick_lower - SO_TICK_DEM, self.tick_lower)] + L_tuong
            kh, L_dem = bac_thang_co_dem(L_cu, max(L_tuong), d, self.L_A, bt["buoc"], bt["so_gio"], dem.get("he_so", 1.0))
            if L_dem > 0:
                kh_dem = ke_hoach_bac_thang(min(d), L_dem, buoc=bt["buoc"], so_gio=dem["t_xong"] - dem["t"] + 1)
                self._lich_dem = [(dem["t"] + o, a) for o, a in kh_dem]
        self.lich = [(bt["t_dau"] + o, a / self.L_A) for o, a in kh]

    def von_them(self) -> float:
        """Vốn thêm so với tường một tick cùng thanh khoản: phần nới rộng của các lần mint tường cộng vốn đệm. Bụi bỏ qua."""
        return self._von_them_tuong + self.von_dem

    def chi_phi_von_them(self) -> float:
        """c_K·vốn thêm (Prop. evasion (b), Prop. visible (c)). Chi phí né đầy đủ = chi_phi_ne() + chi_phi_von_them()."""
        return self.c_K * self.von_them()

    def chi_phi_ne(self) -> float:
        """Chỉ tiền giữ, κ_h·vốn·giờ: lot tường mint trước t_m giữ tới t_m; đệm, bụi giữ tới lúc rút (hoặc t_m nếu chưa
        rút). Tiền vốn thêm c_K nằm riêng ở chi_phi_von_them()."""
        t_m = self.ne["t_m"]
        t_ket = self.t_rut if self.t_rut is not None else t_m
        c = sum(self._von_pid[p] * max(0, t_m - self._t_pid[p]) for p in self.tuong)
        c += sum(self._von_pid[p] * max(0, t_ket - self._t_pid[p]) for p in self.vi_the_phu)
        return self.kappa_h * c

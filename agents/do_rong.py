from __future__ import annotations

import math
from typing import Any, Callable

from engine import amounts_for_liquidity, sqrt_price_at_tick

LUOI_W = (1, 2, 5, 10, 20, 50, 100, 200)
LN_TICK = math.log(1.0001)


class PhiLuyThua:

    def __init__(self, alpha: float, w0: float):
        self.alpha, self.w0 = float(alpha), float(w0)

    def __call__(self, w: int) -> float:
        return min(1.0, (w / self.w0) ** self.alpha)

    def __repr__(self) -> str:
        return f"PhiLuyThua(alpha={self.alpha}, w0={self.w0})"


def tao_phi(cfg_phi: dict | None) -> Callable[[int], float] | None:
    if not cfg_phi or float(cfg_phi.get("alpha", 0.0)) == 0.0:
        return None
    return PhiLuyThua(cfg_phi["alpha"], cfg_phi["w0"])


def khoang_tick(tick: int, w: int, vi_tri: str = "giua") -> tuple[int, int]:
    lui = {"tren": 0, "giua": w // 2, "duoi": w - 1}[vi_tri]
    return tick - lui, tick - lui + w


def von_tren_L(z: float, lo: int, hi: int) -> float:
    a0, a1 = amounts_for_liquidity(z, sqrt_price_at_tick(lo), sqrt_price_at_tick(hi), 1.0)
    return a0 * z * z + a1


def l_tren_von(w: int, z: float, tick: int | None = None, vi_tri: str = "giua") -> float:
    from engine import tick_at_sqrt_price
    tick = tick_at_sqrt_price(z) if tick is None else tick
    return 1.0 / von_tren_L(z, *khoang_tick(tick, w, vi_tri))


def l_tren_von_xap_xi(w: int, z: float) -> float:
    return 2.0 / (z * LN_TICK * w)


def g_w(w: int, phi: Callable[[int], float] | None, z: float, tick: int | None = None,
        vi_tri: str = "giua") -> float:
    return (1.0 if phi is None else phi(w)) * l_tren_von(w, z, tick, vi_tri)


def C_V_sao(f: float, V: float, W: float, g: float, c: float) -> float:
    if W <= 0 or g <= 0:
        return 0.0
    return max(0.0, (math.sqrt(f * V * W * g / c) - W) / g)


def Pi_V(C: float, f: float, V: float, W: float, g: float, c: float) -> float:
    return f * V * C * g / (W + C * g) - c * C if C > 0 else 0.0


def chon_w(f: float, V: float, W: float, c: float, phi: Callable[[int], float] | None, z: float,
           luoi=LUOI_W, tick: int | None = None, vi_tri: str = "giua", W_theo_w=None) -> dict:
    bang = []
    for w in luoi:
        g = g_w(w, phi, z, tick, vi_tri)
        Ww = W if W_theo_w is None else W_theo_w(w)
        C = C_V_sao(f, V, Ww, g, c)
        bang.append((w, g, C, Pi_V(C, f, V, Ww, g, c)))
    tot = max(bang, key=lambda r: (r[3], r[1], -r[0]))
    return dict(w=tot[0], g=tot[1], C=tot[2], Pi=tot[3], bang=bang)


DO_SAP_PRIOR = (0.1, 0.2, 0.5)
VI_TRI = ("tren", "giua", "duoi")


def mat_khi_sap(w: int, z: float, tick: int, vi_tri: str, delta: float) -> float:
    lo, hi = khoang_tick(tick, w, vi_tri)
    za, zb = sqrt_price_at_tick(lo), sqrt_price_at_tick(hi)
    a0, a1 = amounts_for_liquidity(z, za, zb, 1.0)
    z1 = z * math.sqrt(1.0 - delta)
    b0, b1 = amounts_for_liquidity(z1, za, zb, 1.0)
    return min(1.0, max(0.0, 1.0 - (b0 * z1 * z1 + b1) / (a0 * z * z + a1)))


def h_rui_ro(w: int, z: float, tick: int, vi_tri: str, prior=DO_SAP_PRIOR) -> float:
    if not prior:
        raise ValueError("prior độ sập rỗng")
    return sum(mat_khi_sap(w, z, tick, vi_tri, d) for d in prior) / len(prior)


def c_hieu_dung(c: float, lam: float, w: int, z: float, tick: int, vi_tri: str, prior=DO_SAP_PRIOR) -> float:
    if not 0.0 <= lam <= 1.0:
        raise ValueError(f"λ phải trong [0, 1], nhận {lam}")
    h1 = h_rui_ro(1, z, tick, "tren", prior)
    if lam == 0.0 or h1 <= 0.0:
        return c
    return c * ((1.0 - lam) + lam * h_rui_ro(w, z, tick, vi_tri, prior) / h1)


def chon_khoang_rui_ro(f: float, V: float, W: float, c: float, lam: float, phi: Callable[[int], float] | None,
                       z: float, tick: int, luoi=LUOI_W, vi_tri=VI_TRI, prior=DO_SAP_PRIOR) -> dict:
    if not 0.0 <= lam <= 1.0:
        raise ValueError(f"λ phải trong [0, 1], nhận {lam}")
    if not prior:
        raise ValueError("prior độ sập rỗng")
    bang = []
    for w in luoi:
        for d in vi_tri:
            g = g_w(w, phi, z, tick, d)
            ce = c_hieu_dung(c, lam, w, z, tick, d, prior)
            bang.append((w, d, g, ce, Pi_V(C_V_sao(f, V, W, g, ce), f, V, W, g, ce)))
    thu_tu = {d: i for i, d in enumerate(vi_tri)}
    tot = max(bang, key=lambda r: (r[4], r[2], -r[0], -thu_tu[r[1]]))
    return dict(w=tot[0], vi_tri=tot[1], g=tot[2], c_eff=tot[3], Pi=tot[4], bang=bang)


def w_sao_hinh_hoc(phi: Callable[[int], float] | None, z: float, luoi=LUOI_W, tick: int | None = None,
                   vi_tri: str = "giua", tol: float = 1e-12) -> int:
    gs = [(w, g_w(w, phi, z, tick, vi_tri)) for w in luoi]
    g_max = max(g for _, g in gs)
    return min(w for w, g in gs if g >= g_max * (1 - tol))


def alpha_sao(w0: float, z: float = 1.0, luoi=LUOI_W, tick: int | None = None, vi_tri: str = "giua",
              hi: float = 5.0, tol: float = 1e-6) -> float:
    roi = lambda a: w_sao_hinh_hoc(PhiLuyThua(a, w0), z, luoi, tick, vi_tri) != 1
    if not roi(hi):
        return math.inf
    lo_a, hi_a = 0.0, hi
    while hi_a - lo_a > tol:
        mid = (lo_a + hi_a) / 2
        lo_a, hi_a = (lo_a, mid) if roi(mid) else (mid, hi_a)
    return hi_a


def ty_le_von(k: float, u: float) -> float:
    pr = 1 / math.sqrt(k) - 1
    return max(0.0, math.sqrt(u / k) - u) / pr if pr > 0 else math.nan


class LPLanhManh:

    def __init__(self, owner: str, von: float, w: int, t_vao: int, t_ra: int, vi_tri: str = "giua",
                 lenh_mau: float = 1000.0):
        self.owner, self.von, self.w = owner, von, w
        self.t_vao, self.t_ra, self.vi_tri, self.lenh_mau = t_vao, t_ra, vi_tri, lenh_mau
        self.pid: int | None = None
        self.L = 0.0
        self.von_thuc = 0.0
        self.trong_dai: list[bool] = []
        self.L_gia: list[float] = []
        self.truot: list[float] = []
        self.phi1 = 0.0

    def act(self, t: int, pool: Any, market: Any) -> None:
        from agents.base import khoang_quanh_gia, tick_chua_gia
        if t == self.t_vao and self.pid is None:
            lo, hi = khoang_quanh_gia(pool, self.w, self.vi_tri)
            self.L = self.von / von_tren_L(pool.sqrt_price, lo, hi)
            self.pid, a0, a1 = pool.mint(self.owner, lo, hi, self.L)
            self.von_thuc = a0 * pool.sqrt_price ** 2 + a1
            self.lo, self.hi = lo, hi
        if self.pid is None or t > self.t_ra:
            return
        if t == self.t_ra:
            pool.burn(self.pid)
            f0, f1 = pool.collect(self.pid)
            self.phi1 = f1 + f0 * pool.sqrt_price ** 2
            self.pid = None
            return
        tick = tick_chua_gia(pool)
        self.trong_dai.append(self.lo <= tick < self.hi)
        self.L_gia.append(pool.liquidity)
        q = pool.quote_swap(zero_for_one=False, amount_in=self.lenh_mau)
        self.truot.append((q.sqrt_price_after / q.sqrt_price_before) ** 2 - 1)

    def tom_tat(self, W: int) -> dict:
        n = max(len(self.trong_dai), 1)
        return dict(w=self.w, von=self.von_thuc, phi1=self.phi1,
                    phi_tren_von=self.phi1 / self.von_thuc * W / n if self.von_thuc > 0 else math.nan,
                    trong_dai=sum(self.trong_dai) / n,
                    L_gia=sum(self.L_gia) / n if self.L_gia else math.nan,
                    truot=sum(self.truot) / n if self.truot else math.nan)


def u_hieu_dung(w_A: int, w_v: int, phi: Callable[[int], float] | None, z: float, B_tren_LA: float = 0.0,
                tick: int | None = None) -> float:
    l1 = l_tren_von(1, z, tick, "tren")
    g_A = g_w(w_A, phi, z, tick, "tren")
    g_v = g_w(w_v, phi, z, tick, "giua")
    return (l1 / g_v) * (g_A / l1 + B_tren_LA)


def w_A_toi_uu(k: float, phi: Callable[[int], float] | None, w_v: int, z: float, luoi=LUOI_W,
               B_tren_LA: float = 0.0, tick: int | None = None) -> dict:
    bang = [(w, u, ty_le_von(k, u)) for w in luoi
            for u in [u_hieu_dung(w, w_v, phi, z, B_tren_LA, tick)]]
    tot = max(bang, key=lambda r: (r[2], -r[0]))
    return dict(w_A=tot[0], u=tot[1], ty_le=tot[2], bang=bang)

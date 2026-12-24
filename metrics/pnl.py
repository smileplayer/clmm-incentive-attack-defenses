from __future__ import annotations

import math

import numpy as np
import pandas as pd

from metrics.indicators import vwap
from metrics.phases import khoang_tuong, mask_tuong

CO_SO = 1.0001


def moc_thay_the(df: pd.DataFrame, ph: dict) -> int:
    t_cuoi = int(df["t"].max())
    return t_cuoi if ph.get("t_0") is None else min(int(ph["t_0"]) + int(ph.get("W", 24)), t_cuoi)


def _t_end(ph: dict, end: str, df: pd.DataFrame | None = None) -> int:
    t = ph["t_b"] if end == "t_b" else ph["t_oot"]
    if t is None:
        if df is not None:
            return moc_thay_the(df, ph)
        raise ValueError(f"vụ không có {end} (giá không sập đủ ngưỡng)")
    return int(t)


def _lp_phu(df: pd.DataFrame, ph: dict, w_max: int) -> pd.DataFrame:
    lo, hi, _ = khoang_tuong(ph)
    mb = df[df["kind"].isin(["mint", "burn"]) & (df["tick_lower"] < hi) & (df["tick_upper"] > lo)
            & ((df["tick_upper"] - df["tick_lower"]) <= max(w_max, hi - lo))]
    mb = mb.sort_values(["t", "seq"]).copy()
    mb["dL"] = np.where(mb["kind"] == "mint", 1.0, -1.0) * mb["liquidity"].astype(float)
    return mb


def _lp_tuong(df: pd.DataFrame, ph: dict) -> pd.DataFrame:
    lo, hi, wt = khoang_tuong(ph)
    mb = df[mask_tuong(df, lo, hi, wt)]
    mb = mb.sort_values(["t", "seq"]).copy()
    mb["dL"] = np.where(mb["kind"] == "mint", 1.0, -1.0) * mb["liquidity"].astype(float)
    return mb


def _swap_sap(df: pd.DataFrame, t_a: int, t_b: int) -> pd.DataFrame:
    sw = df[(df["kind"] == "swap") & (df["t"] >= t_a) & (df["t"] <= t_b)]
    return sw[(sw["amount0"] > 0) & (sw["amount1"] < 0)]


def identify_roles(df: pd.DataFrame, ph: dict, end: str = "t_b", w_max: int = 1,
                   khong_sap: str = "loi") -> dict:
    """Vai theo hành động của Lu et al. Nạn nhân: còn thanh khoản ở tường tại mốc `end`. Sai số cộng dồn của các lần nạp, rút tỉ lệ với
    tường (peak_liquidity) nên ngưỡng "còn" cũng tính theo tường, không theo L còn lại: khi mọi LP đã rút hết, L còn lại chỉ là sai số."""
    te = _t_end(ph, end, df if khong_sap == "moc_thay_the" else None)
    mb = _lp_tuong(df, ph)
    mp = _lp_phu(df, ph, w_max) if (w_max > 1 or ph["wall_tick_upper"] - ph["wall_tick_lower"] > 1) else mb
    L_cuoi = mp[mp["t"] <= te].groupby("owner")["dL"].sum()
    victims = set(L_cuoi[L_cuoi > 1e-9 * max(1.0, L_cuoi.abs().max(), float(ph["peak_liquidity"]))].index)
    trong = mb[(mb["t"] >= ph["t_m"]) & (mb["t"] <= te)]
    wall_prov = set(trong.loc[trong["kind"] == "mint", "owner"]) & set(trong.loc[trong["kind"] == "burn", "owner"])
    pressure = set(_swap_sap(df, ph["t_0"], te)["owner"])
    attackers = wall_prov & pressure
    L_truoc = mb[mb["t"] < ph["t_0"]].groupby("owner")["dL"].sum().clip(lower=0)
    share = L_truoc / L_truoc.sum() if L_truoc.sum() > 0 else L_truoc
    ung_vien = share[share.index.isin(attackers)]
    main = str(ung_vien.idxmax()) if len(ung_vien) else None
    return dict(victims=victims, wall_providers=wall_prov, pressure_traders=pressure,
                attackers=attackers, main_attacker=main, wall_share=share.sort_values(ascending=False))


def _luong_vi_the(L: float, lo: int, hi: int, z: float) -> tuple[float, float]:
    za, zb = CO_SO ** (lo / 2), CO_SO ** (hi / 2)
    zc = min(max(z, za), zb)
    return L * (1 / zc - 1 / zb), L * (zc - za)


def victim_fees(df: pd.DataFrame, victims: set[str], p_alpha: float) -> float:
    c = df[(df["kind"] == "collect") & df["owner"].isin(victims)]
    return float(c["fee1"].sum() + p_alpha * c["fee0"].sum())


def victim_fee_balances(df: pd.DataFrame, victims: set[str], p_alpha: float) -> dict:
    cash = victim_fees(df, victims, p_alpha)
    balances = (df.attrs.get("meta", {}) or {}).get("fee_balances", [])
    selected = [b for b in balances if b["owner"] in victims]
    outstanding = sum(b["owed1"] + p_alpha * b["owed0"] for b in selected)
    locked = sum(b["locked1"] + p_alpha * b["locked0"] for b in selected)
    return dict(cash=cash, outstanding=outstanding, locked=locked,
                accrued=cash+outstanding)


def phat_rut_som(df: pd.DataFrame) -> dict:
    d = df[df["kind"] == "donate"] if "kind" in df else df.iloc[0:0]
    if not len(d):
        return dict(phat_tong=0.0, phat_attacker=0.0, phat_mat=0.0)
    P = df[df["kind"] == "step"].groupby("t")["sqrt_price_after"].last() ** 2
    gia = d["t"].map(P).fillna(d["sqrt_price_after"] ** 2)
    v = d["fee1"] + d["fee0"] * gia
    att = d["owner"].astype(str).str.startswith("attacker:")
    mat = d["liquidity_active_after"] <= 0
    return dict(phat_tong=float(v.sum()), phat_attacker=float(v[att].sum()), phat_mat=float(v[mat].sum()))


def w_max_tu_meta(df: pd.DataFrame) -> int:
    """Độ rộng nạn nhân dùng để nhận diện: w_victim_chon của lượt (nạn nhân tự chọn dải rộng dưới phí theo độ rộng),
    mặc định 1 tick như bài gốc."""
    wv = (df.attrs.get("meta") or {}).get("w_victim_chon")
    return int(wv) if isinstance(wv, (int, float)) and wv == wv and wv >= 1 else 1


GIA_THIET_HAI = ("hai_gio", "tu_lenh_sap", "sau_lenh_sap")


def gia_mot_gio(df: pd.DataFrame, ph: dict, t_b: int, bo_lenh_sap: bool = False) -> float:
    """Giá Alpha như Lu (tr. 1774): trung bình theo khối lượng trong một giờ kể từ t_b. Giờ mô phỏng chứa cả lệnh trước
    cú sập, nên lấy từ lệnh đầu tiên làm giá giảm quá 10% so với tường (định nghĩa t_b của Lu) tới hết giờ sau.
    Mô phỏng xả bằng một, hai lệnh lớn, nên chính lệnh làm sập chiếm gần hết khối lượng; bo_lenh_sap: không tính nó."""
    s = df[(df["kind"] == "swap") & df["t"].isin([t_b, t_b + 1])].sort_values(["t", "seq"])
    ra = ((s["t"] == t_b) & (s["sqrt_price_after"].astype(float) ** 2 < 0.9 * 1.0001 ** ph["wall_tick_lower"])).to_numpy()
    s = s.iloc[int(ra.argmax()) + int(bo_lenh_sap) if ra.any() else 0:]
    x = float(s["amount0"].abs().sum())
    return float(s["amount1"].abs().sum()) / x if x > 0 else float("nan")


def victim_loss(df: pd.DataFrame, ph: dict, end: str = "t_b", victims: set[str] | None = None,
                w_max: int | None = None, khong_sap: str = "loi") -> pd.DataFrame:
    co_tb = ph.get(end if end == "t_b" else "t_oot") is not None and ph.get("t_b") is not None
    if not co_tb and khong_sap == "nan":
        cot = ["x_dep", "y_dep", "x_back", "y_back", "p_alpha", "E_nonalpha", "E_full", "loss_nonalpha",
               "loss_full", "fees"]
        out = pd.DataFrame([{c: math.nan for c in cot}], index=["TOTAL"])
        out["moc"] = "khong_sap"
        return out
    thay = df if (not co_tb and khong_sap == "moc_thay_the") else None
    te = _t_end(ph, end, thay)
    if victims is None:
        w_max = w_max_tu_meta(df) if w_max is None else w_max
        victims = identify_roles(df, ph, end, w_max=w_max, khong_sap="moc_thay_the" if thay is not None else "loi")["victims"]
    P = vwap(df)
    t_b = _t_end(ph, "t_b", thay)
    if t_b not in P.index:
        truoc = P[P.index <= t_b]
        t_b_p = int(truoc.index[-1]) if len(truoc) else int(P.index[0])
    else:
        t_b_p = t_b
    p_alpha = float((P[t_b_p] + P.get(t_b_p + 1, P[t_b_p])) / 2)
    cach = (df.attrs.get("meta") or {}).get("gia_thiet_hai") or "hai_gio"
    if cach not in GIA_THIET_HAI:
        raise ValueError(f"gia_thiet_hai không hợp lệ: {cach!r} (chọn {list(GIA_THIET_HAI)})")
    if cach != "hai_gio" and (p1 := gia_mot_gio(df, ph, t_b, cach == "sau_lenh_sap")) == p1:
        p_alpha = p1
    s = df[df["kind"] == "step"].sort_values(["t", "seq"]).groupby("t").last()
    z_end = float(s.loc[te, "sqrt_price_after"])

    lp = df[df["kind"].isin(["mint", "burn"]) & (df["t"] <= te) & df["owner"].isin(victims)].sort_values(["t", "seq"])
    col = df[(df["kind"] == "collect") & (df["t"] <= te) & df["owner"].isin(victims)]
    rows = {}
    for u in sorted(victims):
        a = lp[lp["owner"] == u]
        m, b = a[a["kind"] == "mint"], a[a["kind"] == "burn"]
        x_dep, y_dep = float(m["amount0"].sum()), float(m["amount1"].sum())
        x_back, y_back = float(-b["amount0"].sum()), float(-b["amount1"].sum())
        for pid, g in a.groupby("position_id"):
            L = float((np.where(g["kind"] == "mint", 1.0, -1.0) * g["liquidity"]).sum())
            if L > 0:
                x, y = _luong_vi_the(L, int(g["tick_lower"].iloc[0]), int(g["tick_upper"].iloc[0]), z_end)
                x_back, y_back = x_back + x, y_back + y
        c = col[col["owner"] == u]
        fees = float(c["fee1"].sum() + p_alpha * c["fee0"].sum())
        E_na = y_dep - y_back - p_alpha * x_back
        E_full = (y_dep + p_alpha * x_dep) - (y_back + p_alpha * x_back)
        rows[u] = dict(x_dep=x_dep, y_dep=y_dep, x_back=x_back, y_back=y_back, p_alpha=p_alpha,
                       E_nonalpha=E_na, E_full=E_full, loss_nonalpha=max(0.0, E_na),
                       loss_full=max(0.0, E_full), fees=fees)
    out = pd.DataFrame.from_dict(rows, orient="index")
    if len(out):
        tong = out.drop(columns="p_alpha").sum()
        tong["p_alpha"] = p_alpha
        out.loc["TOTAL"] = tong
    if thay is not None:
        out["moc"] = "thay_the"
    return out


def _gia_ngoai(df: pd.DataFrame) -> pd.Series:
    s = df[df["kind"] == "step"].sort_values(["t", "seq"]).groupby("t").last()
    pe = s["external_price"].astype(float) if "external_price" in s else pd.Series(np.nan, index=s.index)
    return pe.fillna(s["sqrt_price_after"].astype(float) ** 2)


def farm_pnl(df: pd.DataFrame, owner: str) -> dict:
    a = df[df["owner"] == owner]
    mua = a[(a["kind"] == "swap") & (a["amount1"] > 0) & (a["amount0"] < 0)]
    ban_t = set(a.loc[(a["kind"] == "swap") & (a["amount0"] > 0), "t"].astype(int))
    pe = _gia_ngoai(df)
    gia = [float(pe.get(t - 1, pe[t])) if t in ban_t else float(pe[t]) for t in mua["t"].astype(int)]
    v, x = mua["amount1"].astype(float), -mua["amount0"].astype(float)
    cost = float((v - np.asarray(gia) * x).sum()) if len(mua) else 0.0
    sub = float(a.loc[a["kind"] == "subsidy", "amount1"].sum())
    return dict(farm_volume=float(v.sum()), farm_token0=float(x.sum()), farm_cost=cost,
                farm_subsidy=sub, farm_pnl=sub - cost)


def _truoc_burn_tuong(df: pd.DataFrame, ph: dict) -> int | None:
    lo, hi, wt = khoang_tuong(ph)
    ev = df.sort_values(["t", "seq"]).reset_index(drop=True)
    b = ev.index[(ev["kind"] == "burn") & (ev["t"] >= ph["t_0"]) & mask_tuong(ev, lo, hi, wt)]
    return int(b[0]) if len(b) else None


def vi_the_con_lai(mb: pd.DataFrame) -> list[tuple[float, int, int, str, float]]:
    """(mint − burn, tick dưới, tick trên, chủ, |L| lớn nhất của một sự kiện) của từng vị thế, theo thứ tự mã vị thế."""
    L = mb["liquidity"].to_numpy(dtype=float)
    dL = np.where((mb["kind"] == "mint").to_numpy(), 1.0, -1.0) * L
    lo, hi, chu = (mb[c].tolist() for c in ("tick_lower", "tick_upper", "owner"))
    return [(float(dL[k].sum()), int(lo[k[0]]), int(hi[k[0]]), str(chu[k[0]]), float(np.abs(L[k]).max()))
            for _, k in sorted(mb.groupby("position_id").indices.items())]


def ban_thang(df: pd.DataFrame, ph: dict, x_ban: float, bo_owner: set[str] | frozenset = frozenset(),
              alpha_cost: float | None = None, fee: float | None = None) -> dict:
    from engine import be_phat_lai
    meta = df.attrs.get("meta", {})
    if fee is None:
        fee = meta.get("fee")
    if fee is None:
        sw = df[(df["kind"] == "swap") & (df["amount0"] > 0)]
        fee = float((sw["fee0"] / sw["amount0"]).median())
    i = _truoc_burn_tuong(df, ph)
    if i is None or i == 0 or x_ban <= 0:
        return dict(out=0.0, x_sold=0.0, x_left=float(max(x_ban, 0.0)), value=float("nan"), L_nen=float("nan"),
                    P_truoc=float("nan"))
    ev = df.sort_values(["t", "seq"]).reset_index(drop=True).iloc[:i]
    z = float(ev["sqrt_price_after"].iloc[-1])
    lo, hi, _ = khoang_tuong(ph)
    pool = be_phat_lai(meta, float(fee), z, tick_spacing=int((df.attrs.get("meta") or {}).get("tick_spacing", 1) or 1))
    for L, a, b, u, L_max in vi_the_con_lai(ev[ev["kind"].isin(["mint", "burn"])]):
        if L <= 1e-12 * max(1.0, L_max) or (a >= lo and b <= hi and not u.startswith("bg:")) or u in bo_owner:
            continue
        pool.mint(u, a, b, L)
    lim = None
    if alpha_cost is not None and alpha_cost > 0:
        lim = math.sqrt(alpha_cost / (1 - fee))
        if lim >= z:
            return dict(out=0.0, x_sold=0.0, x_left=float(x_ban), value=float(x_ban * alpha_cost),
                        L_nen=float(pool.liquidity), P_truoc=z * z)
    r = pool.quote_swap(True, amount_in=float(x_ban), sqrt_price_limit=lim)
    x_left = max(float(x_ban) - r.amount_in, 0.0)
    val = r.amount_out + x_left * (alpha_cost or 0.0)
    return dict(out=float(r.amount_out), x_sold=float(r.amount_in), x_left=x_left, value=float(val),
                L_nen=float(pool.liquidity), P_truoc=z * z)


def attacker_profit(df: pd.DataFrame, ph: dict, end: str = "t_b", attackers: set[str] | None = None,
                    alpha_cost: float | None = None, victims: set[str] | None = None,
                    w_max: int | None = None) -> pd.DataFrame:
    te = _t_end(ph, end)
    if attackers is None or victims is None:
        if w_max is None:
            w_max = w_max_tu_meta(df)
        vai = identify_roles(df, ph, end, w_max=w_max)
        attackers = vai["attackers"] if attackers is None else attackers
        victims = vai["victims"] if victims is None else victims
    meta = df.attrs.get("meta", {})
    if alpha_cost is None:
        alpha_cost = meta.get("c_A")
    if alpha_cost is None:
        s = df[df["kind"] == "step"].groupby("t")["sqrt_price_after"].last()
        alpha_cost = float(s[ph["t_0"] - 1] ** 2)
    sap = _swap_sap(df, ph["t_0"], te)
    cua_so = df[(df["t"] >= ph["t_m"]) & (df["t"] <= te)]
    farm_lenh = (cua_so["kind"] == "swap") & (cua_so["amount1"] > 0) & (cua_so["amount0"] < 0)
    cua_so = cua_so[~farm_lenh & (cua_so["kind"] != "subsidy")]
    rows = {}
    for u in sorted(attackers):
        a = cua_so[cua_so["owner"] == u]
        cash1 = float(-a["amount1"].sum() + a["fee1"].where(a["kind"] == "collect", 0).sum())
        d0 = float(-a["amount0"].sum() + a["fee0"].where(a["kind"] == "collect", 0).sum())
        s_u = sap[sap["owner"] == u]
        paper, x_dump = float(-s_u["amount1"].sum()), float(s_u["amount0"].sum())
        bt = ban_thang(df, ph, x_dump, bo_owner=set(attackers) | set(victims), alpha_cost=alpha_cost)
        fm = farm_pnl(df, u)
        rows[u] = dict(paper=paper, x_dump=x_dump, ban_thang=bt["value"], ban_thang_x_sold=bt["x_sold"],
                       excess=paper - bt["value"], net_cash1=cash1, delta_token0=d0, alpha_cost=alpha_cost,
                       **fm, farm_pending=float(meta.get("subsidy_pending_attacker", 0.0) or 0.0)
                       if u == "attacker:0" else 0.0,
                       full=cash1 + d0 * alpha_cost + fm["farm_pnl"])
    out = pd.DataFrame.from_dict(rows, orient="index")
    if len(out):
        tong = out.drop(columns="alpha_cost").sum()
        tong["alpha_cost"] = alpha_cost
        out.loc["TOTAL"] = tong
    return out

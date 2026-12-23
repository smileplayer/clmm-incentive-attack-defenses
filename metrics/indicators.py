from __future__ import annotations

import math

import numpy as np
import pandas as pd

from metrics.phases import PHA, khoang_tuong, mask_tuong, wall_liquidity
from metrics.timeseries import build_timeseries, step_frame

LN_CO_SO = math.log(1.0001)


def subsidy_cost(df: pd.DataFrame, attackers: set[str] | None = None) -> dict:
    meta = df.attrs.get("meta", {}) or {}
    sb = df[df["kind"] == "subsidy"]
    by_owner = sb.groupby("owner")["amount1"].sum()
    if attackers is None:
        attackers = {o for o in by_owner.index if str(o).split(":")[0] == "attacker"}
    paid = float(sb["amount1"].sum())
    pending = float(meta.get("subsidy_pending", 0.0) or 0.0)
    pend_att = float(meta.get("subsidy_pending_attacker", 0.0) or 0.0)
    to_att = float(by_owner[by_owner.index.isin(attackers)].sum()) + pend_att + float(
        meta.get("subsidy_chua_chot_attacker", 0.0) or 0.0)
    chua_chot = float(meta.get("subsidy_chua_chot", 0.0) or 0.0)
    return dict(total=paid + pending + chua_chot, paid=paid, pending=pending, chua_chot=chua_chot, pending_attacker=pend_att,
                clawed=float(meta.get("subsidy_clawed", 0.0) or 0.0), to_attacker=to_att,
                to_farmers=paid + pending + chua_chot - to_att, by_owner=by_owner)


def _trung_binh(s: pd.Series, w: tuple[int, int] | None) -> float:
    if w is None:
        return float("nan")
    x = s[(s.index >= w[0]) & (s.index <= w[1])]
    return float(x.mean()) if len(x) else float("nan")


def pool_liquidity(df: pd.DataFrame, ph: dict) -> dict:
    L = step_frame(df)["L_active"]
    w = ph["windows"]
    mean_before = _trung_binh(L, w["Before"])
    mean_post = _trung_binh(L, w["Post"])
    out = dict(series=L, mean_before=mean_before, mean_post=mean_post,
               ratio_post_before=mean_post / mean_before if mean_before > 0 else float("nan"),
               L_max=float("nan"), L_at_tb=float("nan"), drop_at_tb=float("nan"))
    if ph["t_b"] is not None:
        lo, hi, wt = khoang_tuong(ph)
        e = wall_liquidity(df, hi - lo, wall=(lo, hi), wt=wt)
        e = e[e["t"] <= ph["t_b"]]
        sau_m = e.loc[e["t"] >= ph["t_m"], "L_wall"]
        if len(e) and len(sau_m):
            L_max = float(sau_m.max())
            L_tb = max(float(e["L_wall"].iloc[-1]), 0.0)
            out.update(L_max=L_max, L_at_tb=L_tb, drop_at_tb=(L_max - L_tb) / L_max if L_max > 0 else float("nan"))
    return out


def liquidity_excluding(df: pd.DataFrame, ph: dict, bo_vai: tuple[str, ...] = ("attacker", "victim")) -> dict:
    w = ph["windows"]
    s = step_frame(df)
    buoc = [t for k in ("Before", "Post") if w.get(k) is not None for t in range(w[k][0], w[k][1] + 1) if t in s.index]
    out = dict(mean_before=float("nan"), mean_post=float("nan"))
    if not buoc:
        return out
    lp = df[df["kind"].isin(["mint", "burn"])].sort_values(["t", "seq"])
    vai = lp["owner"].astype(str).str.split(":").str[0]
    lp = lp[~vai.isin(bo_vai)]
    dL = np.where(lp["kind"] == "mint", 1.0, -1.0) * lp["liquidity"].astype(float)
    lp = lp.assign(dL=dL)
    L = {}
    for t in sorted(set(buoc)):
        a = lp[lp["t"] <= t]
        tick = int(s.loc[t, "tick"])
        g = a[(a["tick_lower"] <= tick) & (a["tick_upper"] > tick)]
        L[t] = max(float(g["dL"].sum()), 0.0)
    Ls = pd.Series(L)
    out["mean_before"] = _trung_binh(Ls, w["Before"])
    out["mean_post"] = _trung_binh(Ls, w["Post"])
    return out


def vwap(df: pd.DataFrame) -> pd.Series:
    sw = df[(df["kind"] == "swap") & (df["amount0"].abs() > 0)]
    v = sw["amount1"].abs()
    p = v / sw["amount0"].abs()
    tu = (p * v).groupby(sw["t"]).sum()
    mau = v.groupby(sw["t"]).sum()
    P = step_frame(df)["price"].copy()
    vw = (tu / mau).reindex(P.index)
    return vw.fillna(P).rename("vwap")


def _gia_truoc_burn(df: pd.DataFrame, ph: dict) -> float:
    lo, hi, wt = khoang_tuong(ph)
    ev = df.sort_values(["t", "seq"]).reset_index(drop=True)
    b = ev.index[(ev["kind"] == "burn") & (ev["t"] >= ph["t_0"]) & mask_tuong(ev, lo, hi, wt)]
    if len(b) == 0 or b[0] == 0:
        return float("nan")
    return float(ev.loc[b[0] - 1, "sqrt_price_after"]) ** 2


def price_changes(df: pd.DataFrame, ph: dict) -> dict:
    P = vwap(df)
    t_m, t_0, t_b = ph["t_m"], ph["t_0"], ph["t_b"]
    before = (P[t_m] - P[t_m - 1]) / P[t_m] if t_m - 1 in P.index else float("nan")
    attack = preburn = float("nan")
    if t_b is not None:
        P_b = (P[t_b] + P.get(t_b + 1, P[t_b])) / 2
        attack = (P_b - P[t_0]) / P[t_0]
        p0 = _gia_truoc_burn(df, ph)
        preburn = (P_b - p0) / p0
    return dict(before_price_change=float(before), attack_price_change=float(attack),
                attack_price_change_preburn=float(preburn))


def _rv_theo_pha(df: pd.DataFrame, ph: dict) -> pd.DataFrame:
    sw = df[df["kind"] == "swap"].sort_values(["t", "seq"])
    r_tick = LN_CO_SO * sw["tick_after"].astype(float).diff()
    r_gia = 2 * np.log(sw["sqrt_price_after"].astype(float)).diff()
    rows = {}
    for ten in PHA:
        w = ph["windows"][ten]
        if w is None:
            rows[ten] = dict(RV=np.nan, RV_price=np.nan)
            continue
        m = (sw["t"] >= w[0]) & (sw["t"] <= w[1])
        rows[ten] = dict(RV=float(np.sqrt(np.nansum(r_tick[m] ** 2))),
                         RV_price=float(np.sqrt(np.nansum(r_gia[m] ** 2))))
    return pd.DataFrame.from_dict(rows, orient="index")


def phase_stats(df: pd.DataFrame, ph: dict, eps: float = 1e-9) -> pd.DataFrame:
    ts = build_timeseries(df)
    w = ph["windows"]
    mu0 = _trung_binh(ts["vol_total"], w["Before"])
    mu0_tr = _trung_binh(ts["vol_trade"], w["Before"])
    rows = {}
    for ten in PHA:
        mu = _trung_binh(ts["vol_total"], w[ten])
        mu_tr = _trung_binh(ts["vol_trade"], w[ten])
        rows[ten] = dict(
            hours=0 if w[ten] is None else int(((ts.index >= w[ten][0]) & (ts.index <= w[ten][1])).sum()),
            vol_mean=mu, lift=mu / max(mu0, eps),
            vol_trade_mean=mu_tr, lift_trade=mu_tr / max(mu0_tr, eps))
    return pd.DataFrame.from_dict(rows, orient="index").join(_rv_theo_pha(df, ph))

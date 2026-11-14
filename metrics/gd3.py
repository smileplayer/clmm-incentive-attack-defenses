from __future__ import annotations

import math

import numpy as np
import pandas as pd

from metrics.gd2 import bang_danh_doi, bang_gon

KHOA_GD3 = ("scenario_id", "seed", "victim_type")

CHI_SO_GD3 = [
    ("von_victim", "victim", False, "trung_vi", "vốn victim nạp (token1, theo giá trước khi rút tường)"),
    ("w_victim", "victim", False, "trung_vi", "độ rộng victim chọn (tick)"),
    ("LV_chia_LA", "victim", False, "trung_vi", "L victim trong tick tường / L_A"),
    ("phan_duong_sap", "victim", False, "trung_vi", "phần vốn victim bị cú sập quét qua (0–1)"),
    ("vl_lai_tien", "victim", False, "trung_vi", "lãi/lỗ victim: nhận lại + phí − nạp (token1, không cần t_b)"),
    ("vl_loss_full", "victim", True, "trung_vi", "thiệt hại victim so với ôm (token1, chỉ lượt sập)"),
    ("dc_excess", "tan_cong", False, "trung_vi", "lợi nhuận tăng thêm của kẻ tấn công (token1)"),
    ("dc_lai_tong", "tan_cong", False, "trung_vi", "lãi tổng kẻ tấn công theo địa chỉ (token1)"),
    ("do_sap", "tan_cong", False, "trung_vi", "độ dời giá khi xả (âm = sập)"),
    ("breached", "tan_cong", False, "trung_binh", "tỷ lệ có thiệt hại đo được (sập ≥ 10%)"),
    ("vol_tong", "chi_phi", False, "trung_vi", "tổng khối lượng (token1)"),
    ("vol_farmer", "chi_phi", False, "trung_vi", "khối lượng farmer (token1)"),
    ("lp0_w", "lp", False, "trung_vi", "LP lành mạnh tự chọn: độ rộng (tick)"),
    ("lp0_phi_tren_von", "lp", False, "trung_vi", "LP tự chọn: phí / vốn mỗi cửa sổ"),
    ("lp1_phi_tren_von", "lp", False, "trung_vi", "LP dải cố định 10 tick: phí / vốn mỗi cửa sổ"),
    ("lp0_trong_dai", "lp", False, "trung_vi", "LP tự chọn: tỷ lệ bước giá trong dải"),
    ("lp0_L_gia", "lp", False, "trung_vi", "LP tự chọn: L tại giá (TB)"),
    ("lp0_truot", "lp", False, "trung_vi", "trượt giá lệnh mua 1.000 token1 khi có LP tự chọn"),
    ("lp1_truot", "lp", False, "trung_vi", "trượt giá lệnh mua 1.000 token1 khi có LP 10 tick"),
]


def ma_phi(alpha: float, w0: float) -> str:
    return "khong" if alpha == 0 else f"a{alpha:g}_w{int(w0)}"


def chuan_bi(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["bp"] = [ma_phi(a, w) for a, w in zip(d["alpha"], d["w0"])]
    d["breached"] = d["vl_loss_full"].notna().astype(float)
    return d


def bang_gd3(df: pd.DataFrame, B: int = 2000) -> pd.DataFrame:
    d = chuan_bi(df) if "bp" not in df else df
    dai = bang_danh_doi(d, ("scenario_id", "k", "victim_type"), chi_so=CHI_SO_GD3, B=B)
    ma = d.drop_duplicates("bp").set_index("bp")[["alpha", "w0"]]
    dai = dai.join(ma, on="bp")
    for c in ("", "_lo", "_hi"):
        dai["ty_le" + c] = 1 + dai["pct" + c] / 100
    return dai


def bang_gon_gd3(dai: pd.DataFrame) -> pd.DataFrame:
    dong = []
    for (vu, k, vt, bp), g in dai.groupby(["scenario_id", "k", "victim_type", "bp"], sort=True):
        h = g.set_index("chi_so")
        r = dict(scenario_id=vu, k=k, victim_type=vt, alpha=h["alpha"].iloc[0], w0=h["w0"].iloc[0], bp=bp)
        v = h.loc["von_victim"]
        r |= dict(ty_le_von=v.ty_le, ty_le_von_lo=v.ty_le_lo, ty_le_von_hi=v.ty_le_hi,
                  w_victim=h.loc["w_victim", "tk_bp"], phan_duong_sap=h.loc["phan_duong_sap", "tk_bp"],
                  lai_victim_goc=h.loc["vl_lai_tien", "tk_goc"], lai_victim_hieu=h.loc["vl_lai_tien", "hieu"],
                  lai_victim_hieu_lo=h.loc["vl_lai_tien", "hieu_lo"], lai_victim_hieu_hi=h.loc["vl_lai_tien", "hieu_hi"],
                  dc_excess_goc=h.loc["dc_excess", "tk_goc"], dc_excess_pct=h.loc["dc_excess", "pct"],
                  dc_excess_pct_lo=h.loc["dc_excess", "pct_lo"], dc_excess_pct_hi=h.loc["dc_excess", "pct_hi"],
                  do_sap_hieu=h.loc["do_sap", "hieu"], vol_pct=h.loc["vol_tong", "pct"],
                  lp0_w=h.loc["lp0_w", "tk_bp"], lp0_phi_pct=h.loc["lp0_phi_tren_von", "pct"],
                  lp1_phi_pct=h.loc["lp1_phi_tren_von", "pct"], lp0_truot_pct=h.loc["lp0_truot", "pct"])
        dong.append(r)
    return pd.DataFrame(dong)


def L_nen_tuong(df: pd.DataFrame) -> dict:
    m = df.attrs["meta"]
    a = df[(df["kind"] == "mint") & (df["owner"] == "attacker:0")]
    lo, hi = int(a["tick_lower"].iloc[0]), int(a["tick_upper"].iloc[0])
    t_r = int(m["t_rut"])
    mb = df[df["kind"].isin(["mint", "burn"]) & (df["tick_lower"] <= lo) & (df["tick_upper"] >= hi) & (df["t"] < t_r)]
    mb = mb[~mb["owner"].astype(str).str.startswith(("attacker", "victim", "lp"))]
    B = float((np.where(mb["kind"] == "mint", 1.0, -1.0) * mb["liquidity"]).sum())
    return dict(wall_tick=lo, L_A=float(m["L_A"]), B=B)


def u_giai_tich(alpha: float, w0: float, w_sao: int, L_A: float, B: float, l_tren_von) -> float:
    phi = (lambda w: 1.0) if alpha == 0 else (lambda w: min(1.0, (w / w0) ** alpha))
    return l_tren_von(1) / (phi(w_sao) * l_tren_von(w_sao)) * (L_A * phi(1) + B) / (L_A + B)


TOL_VUNG = 0.01


def vung(k: float, u: float, tol: float = TOL_VUNG) -> str:
    from agents.do_rong import ty_le_von
    r = ty_le_von(k, u)
    return "bang" if abs(r - 1) < tol else ("tang" if r > 1 else "giam")


def doi_chieu(gon: pd.DataFrame, nen: pd.DataFrame, z0: float | None = None) -> pd.DataFrame:
    from agents.do_rong import PhiLuyThua, l_tren_von, ty_le_von, w_sao_hinh_hoc
    from engine import sqrt_price_at_tick
    if z0 is None:
        z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
    l = lambda w: l_tren_von(int(w), z0, 0)
    g = gon[(gon["victim_type"] == "omniscient")].merge(nen, on="scenario_id")
    dong = []
    for _, r in g.iterrows():
        phi = PhiLuyThua(r["alpha"], r["w0"])
        w_lt = w_sao_hinh_hoc(phi, z0, tick=0)
        u_lt = u_giai_tich(r["alpha"], r["w0"], w_lt, r["L_A"], r["B"], l)
        u_th = u_giai_tich(r["alpha"], r["w0"], int(round(r["w_victim"])), r["L_A"], r["B"], l)
        u_c = r["w0"] ** (1 - r["alpha"]) + r["w0"] * r["B"] / r["L_A"] if w_lt == r["w0"] else math.nan
        tl = ty_le_von(r["k"], u_lt)
        dong.append(dict(scenario_id=r["scenario_id"], k=r["k"], alpha=r["alpha"], w0=r["w0"], w_sao_ly_thuyet=w_lt,
                         w_thuc=r["w_victim"], u=u_lt, u_theo_w_thuc=u_th, u_cong_thuc_C=u_c,
                         nguong_u=(1 / math.sqrt(r["k"]) - 1) ** 2, ty_le_giai_tich=tl,
                         ty_le_mo_phong=r["ty_le_von"], ci_lo=r["ty_le_von_lo"], ci_hi=r["ty_le_von_hi"],
                         sai_so=r["ty_le_von"] - tl, sai_so_tuong_doi=(r["ty_le_von"] - tl) / tl if tl > 0 else math.nan,
                         vung_giai_tich=vung(r["k"], u_lt),
                         vung_mo_phong="bang" if abs(r["ty_le_von"] - 1) < TOL_VUNG else
                         ("tang" if r["ty_le_von"] > 1 else "giam")))
    out = pd.DataFrame(dong)
    out["khop_vung"] = out["vung_giai_tich"] == out["vung_mo_phong"]
    return out


def cot_w_A(df: pd.DataFrame) -> str:
    return next(c for c in ("w_A", "w_attacker", "w_tuong") if c in df.columns)


def chon_w_A_toi_uu(df: pd.DataFrame, cot: str = "dc_excess", cach: str = "trung_vi") -> pd.DataFrame:
    w = cot_w_A(df)
    nhom = ["scenario_id", "victim_type", "alpha", "w0"]
    if cach == "theo_seed":
        d = df.sort_values([*nhom, "seed", cot, w], ascending=[True] * 5 + [False, True])
        out = d.groupby([*nhom, "seed"], sort=False).head(1).copy()
    else:
        tv = df.groupby([*nhom, w])[cot].median().reset_index().sort_values([*nhom, cot, w],
                                                                          ascending=[True] * 4 + [False, True])
        chon = tv.groupby(nhom, sort=False).head(1)[[*nhom, w]]
        out = df.merge(chon, on=[*nhom, w])
    out["w_A_toi_uu"] = out[w]
    return out.sort_values([*nhom, "seed"]).reset_index(drop=True)


def ty_le_von_wA_giai_tich(k: float) -> float:
    return 1 / (4 * k * (1 / math.sqrt(k) - 1)) if k >= 0.25 else 1.0


def so_sanh_wA(gon1: pd.DataFrame, gon_opt: pd.DataFrame) -> pd.DataFrame:
    k = ["scenario_id", "k", "victim_type", "alpha", "w0"]
    c = ["ty_le_von", "ty_le_von_lo", "ty_le_von_hi", "dc_excess_pct", "dc_excess_pct_lo", "dc_excess_pct_hi",
         "lai_victim_hieu", "lai_victim_hieu_lo", "lai_victim_hieu_hi", "do_sap_hieu"]
    m = gon1[k + c].merge(gon_opt[k + c + ["w_A_toi_uu", "ty_le_von_giai_tich_wA"]], on=k, suffixes=("_1tick", "_toi_uu"))
    m["sai_so_tuong_doi_wA"] = (m["ty_le_von_toi_uu"] - m["ty_le_von_giai_tich_wA"]) / m["ty_le_von_giai_tich_wA"]
    return m


CHI_SO_RR = [r for r in CHI_SO_GD3 if r[0] in ("von_victim", "phan_duong_sap", "vl_loss_full", "dc_excess")]
NGUONG_RR, TOI_THIEU_RR = -25.0, 4


def bang_ruiro(df: pd.DataFrame, B: int = 2000) -> dict[str, pd.DataFrame]:
    if not (df["lam"] == 0).any():
        raise ValueError("thiếu lượt λ = 0 để ghép cặp")
    d = chuan_bi(df)
    ma = d.drop_duplicates("bp").set_index("bp")[["alpha", "w0"]]
    out = {}
    for ten, nhom in (("phi", ("lam", "scenario_id", "k", "victim_type")), ("phi_gop", ("lam", "victim_type"))):
        out[ten] = bang_danh_doi(d, nhom, chi_so=CHI_SO_RR, B=B).join(ma, on="bp")
    d0 = d[d["alpha"] == 0].copy()
    d0["bp"] = [f"lam{l:g}" for l in d0["lam"]]
    for ten, nhom in (("lam", ("scenario_id", "k", "victim_type")), ("lam_gop", ("victim_type",))):
        t = bang_danh_doi(d0, nhom, chi_so=CHI_SO_RR, B=B, bp_goc="lam0")
        t["lam"] = [float(b[3:]) for b in t["bp"]]
        out[ten] = t
    return out


def ket_luan_ruiro(bang: dict[str, pd.DataFrame], nguong: float = NGUONG_RR, toi_thieu: int = TOI_THIEU_RR) -> dict:
    phi = bang["phi"]
    p = phi[(phi.chi_so == "dc_excess") & (phi.alpha >= 1.5)]
    goc = p[p.lam == 0].set_index(["bp", "victim_type", "scenario_id"])["pct"]
    dem0 = {f"{bp}|{vt}": int((g <= nguong).sum()) for (bp, vt), g in goc.groupby(level=[0, 1])}
    p = p[p.lam > 0].join(goc.rename("pct_lam0"), on=["bp", "victim_type", "scenario_id"])
    p = p.assign(them=p.pct - p.pct_lam0)
    dem2 = {f"{l:g}|{bp}|{vt}": int((g.them <= nguong).sum()) for (l, bp, vt), g in p.groupby(["lam", "bp", "victim_type"])}
    lam = bang["lam"]
    q = lam[lam.chi_so.isin(["phan_duong_sap", "von_victim"]) & (lam.lam > 0)]
    dem3 = {f"{l:g}|{c}|{vt}": int((g.pct <= nguong).sum()) for (l, c, vt), g in q.groupby(["lam", "chi_so", "victim_type"])}
    r2 = any(v >= toi_thieu for v in dem2.values())
    return dict(R1=not r2, R2=r2, R3=any(v >= toi_thieu for v in dem3.values()), nguong=nguong, toi_thieu=toi_thieu,
                chi_tiet_R2=dem2, chi_tiet_R3=dem3, chi_tiet_lam0=dem0)

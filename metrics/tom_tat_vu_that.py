from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path("ket_qua/that")
KHOA = ["scenario_id", "victim_type", "seed"]


def so_that(d: pd.DataFrame, ts: pd.DataFrame) -> pd.DataFrame:
    g = d[d["bp"] == "khong"].groupby(["scenario_id", "victim_type"]).agg(
        LV_mp=("LV_chia_LA", "median"), sap_mp=("do_sap", "median"), loi_them=("dc_excess", "median"),
        thiet_hai_nn=("victim_loss_full", "median")).reset_index()
    ts = ts.assign(scenario_id="VU_" + ts["vu_id"], LV_that=1 / np.sqrt(ts["k"]) - 1)
    return g.merge(ts[["scenario_id", "k", "LV_that", "sap_400"]].rename(columns={"k": "k_that", "sap_400": "sap_that"}), on="scenario_id")


def bien_phap(d: pd.DataFrame) -> pd.DataFrame:
    goc = d[d["bp"] == "khong"][KHOA + ["dc_excess"]].rename(columns={"dc_excess": "goc"})
    x = d[d["bp"] != "khong"].merge(goc, on=KHOA)
    x = x[x["goc"] > 1e-6].copy()
    x["doi"] = (x["dc_excess"] / x["goc"] - 1) * 100
    vu = x.groupby(["victim_type", "bp", "scenario_id"])["doi"].median().reset_index()
    return vu.groupby(["victim_type", "bp"])["doi"].agg(
        n_vu="size", trung_vi="median", nho_nhat="min", lon_nhat="max", cat_tu_50=lambda s: int((s <= -50).sum())).reset_index()


def _cat_theo_cap(d: pd.DataFrame) -> pd.DataFrame:
    goc = d[d["bp"] == "khong"][KHOA + ["dc_excess"]].rename(columns={"dc_excess": "goc"})
    x = d[d["bp"] != "khong"].merge(goc, on=KHOA)
    x = x[x["goc"] > 1e-6].copy()
    x["doi"] = (x["dc_excess"] / x["goc"] - 1) * 100
    return x[["victim_type", "bp", "scenario_id", "seed", "doi"]]


def cat_theo_vu(d: pd.DataFrame) -> pd.DataFrame:
    return _cat_theo_cap(d).groupby(["victim_type", "bp", "scenario_id"])["doi"].agg(doi="median", n_seed="size").reset_index()


def bien_phap_ci(d: pd.DataFrame, B: int = 2000, seed: int = 20260101, muc: float = 0.95) -> pd.DataFrame:
    x = _cat_theo_cap(d)
    rng = np.random.default_rng(seed)
    q = ((1 - muc) / 2 * 100, (1 + muc) / 2 * 100)
    hang = []
    for (vt, bp), g in x.groupby(["victim_type", "bp"]):
        mang = [v["doi"].to_numpy() for _, v in g.groupby("scenario_id")]
        tv = np.array([np.median(m) for m in mang])
        tk = np.empty(B)
        for b in range(B):
            chon = rng.integers(0, len(mang), len(mang))
            tk[b] = np.median([np.median(mang[i][rng.integers(0, len(mang[i]), len(mang[i]))]) for i in chon])
        lo, hi = np.percentile(tk, q)
        hang.append(dict(victim_type=vt, bp=bp, n_vu=len(mang), n_seed_min=min(len(m) for m in mang),
                         trung_vi=float(np.median(tv)), lo=float(lo), hi=float(hi), cat_tu_50=int((tv <= -50).sum())))
    return pd.DataFrame(hang)


def kiem_cau_cap05_warn40(d: pd.DataFrame, nguong: float = -50.0) -> tuple[pd.DataFrame, dict]:
    t = cat_theo_vu(d)
    rong = t.pivot_table(index=["victim_type", "bp"], columns="scenario_id", values="doi")
    du = {bp for bp, g in rong.groupby(level="bp") if len(g) == t["victim_type"].nunique() and bool((g.to_numpy() <= nguong).all())}
    yeu = [(vt, bp, vu, float(rong.loc[(vt, bp), vu])) for vt, bp in rong.index if bp in ("cap05", "warn40")
           for vu in rong.columns if not rong.loc[(vt, bp), vu] <= nguong]
    return rong, dict(bp_du=sorted(du), dung=du == {"cap05", "warn40"}, vu_yeu=yeu)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--vao", default=str(GOC / "kich_ban_vu.csv"))
    ap.add_argument("--B", type=int, default=2000, help="số lần bootstrap cho CI")
    a = ap.parse_args()
    d = pd.read_csv(a.vao)
    s, b = so_that(d, pd.read_csv(GOC / "tham_so_vu.csv")), bien_phap(d)
    s.to_csv(GOC / f"{Path(a.vao).stem}_so_that.csv", index=False)
    b.to_csv(GOC / f"{Path(a.vao).stem}_bien_phap.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(s.to_string(index=False, float_format=lambda x: f"{x:.4g}"))
    print(b.to_string(index=False, float_format=lambda x: f"{x:.1f}"))
    ci = bien_phap_ci(d, a.B)
    ci.to_csv(GOC / f"{Path(a.vao).stem}_bien_phap_ci.csv", index=False)
    rong, kq = kiem_cau_cap05_warn40(d)
    rong.to_csv(GOC / f"{Path(a.vao).stem}_cat_theo_vu.csv")
    print("\nTrung vị qua vụ của % thay đổi lợi tăng thêm, CI 95% bootstrap (phân cụm theo vụ):")
    print(ci.to_string(index=False, float_format=lambda x: f"{x:.1f}"))
    print(f"\n% cắt theo vụ (số seed mỗi vụ ≥ {int(ci['n_seed_min'].min())}):")
    print(rong.to_string(float_format=lambda x: f"{x:.0f}"))
    print(f"\nBiện pháp cắt ≥ 50% ở mọi vụ, cả hai loại: {kq['bp_du']} → câu 'chỉ cap05 và warn40' {'ĐÚNG' if kq['dung'] else 'SAI'}")
    if kq["vu_yeu"]:
        print("Ô cap05/warn40 vi phạm:", kq["vu_yeu"])

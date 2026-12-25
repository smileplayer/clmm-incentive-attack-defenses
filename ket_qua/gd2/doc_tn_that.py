"""Đọc lưới scenarios/quet_tn_that.py. Với mỗi kiểu tác nhân, kẻ tấn công chọn cỡ tường trên nửa đầu số seed và đo trên nửa
còn lại (cách của doc_F_at.py). Thiệt hại lấy cột `loss_sau_xa` nếu có. KTC lấy mẫu lại theo vụ thật (cột `vu_goc`), vì các
kịch bản cùng một vụ dùng chung lịch và k; file không có cột này thì theo kịch bản. Kiểu nào chưa đủ so với hợp kịch bản và hợp seed của cả file thì không tính.

Dùng: python ket_qua/gd2/doc_tn_that.py <file csv>
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

_spec = importlib.util.spec_from_file_location("doc_F_at", Path(__file__).with_name("doc_F_at.py"))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

BANG = (("tự chọn", "lt"), ("tự chọn", "loss"), ("cố định", "lt"), ("cố định", "loss"))


def cat_theo_vu(t: pd.DataFrame, cot: str, rng: np.random.Generator) -> dict:
    """% cắt tổng và khoảng tin cậy 95%, lấy mẫu lại cả cụm kịch bản của một vụ thật."""
    P = t.pivot(index="scenario_id", columns="bp", values=cot)
    if P.isna().any().any():
        raise ValueError("thiếu kịch bản")
    G = P.groupby(t.drop_duplicates("scenario_id").set_index("scenario_id").vu_goc.reindex(P.index)).sum()
    W = rng.multinomial(len(G), np.ones(len(G)) / len(G), 4000)
    ra = {}
    for b in P.columns.drop("khong"):
        x, k = G[b].to_numpy(), G.khong.to_numpy()
        lo, hi = np.percentile(100 * (1 - W @ x / (W @ k)), [2.5, 97.5])
        ra[b] = (100 * (1 - x.sum() / k.sum()), lo, hi)
    return ra


def hieu_cat(t: pd.DataFrame, cot: str, a: str, b: str, rng: np.random.Generator) -> tuple[float, float, float]:
    """% cắt của a trừ % cắt của b (điểm phần trăm) và khoảng tin cậy 95%, lấy mẫu lại theo vụ thật, ghép cặp."""
    G = t.pivot_table(index="vu_goc", columns="bp", values=cot, aggfunc="sum")
    x, k = (G[b] - G[a]).to_numpy(), G.khong.to_numpy()
    W = rng.multinomial(len(G), np.ones(len(G)) / len(G), 4000)
    lo, hi = np.percentile(100 * (W @ x) / (W @ k), [2.5, 97.5])
    return 100 * x.sum() / k.sum(), lo, hi


def cat_theo_gio_giu(t: pd.DataFrame, cot: str, gio: pd.Series, H: int = 168) -> pd.DataFrame:
    """% cắt tổng, tách kịch bản giữ tường tới H giờ và lâu hơn (quá H thì thanh khoản đứng từ đầu được PWR trả phí đủ)."""
    return cat_theo_muc(t, cot, (gio > H).map({False: f"≤ {H}", True: f"> {H}"}))


def cat_theo_muc(t: pd.DataFrame, cot: str, muc: pd.Series) -> pd.DataFrame:
    """% cắt tổng ở từng nhóm kịch bản; muc: kịch bản → tên nhóm."""
    P = t.pivot(index="scenario_id", columns="bp", values=cot)
    G = P.groupby(muc.reindex(P.index)).sum()
    return (100 * (1 - G.drop(columns="khong").div(G.khong, axis=0))).T


def moi_phieu(y: pd.DataFrame) -> pd.Series:
    """% cắt Δ mỗi biện pháp, mỗi kịch bản một phiếu (kẹp ±100, bỏ kịch bản có Δ không phòng thủ ≤ 1)."""
    if not len(y):
        return pd.Series(dtype=float)
    P = y.pivot(index="scenario_id", columns="bp", values="lt")
    P = P[P.khong > 1]
    return (100 * (1 - P.div(P.khong, axis=0))).clip(-100, 100).mean()


def in_kieu(x: pd.DataFrame, chon: list, do: list) -> None:
    t = F.chon_co(x, chon, do)
    c = x[(x.m_LA == 1) & x.seed.isin(do)].groupby(["scenario_id", "bp"])[["lt", "loss"]].mean().reset_index()
    k = t[t.bp == "khong"]
    print(f"không phòng thủ, tự chọn: Δ {k['lt'].mean():.0f} thiệt hại {k.loss.mean():.0f}; "
          f"cỡ tường chọn {k.m_LA.value_counts().sort_index().to_dict()}")
    nho = x[(x.m_LA == 0.01) & (x.bp == "khong") & x.seed.isin(do)]
    if len(nho):
        v, chon_tb = nho.groupby("scenario_id").lt.mean().mean(), k["lt"].mean()
        ti = f"{100 * v / chon_tb:.0f}%" if chon_tb > 0 else "-"
        print(f"không tường (m = 0,01), không phòng thủ: Δ {v:.0f}, bằng {ti} Δ tự chọn")
    rng = np.random.default_rng(0)
    cat = F.cat
    if "vu_goc" in x and x.vu_goc.notna().all():
        cat, vu = cat_theo_vu, x.drop_duplicates("scenario_id").set_index("scenario_id").vu_goc
        t, c = (y.assign(vu_goc=y.scenario_id.map(vu)) for y in (t, c))
    bang = {(ten, cot): cat(y, cot, rng) if len(y) else {} for ten, y in (("tự chọn", t), ("cố định", c))
            for cot in ("lt", "loss")}
    deu, deu_co = (moi_phieu(y) for y in (t, c))
    print("% cắt [KTC 95%]: Δ tự chọn | thiệt hại tự chọn | Δ cố định m = 1 | thiệt hại cố định m = 1 | "
          "Δ tự chọn, mỗi kịch bản một phiếu | Δ cố định m = 1, mỗi kịch bản một phiếu")
    for b in sorted(set(x.bp) - {"khong"}):
        o = [f"{v[0]:.0f} [{v[1]:.0f}; {v[2]:.0f}]" if (v := bang[cot].get(b)) else "-" for cot in BANG]
        o += [f"{s[b]:.0f}" if b in s and pd.notna(s[b]) else "-" for s in (deu, deu_co)]
        print(f"{b:<9} " + " | ".join(o))
    if cat is cat_theo_vu and {"t_0", "t_m"} <= set(x) and len(t):
        dau = x.drop_duplicates("scenario_id").set_index("scenario_id")
        gio = dau.t_0 - dau.t_m
        if "sigma" in x:
            muc = (dau.sigma / dau.fee).round(1)
            for ten, cot in (("Δ", "lt"), ("thiệt hại", "loss")):
                b = cat_theo_muc(t, cot, muc)
                print(f"% cắt {ten} tự chọn, theo mức trợ cấp σ/phí = " + " / ".join(f"{c:g}" for c in b) + ": " + ", ".join(
                    f"{i} " + " / ".join(f"{v:.0f}" for v in h) for i, h in b.iterrows()))
        so = vu.groupby(gio > 168).nunique()
        for ten, cot in (("Δ", "lt"), ("thiệt hại", "loss")):
            print(f"% cắt {ten} tự chọn, theo giờ giữ (số vụ ≤ 168: {so.get(False, 0)}, > 168: {so.get(True, 0)}): " + ", ".join(
                f"{b} " + " / ".join(f"{h[n]:.0f}" for n in ("≤ 168", "> 168") if n in h) for b, h in cat_theo_gio_giu(t, cot, gio).iterrows()))
            if {"pwr", "cap05"} <= set(x.bp):
                print(f"  pwr trừ cap05, {ten} tự chọn: " + "{:+.0f} [{:.0f}; {:.0f}] điểm %".format(*hieu_cat(t, cot, "pwr", "cap05", rng)))
    if "farm_truoc" in x:
        farm = x[(x.m_LA == 1) & x.seed.isin(do)].groupby("bp").farm_truoc.mean()
        if farm.get("khong", 0) > 0:
            print("farm lúc chưa có tường, so với không phòng thủ: "
                  + ", ".join(f"{b} {100 * v / farm['khong']:.0f}%" for b, v in farm.items() if b != "khong"))
    ds = x.merge(t[["scenario_id", "bp", "m_LA"]], on=["scenario_id", "bp", "m_LA"])
    ds = ds[ds.seed.isin(do)]
    khong_sap = ds.victim_loss_full.isna().groupby(ds.bp).sum()
    print("lượt không sập 10% (tính thiệt hại 0), cỡ tường tự chọn: "
          + ", ".join(f"{b} {int(n)}" for b, n in khong_sap.items()))
    g, p = ds[ds.bp == "khong"], ds[ds.bp == "pwrd"]
    print(f"trung vị lift_farm (không phòng thủ): {g.lift_farm.median():.3g}")
    print(f"trung vị gio_bot_bao_dong_truoc (pwrd): {p.gio_bot_bao_dong_truoc.median():.3g}")
    print(f"trung vị phần khối lượng farm PWR giữ lại do bot (không phòng thủ): {(g.pwr_giu_bot / g.vol_farmer).median():.3f}")


def main(tep: str) -> None:
    d = pd.read_csv(tep).copy()
    excess = d["dc_excess_chay" if "dc_excess_chay" in d else "dc_excess"]
    d = d.assign(lt=excess + d.dc_farm_pnl - (d.chi_tu_quay.fillna(0.0) if "chi_tu_quay" in d else 0.0), loss=d["loss_sau_xa" if "loss_sau_xa" in d else "victim_loss_full"].fillna(0.0))
    kich_ban, seed = d.scenario_id.nunique(), sorted(int(s) for s in d.seed.unique())
    print(f"{len(d)} dòng, {kich_ban} kịch bản, seed {seed}")
    chon, do = (seed[:len(seed) // 2], seed[len(seed) // 2:]) if len(seed) > 1 else (seed, seed)
    print(f"seed chọn {chon}, đo {do}")
    if len(seed) == 1:
        print("CẢNH BÁO: một seed, chọn và đo trên cùng seed")
    for kieu, x in d.groupby("kieu_tn", sort=False):
        print(f"\n== {kieu} ==")
        du = kich_ban * len(seed) * x.bp.nunique() * x.m_LA.nunique()
        co = len(x.drop_duplicates(["scenario_id", "bp", "m_LA", "seed"]))
        if co < du or "khong" not in set(x.bp):
            print(f"{kieu}: thiếu {du - co} lượt" + ("" if "khong" in set(x.bp) else ", thiếu lượt không phòng thủ")
                  + ", không tính")
            continue
        in_kieu(x, chon, do)


if __name__ == "__main__":
    main(sys.argv[1])

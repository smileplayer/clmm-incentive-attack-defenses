"""Bể không bị tấn công: mỗi biện pháp làm mất bao nhiêu khối lượng do thưởng tạo ra, và PWR đổi thế nào khi một phần thanh khoản
nền là vị thế trẻ và hẹp (khóa `bg_tre_hep`).

Thước đo là khối lượng cả bể: (không phòng thủ − biện pháp) / (không phòng thủ − tắt thưởng). Không dùng `vol_farmer`, vì farmer
cũng mua khi giá bể thấp hơn giá ngoài. Phần mua đó không cần thưởng; khi farmer nghỉ thì arbitrageur làm thay.

Cấu hình: bản đề xuất của lưới --tdsc (`f001_sau045_that_s5`, c_V gộp, farmer trả phí hai lượt), nạn nhân chạy theo phí.
Dùng: python -m scenarios.quet_nen_tre [--seeds 4] [--procs 8] [--out ket_qua/gd2/nen_tre_be_thuong.csv]
"""
from __future__ import annotations

import argparse
from multiprocessing import Pool

import numpy as np
import pandas as pd

from scenarios import quet_gd2 as q

BT = "f001_sau045_that_s5"
X = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0)
BP = ("khong", "tat_thuong", "cap50", "cap05", "delay168", "warn40", "dyncap", "pwrd")
BANG = {**q.BIEN_PHAP_TDSC, **q.TAT_THUONG}
THEM = {"khong_ke_tan_cong": True, "bg_tuoi_dau": 720, "pwr_bong": True, q.COT_ARB_TRUOC: True, "farmer_hai_chieu": True,
        "gia_ngoai_luc_xa": True}
COT = ("scenario_id", "seed", "vol_farmer", "vol_tong", "subsidy_total", "sigma", "fee", "pwr_giu_tong")


def kich_ban() -> list[dict]:
    return list({v[0]["id"]: v[0] for v in q.danh_sach_viec("tdsc", 1, bien_the=BT)}.values())


def co_them(farmer_khu_hoi: bool = False, gia_yen: bool = False) -> dict:
    """gia_yen: giá ngoài đứng yên thay cho dao động 0,2%/giờ của bảng chính. Trước khi dựng tường, 6/8 bể thật giữ nguyên tick 83–98% số giờ."""
    return {**({"farmer_khu_hoi": True} if farmer_khu_hoi else {}), **({"vol_pre": 0.0} if gia_yen else {})}


def chay_mot(viec: tuple) -> list[dict]:
    vu, xs, seeds, *co = viec
    goc = {**THEM, **(co[0] if co else {})}
    them = {**goc, q.COT_C_V_GOP: q.ti_so_kich_ban({k: v for k, v in vu.items() if k != "_m_LA"}, BT, goc)}
    ra = []
    for sd in seeds:
        for bp, x in [(b, 0.0) for b in BP] + [("pwr", x) for x in xs]:
            r = q.dong_ket_qua(vu, bp, "adaptive", sd, None, BANG, BT, {**them, "bg_tre_hep": x}, {"ke_tan_cong": 0})
            ra.append({"muc": f"pwr_{x:g}" if bp == "pwr" else bp, **{c: r.get(c) for c in COT}})
    return ra


def phan_mat(d: pd.DataFrame, B: int = 4000) -> pd.DataFrame:
    """% khối lượng do thưởng tạo ra bị mất ở mỗi mức, khoảng 95% lấy mẫu lại theo kịch bản."""
    P = d.pivot(index=["scenario_id", "seed"], columns="muc", values="vol_tong")
    if not {"khong", "tat_thuong"} <= set(P) or P.isna().any().any():
        raise ValueError("thiếu mốc không phòng thủ, mốc tắt thưởng hoặc thiếu lượt")
    P = P.groupby("scenario_id").mean()
    goc = (P.khong - P.tat_thuong).to_numpy()
    W = np.random.default_rng(0).multinomial(len(P), np.ones(len(P)) / len(P), B)
    ra = {}
    for b in P.columns.drop("khong"):
        x = (P.khong - P[b]).to_numpy()
        lo, hi = np.percentile(100 * (W @ x) / (W @ goc), [2.5, 97.5])
        ra[b] = {"mat": 100 * x.sum() / goc.sum(), "lo": lo, "hi": hi}
    return pd.DataFrame(ra).T


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--out", default="ket_qua/gd2/nen_tre_be_thuong.csv")
    ap.add_argument("--farmer_khu_hoi", action="store_true", help="farmer bán lại ngay trong bể số token vừa mua; dùng kèm --out khác")
    ap.add_argument("--gia_yen", action="store_true", help="giá ngoài đứng yên; dùng kèm --out khác")
    a = ap.parse_args()
    co = co_them(a.farmer_khu_hoi, a.gia_yen)
    with Pool(a.procs) as p:
        d = pd.DataFrame([r for o in p.imap(chay_mot, [(v, X, tuple(range(a.seeds)), co) for v in kich_ban()]) for r in o])
    d.to_csv(a.out, index=False)
    s = d.groupby("muc")[["vol_tong", "vol_farmer", "subsidy_total"]].sum()
    r = phan_mat(d)
    r["mat_vol_farmer"] = 100 * (1 - s.vol_farmer / s.vol_farmer["khong"])
    r["thuong_bi_giu"] = 100 * (1 - s.subsidy_total / s.subsidy_total["khong"])
    print(f"{len(d)} lượt, {d.scenario_id.nunique()} kịch bản, {a.seeds} seed; thưởng tạo ra "
          f"{100 * (1 - s.vol_tong['tat_thuong'] / s.vol_tong['khong']):.2f}% khối lượng cả bể")
    print("mat, lo, hi: % khối lượng do thưởng tạo ra bị mất; mat_vol_farmer: % vol_farmer bị mất (thước cũ)")
    print(r.round(1).to_string())


if __name__ == "__main__":
    main()

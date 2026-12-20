"""Kẻ tấn công chọn cỡ tường, có PWR và PWR+D: nối lưới cũ (tomtat_F_f001_v5_cVgop_h1.csv và _m0.*.csv, chỉ m <= 1) với lưới
mới của quet_gd2 --F_pwr (tên file là tham số dòng lệnh), rồi tính như doc_tuong_nho.py: lợi tăng thêm lt = dc_excess +
dc_farm_pnl, mức cắt = lợi ở cỡ tường lợi nhất khi có biện pháp / lợi ở cỡ tường lợi nhất khi không có - 1, %. Cỡ tường chọn
trên seed 0-4, lợi tính trên seed 5-9; KTC 95% bootstrap theo kịch bản. Trước khi nối kiểm dòng khong của hai lưới trùng nhau.

Dùng: python ket_qua/gd2/doc_F_pwr.py [tomtat_Fpwr_f001_cVgop.csv]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).parent
CU = "tomtat_F_f001_v5_cVgop"
K = ["scenario_id", "m_LA", "bp", "victim_type", "seed"]
CAC_COT_KIEM = ["LV_chia_LA", "dc_excess", "dc_farm_pnl"]
SAI_SO = 1e-9
M_TOI_DA_CU = 1.0


def doc_luoi_cu() -> pd.DataFrame:
    tep = [D / f"{CU}_h1.csv"] + sorted(D.glob(f"{CU}_m0.*.csv"))
    d = pd.concat([pd.read_csv(f) for f in tep], ignore_index=True)
    print("lưới cũ:", [f.name for f in tep])
    return d[d.m_LA <= M_TOI_DA_CU].reset_index(drop=True)


def kiem_khong(cu: pd.DataFrame, moi: pd.DataFrame) -> bool:
    a = cu[cu.bp == "khong"].set_index(["scenario_id", "m_LA", "victim_type", "seed"])
    b = moi[moi.bp == "khong"].set_index(["scenario_id", "m_LA", "victim_type", "seed"])
    chung = a.index.intersection(b.index)
    print(f"\nKIỂM dòng khong: cũ {len(a)} dòng, mới {len(b)} dòng, chung {len(chung)} ô")
    if not len(chung):
        print("KHÔNG CÓ Ô CHUNG để so, không nối.")
        return False
    tot = True
    for c in CAC_COT_KIEM:
        x, y = a.loc[chung, c].astype(float), b.loc[chung, c].astype(float)
        cung_nan = x.isna() & y.isna()
        lech = ((x - y).abs() / np.maximum(np.maximum(x.abs(), y.abs()), 1e-300)).where(~cung_nan, 0.0)
        lech = lech.where(~(x.isna() ^ y.isna()), np.inf)
        n_xau = int((lech > SAI_SO).sum())
        print(f"   {c:<12} lệch tương đối lớn nhất {lech.max():.3e}, số ô vượt {SAI_SO:g}: {n_xau}")
        tot &= n_xau == 0
    thieu_moi = len(a.index.difference(b.index))
    print(f"   ô khong của lưới cũ không có ở lưới mới: {thieu_moi}")
    print("   KẾT QUẢ: " + ("TRÙNG, nối lưới." if tot else "LỆCH"))
    if not tot:
        print("\n" + "!" * 78)
        print("!!  DÒNG khong CỦA HAI LƯỚI KHÔNG TRÙNG NHAU. KHÔNG NỐI. BÁO LẠI TRƯỚC KHI DÙNG SỐ NÀY.  !!")
        print("!" * 78)
    return tot


def tot_nhat(x: pd.DataFrame, tu: float = 0.0) -> pd.DataFrame:
    x = x[x.m_LA >= tu]
    a = x[x.seed < 5].groupby(["scenario_id", "bp", "m_LA"]).loi.mean()
    chon = a.groupby(["scenario_id", "bp"]).idxmax()
    b = x[x.seed >= 5].groupby(["scenario_id", "bp", "m_LA"]).loi.mean()
    return b.loc[chon.to_list()].reset_index()


def main(ten_moi: str) -> None:
    rng = np.random.default_rng(0)
    cu = doc_luoi_cu()
    moi = pd.read_csv(D / ten_moi)
    print("lưới mới:", ten_moi, len(moi), "dòng, bp", sorted(moi.bp.unique()), "m", sorted(moi.m_LA.unique()))
    if not kiem_khong(cu, moi):
        sys.exit(1)
    d = pd.concat([cu, moi], ignore_index=True).drop_duplicates(K, keep="first")
    print(f"\nsau nối: {len(d)} dòng; dòng mỗi m {d.groupby('m_LA').size().to_dict()}")
    print("dòng mỗi bp:", d.groupby("bp").size().to_dict())
    d = d.assign(loi=d.dc_excess + d.dc_farm_pnl)
    if d["loi"].isna().any():
        print(f"CẢNH BÁO: {int(d['loi'].isna().sum())} dòng không có lợi, bỏ")
        d = d[d["loi"].notna()]
    for vt, x in d.groupby("victim_type"):
        for ten, tu in (("cỡ tường từ 0,25", 0.25), ("cỡ tường từ 0,05", 0.0)):
            t = tot_nhat(x, tu)
            P = t.pivot(index="scenario_id", columns="bp", values="loi")
            P = P.dropna(subset=["khong"])
            k = P.khong.to_numpy()
            print(f"\n{vt}, {ten}: nền {k.mean():.0f}, {len(P)} kịch bản")
            for b in P.columns.drop("khong"):
                ok = P[b].notna().to_numpy()
                if ok.sum() < len(P):
                    print(f"   {b:<9} thiếu {len(P) - int(ok.sum())} kịch bản")
                Pb, kb = P[b].to_numpy()[ok], k[ok]
                Wb = rng.multinomial(len(Pb), np.ones(len(Pb)) / len(Pb), 4000)
                e = np.percentile(100 * ((Wb @ Pb) / (Wb @ kb) - 1), [2.5, 97.5])
                m = t[t.bp == b].m_LA
                nho = 100 * (m == x[x.m_LA >= tu].m_LA.min()).mean()
                print(f"   {b:<9} {100 * (Pb.mean() / kb.mean() - 1):6.0f} [{e[0]:.0f};{e[1]:.0f}]  "
                      f"m trung vị {m.median():.2f}, chọn mức nhỏ nhất {nho:.0f}%")
        print("   lợi trung bình theo m:")
        print(x.pivot_table(index="m_LA", columns="bp", values="loi").round(0).to_string())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "tomtat_Fpwr_f001_cVgop.csv")

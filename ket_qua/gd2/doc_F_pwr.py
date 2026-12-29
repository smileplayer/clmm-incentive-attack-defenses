"""Kẻ tấn công chọn cỡ tường, có PWR và PWR+D: nối lưới cũ (tomtat_F_f001_v5_cVgop_h1.csv và _m0.*.csv, chỉ m <= 1) với lưới
mới của quet_gd2 --F_pwr (tên file là tham số dòng lệnh), rồi tính: lợi tăng thêm lt = dc_excess +
dc_farm_pnl, mức cắt = lợi ở cỡ tường lợi nhất khi có biện pháp / lợi ở cỡ tường lợi nhất khi không có - 1, %. Cỡ tường chọn
trên seed 0-4, lợi tính trên seed 5-9; KTC 95% bootstrap theo kịch bản. Trước khi nối kiểm dòng khong của hai lưới trùng nhau.

Dùng: python ket_qua/gd2/doc_F_pwr.py [tomtat_Fpwr_f001_cVgop.csv]
      python ket_qua/gd2/doc_F_pwr.py --chi_luoi_cu        chỉ lưới cũ, đủ cỡ tường 0,05–4, không nối
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from thong_ke import co_loi_nhat, ktc_muc_cat, lay_mau

D = Path(__file__).parent
CU = "tomtat_F_f001_v5_cVgop"
K = ["scenario_id", "m_LA", "bp", "victim_type", "seed"]
CAC_COT_KIEM = ["LV_chia_LA", "dc_excess", "dc_farm_pnl"]
SAI_SO = 1e-9
M_TOI_DA_CU = 1.0


def tep_luoi_cu() -> list[Path]:
    return [D / f"{CU}_h1.csv"] + sorted(D.glob(f"{CU}_m0.*.csv"))


def doc_luoi_cu() -> pd.DataFrame:
    tep = tep_luoi_cu()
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


def in_bang(d: pd.DataFrame, chung_mau: bool) -> None:
    """chung_mau: mọi biện pháp của một bảng dùng chung một lượt lấy mẫu lại; không thì mỗi biện pháp một lượt."""
    rng = np.random.default_rng(0)
    for vt, x in d.groupby("victim_type"):
        for ten, tu in (("cỡ tường từ 0,25", 0.25), ("cỡ tường từ 0,05", 0.0)):
            t = co_loi_nhat(x, tu)
            P = t.pivot(index="scenario_id", columns="bp", values="loi")
            P = P.dropna(subset=["khong"])
            k = P.khong.to_numpy()
            W = lay_mau(rng, len(P), 4000) if chung_mau else None
            print(f"\n{vt}, {ten}: nền {k.mean():.0f}, {len(P)} kịch bản")
            for b in P.columns.drop("khong"):
                ok = P[b].notna().to_numpy()
                if ok.sum() < len(P):
                    print(f"   {b:<9} thiếu {len(P) - int(ok.sum())} kịch bản")
                Pb, kb = P[b].to_numpy()[ok], k[ok]
                e = ktc_muc_cat(Pb, kb, W if chung_mau else lay_mau(rng, len(Pb), 4000))
                m = t[t.bp == b].m_LA
                nho = 100 * (m == x[x.m_LA >= tu].m_LA.min()).mean()
                print(f"   {b:<9} {100 * (Pb.mean() / kb.mean() - 1):6.0f} [{e[0]:.0f};{e[1]:.0f}]  "
                      f"m trung vị {m.median():.2f}, chọn mức nhỏ nhất {nho:.0f}%")
        print("   lợi trung bình theo m:")
        print(x.pivot_table(index="m_LA", columns="bp", values="loi").round(0).to_string())


def chi_luoi_cu() -> None:
    """Bảng của lưới cũ một mình, đủ cỡ tường 0,05–4 (trước đây là doc_tuong_nho.py)."""
    tep = tep_luoi_cu()
    d = pd.concat([pd.read_csv(f) for f in tep], ignore_index=True)
    print([f.name for f in tep])
    print(len(d), "dòng, trùng", d.duplicated(K).sum(), "| dòng mỗi m", d.groupby("m_LA").size().to_dict())
    d["loi"] = d.dc_excess + d.dc_farm_pnl
    assert d["loi"].notna().all()
    in_bang(d, chung_mau=True)


def main(ten_moi: str) -> None:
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
    in_bang(d, chung_mau=False)


if __name__ == "__main__":
    if sys.argv[1:] == ["--chi_luoi_cu"]:
        chi_luoi_cu()
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "tomtat_Fpwr_f001_cVgop.csv")

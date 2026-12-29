"""Cỡ tường kẻ tấn công tự chọn khi không phòng thủ (lưới --F_pwr --bp khong): mốc cho E3 và bảng chính.

Chọn m_LA có Δ trung bình lớn nhất trên seed 0-4, đo trên seed 5-9. Cách chạy, trong 04_clmm_simulator:
python -W ignore ket_qua/gd2/doc_co_tuong.py > ket_qua/gd2/doc_co_tuong.txt
"""
import sys

sys.path.insert(0, "ket_qua/gd2")
import doc_F_at as D

NEN = {"BSC (f001_sau045_that)": "ket_qua/gd2/tomtat_Fpwr_f001_sau045_that_cVgop_at.csv",
       "f001": "ket_qua/gd2/tomtat_F_f001_v5_cVgop_at.csv"}
TEN = {"adaptive": "thích nghi", "omniscient": "toàn tri"}
HL, KIEM = list(range(5)), list(range(5, 10))


def main() -> None:
    chon = {}
    for nen, f in NEN.items():
        x = D.doc([f])
        x = x[x.bp == "khong"]
        for vt, ten in TEN.items():
            y = x[x.victim_type == vt]
            t = D.chon_co(y, HL, KIEM)
            m1 = y[(y.m_LA == 1) & y.seed.isin(KIEM)].groupby("scenario_id")["lt"].mean()
            chon[nen, vt] = t.set_index("scenario_id").m_LA
            dem = "  ".join(f"{m:g}: {n}" for m, n in t.m_LA.value_counts().sort_index().items())
            print(f"{nen:24} {ten:10} | số kịch bản theo cỡ: {dem:44} | tổng Δ tự chọn {t['lt'].sum():8.0f}, "
                  f"cỡ 1 {m1.sum():8.0f}, gấp {t['lt'].sum() / m1.sum():.2f} lần | thiệt hại {t.loss.sum():8.0f}")
    print("\nCỡ tường theo kịch bản")
    cot = list(chon)
    print(f"{'kịch bản':10}" + "".join(f"{n[:4]} {TEN[v]:12}" for n, v in cot))
    for s in chon[cot[0]].index:
        print(f"{s:10}" + "".join(f"{chon[c].get(s, float('nan')):<17g}" for c in cot))


if __name__ == "__main__":
    main()

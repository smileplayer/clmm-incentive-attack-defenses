"""Khối tường cũ (quet_gd2 --tuong_cu): mức cắt Δ của PWR, PWR+D và PWR+D khi kẻ tấn công giấu tồn kho, theo kiểu nền và theo r.

Dùng: python ket_qua/gd2/doc_tuong_cu.py   (thư mục 04_clmm_simulator)"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from metrics.e2_tdsc import khoa_e2_cu
from metrics.gd2 import them_cot

VAO = "ket_qua/gd2/tomtat_tuong_cu_f001_sau045_that_s5_cVgop_at_2chieu_gx.csv"
TEN = {"pwr": "cutAdaptPwrOld", "pwrd": "cutAdaptPwrdOld", "pwrd_rua": "cutAdaptPwrdOldLaun"}


def bang(d: pd.DataFrame, B: int = 2000) -> pd.DataFrame:
    dong = []
    for nen, g in d.groupby("nen"):
        for r, x in [("mọi r", g), *g.groupby("r_tuong")]:
            k, goc = khoa_e2_cu(x, B=B), x[x.bp == "khong"]
            dong.append({"nen": nen, "r": r, "k = 1 − 1/r": "" if r == "mọi r" else round(1 - 1 / r, 2), "số kịch bản": x.scenario_id.nunique(),
                         **{b: f"{100 * k[t]:.0f} [{100 * k[t + 'Lo']:.0f}; {100 * k[t + 'Hi']:.0f}]" for b, t in TEN.items()},
                         "Δ TB khi không phòng thủ": round(goc.loi_tang_them.mean()), "sập trung vị %": round(-100 * goc.do_sap.median())})
    return pd.DataFrame(dong)


if __name__ == "__main__":
    d = them_cot(pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else VAO, low_memory=False))
    print(len(d), "lượt,", d.seed.nunique(), "seed. Mức cắt Δ, %, [khoảng 95%]")
    print(bang(d).to_string(index=False))

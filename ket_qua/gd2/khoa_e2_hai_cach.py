"""Khóa E2 của bài TDSC theo hai cách đặt tường trên bản đề xuất: cỡ tường cố định theo kịch bản (file --tdsc) và cỡ tường kẻ tấn
công tự chọn (các file --F, --F_pwr). Chỉ để so, không ghi vào bài.

Dùng: python ket_qua/gd2/khoa_e2_hai_cach.py   (thư mục 04_clmm_simulator)
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from metrics.e2_tdsc import khoa_e2, khoa_e2_chon
from metrics.gd2 import them_cot

D = "ket_qua/gd2/tomtat_{}_f001_sau045_that_s5_{}cVgop_at_2chieu_gx.csv"
VAO, CHON = D.format("tdsc", ""), [D.format("F", "v5_"), D.format("Fpwr", "")]
HANG = {"cap50": "Cfifty", "cap05": "Cfive", "delay168": "Dly", "warn40": "Wrn", "dyncap": "Dyn", "pwr": "Pwr", "pwrd": "Pwrd"}
COT = ("cutOmni", "cutAdapt", "ciLo", "ciHi", "lossCut", "lossTick", "rewSaved", "volLossAtt", "volLossNo", "volIndNo", "crash", "obsRet")

if __name__ == "__main__":
    hai = {"cỡ tường cố định": khoa_e2(them_cot(pd.read_csv(VAO, low_memory=False))), "kẻ tấn công tự chọn cỡ tường": khoa_e2_chon(CHON, VAO)}
    for ten, k in hai.items():
        print(f"\n== {ten} (%) ==")
        print((100 * pd.DataFrame({b: {c: k[c + t] for c in COT} for b, t in HANG.items()}).T).round(1).to_string())
        print("  ".join(f"{c} {k[c]:.3g}" for c in ("crashNone", "deltaMed", "deltaLo", "deltaHi", "deltaPos", "grossMed", "lossMed", "rewSavedPwrManuf") if c in k))

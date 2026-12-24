"""So từng cặp biện pháp trên lưới 30 kịch bản khi kẻ tấn công tự chọn cỡ tường, nạn nhân adaptive.
Cỡ tường chọn trên nửa số seed, đo trên nửa kia, rồi đổi vai hai nửa và lấy trung bình. Chênh "a − b" là điểm phần trăm mức cắt
của a trừ của b, tính trên tổng của lượt không phòng thủ; KTC 95% lấy mẫu lại theo kịch bản; "hơn" là số kịch bản a cắt nhiều hơn.

Dùng: python ket_qua/gd2/doc_F_cap_doi.py <file F> <file Fpwr> [--seeds n]   (n: chỉ dùng seed 0..n−1)
"""
import argparse
import warnings

import numpy as np
import pandas as pd
from doc_F_at import chon_co, doc

CAP = (("pwr", "cap05"), ("pwr", "tat_thuong"), ("cap05", "tat_thuong"), ("pwrd", "tat_thuong"), ("pwrd", "warn40"), ("cap05", "dyncap"),
       ("pwrd", "tat_w40"), ("pwrd15", "tat_w15"), ("tat_w40", "warn40"), ("tat_w40", "tat_thuong"), ("pwrd15", "tat_thuong"))


def cheo(x: pd.DataFrame) -> pd.DataFrame:
    s = sorted(x.seed.unique())
    if len(s) < 2:
        raise ValueError("cần từ 2 seed để chọn và đo riêng")
    a, b = s[:len(s) // 2], s[len(s) // 2:]
    t1, t2 = (chon_co(x, c, d).set_index(["scenario_id", "bp"])[["lt", "loss"]] for c, d in ((a, b), (b, a)))
    return (t1 + t2) / 2


def chenh(r: pd.DataFrame, a: str, b: str, cot: str) -> dict:
    P = r[cot].unstack("bp")
    if P[[a, b, "khong"]].isna().any().any():
        raise ValueError(f"{a} − {b}: thiếu kịch bản")
    e, k = (P[b] - P[a]).to_numpy(), P["khong"].to_numpy()
    W = np.random.default_rng(1).multinomial(len(k), np.ones(len(k)) / len(k), 4000)
    lo, hi = np.percentile(100 * (W @ e) / (W @ k), [2.5, 97.5])
    return {"chenh": 100 * e.sum() / k.sum(), "lo": lo, "hi": hi, "hon": int((e > 0).sum()), "n": len(k)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tep", nargs="+")
    ap.add_argument("--seeds", type=int, default=None)
    o = ap.parse_args()
    warnings.filterwarnings("ignore", category=pd.errors.PerformanceWarning)
    d = doc(o.tep)
    d = d[(d.victim_type == "adaptive") & (d.seed < (o.seeds or np.inf))]
    r = cheo(d)
    print(f"{len(d)} dòng, {d.scenario_id.nunique()} kịch bản, {d.seed.nunique()} seed")
    for cot, ten in (("lt", "lợi tấn công"), ("loss", "thiệt hại nạn nhân")):
        P = r[cot].unstack("bp")
        print(f"\n{ten}: không phòng thủ {P.khong.mean():.0f}; mức cắt " +
              ", ".join(f"{b} {100 * (1 - P[b].sum() / P.khong.sum()):.0f}" for b in P if b != "khong"))
        for a, b in CAP:
            if {a, b} <= set(P):
                c = chenh(r, a, b, cot)
                print(f"  {a} − {b}: {c['chenh']:+.1f} [{c['lo']:.1f}; {c['hi']:.1f}], hơn ở {c['hon']}/{c['n']}")


if __name__ == "__main__":
    main()

"""So sánh kết quả quét giữa engine số thực (Pool) và số nguyên (PoolInt) theo từng vụ × biện pháp × nạn nhân × seed.

Chạy (thư mục 04_clmm_simulator):
  PYTHONIOENCODING=utf-8 python -m scenarios.so_sanh_engine ket_qua/engine_int/quet_float.csv ket_qua/engine_int/quet_int.csv
Ghi ket_qua/engine_int/so_sanh_tung_dong.csv (chênh lệch tương đối từng dòng, cột chính) và so_sanh_theo_cot.csv
(trung vị, p95, max chênh lệch tương đối cho mọi cột số).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

KHOA = ["scenario_id", "bp", "victim_type", "seed"]
CHINH = ["dc_excess", "victim_loss_full", "subsidy_total", "subsidy_paid", "LV_chia_LA", "do_sap", "vol_tong",
         "vol_farmer", "phi_tuong", "von_tuong"]


SAN_TUONG_DOI = 1e-3


def lech_tuong_doi(a: pd.Series, b: pd.Series, san: float = 1e-9) -> pd.Series:
    """|a − b| / max(|a|, |b|, san): hai số đều ≈ 0 thì chênh lệch tương đối ≈ 0 thay vì ~100 %."""
    return (a - b).abs() / np.maximum(np.maximum(a.abs(), b.abs()), san)


def so_sanh(f_float: Path, f_int: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    a, b = pd.read_csv(f_float), pd.read_csv(f_int)
    for d in (a, b):
        d["seed"] = d["seed"].astype(str)
    g = a.merge(b, on=KHOA, suffixes=("_f", "_i"))
    cot = [c for c in a.columns if c not in KHOA and c in b.columns
           and pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(b[c])]
    tung = g[KHOA].copy()
    bang = []
    for c in cot:
        x, y = g[f"{c}_f"].astype(float), g[f"{c}_i"].astype(float)
        nan_khac = int((x.isna() != y.isna()).sum())
        quy_mo = float(x.abs().median())
        r = lech_tuong_doi(x.fillna(0.0), y.fillna(0.0), max(1e-9, SAN_TUONG_DOI * quy_mo))
        if c in CHINH:
            tung[f"{c}_float"], tung[f"{c}_int"], tung[f"lech_{c}"] = x, y, r
        tuyet_doi = (x.fillna(0.0) - y.fillna(0.0)).abs()
        bang.append(dict(cot=c, n=len(r), trung_vi=r.median(), p95=r.quantile(0.95), max=r.max(),
                         max_tuyet_doi=tuyet_doi.max(), quy_mo=quy_mo,
                         so_dong_lech_1e6=int((r > 1e-6).sum()), so_dong_lech_1e3=int((r > 1e-3).sum()),
                         nan_khac=nan_khac))
    return tung, pd.DataFrame(bang).sort_values("max", ascending=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("f_float")
    ap.add_argument("f_int")
    ap.add_argument("--out", default="ket_qua/engine_int")
    a = ap.parse_args()
    tung, theo_cot = so_sanh(Path(a.f_float), Path(a.f_int))
    out = Path(a.out)
    tung.to_csv(out / "so_sanh_tung_dong.csv", index=False)
    theo_cot.to_csv(out / "so_sanh_theo_cot.csv", index=False)
    pd.set_option("display.width", 250)
    print(f"{len(tung)} dòng khớp khóa")
    print(theo_cot[theo_cot.cot.isin(CHINH)].to_string(index=False))
    print("\n15 cột lệch nhất:")
    print(theo_cot.head(15).to_string(index=False))

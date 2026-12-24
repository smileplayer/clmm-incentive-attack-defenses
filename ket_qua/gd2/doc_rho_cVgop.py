"""E1: kiểm Định lý 1 với c_V gộp theo hai cách.

1. Khớp một ρ* chung cho 30 kịch bản (metrics/frontier.py, đúng cách của experiment_guide).
2. Không khớp tham số: ρ* của kịch bản i = c_V·L_A/(f·V) = k. Bản trước 22/12 đọc ngược từ L_V đo được,
   ρ* = (1 + L_V/L_A)^−2; vẫn in ra để so.
Phần cuối so mức cắt L_V của từng biện pháp ở lưới E2 với dự báo của cách 2. Dùng: python ket_qua/gd2/doc_rho_cVgop.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parents[1]))
from metrics.frontier import diem_tu_bang, khoa_frontier, ret_ly_thuyet, rho_sao_kich_ban


def r2_mae(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    return round(1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum(), 3), round(np.abs(y - p).mean(), 3)


for ten in ("f001_cVgop", "f001_sau045_that_cVgop", "f001_sau045_that", "f001_sau045_that_s5_cVgop_at_2chieu_gx"):
    b = pd.read_csv(D / f"quet_rho_{ten}.csv", low_memory=False)
    d = diem_tu_bang(b)
    d["lam"] = d.scenario_id.map(b[b.rho_muc == 1].groupby("scenario_id").LV_chia_LA.mean())
    khong_nn = sorted(d.scenario_id[d.lam == 0].unique())
    if khong_nn:
        print(f"\n{ten}: bỏ {khong_nn}, không có nạn nhân nào nạp khi chưa cắt thưởng nên không có mức giữ lại")
        d = d[d.lam > 0].copy()
    d["rs"] = d.scenario_id.map(rho_sao_kich_ban(b))
    d["p"] = [ret_ly_thuyet(r, s) for r, s in zip(d.rho_obs, d.rs)]
    p_cu = [ret_ly_thuyet(r, s) for r, s in zip(d.rho_obs, (1 + d.lam) ** -2)]
    k = khoa_frontier(d)
    mae = (d.p - d.ret).abs().groupby(d.scenario_id).mean()
    lon = d.lam >= 0.1
    print(f"\n{ten}: {len(b)} dòng, {d.scenario_id.nunique()} kịch bản, L_V/L_A gốc trung vị {d.groupby('scenario_id').lam.first().median():.3f}")
    print("  một ρ* chung:", {x: round(v, 3) for x, v in k.items()})
    print("  ρ* riêng từng kịch bản: nhỏ nhất, trung vị, lớn nhất", d.groupby("scenario_id").rs.first().quantile([0, .5, 1]).round(3).tolist())
    print("  không khớp tham số: R², MAE", r2_mae(d.ret, d.p), f"kịch bản MAE < 0,1: {int((mae < .1).sum())}", "| ρ* đọc ngược từ L_V (bản cũ):", r2_mae(d.ret, p_cu))
    print(f"  chỉ kịch bản L_V/L_A ≥ 0,1 ({d[lon].scenario_id.nunique()}):", r2_mae(d.ret[lon], d.p[lon]))
    duoi = d.rho_obs <= d.rs
    print(f"  điểm dưới ngưỡng: {int(duoi.sum())}, L_V/L_A lớn nhất còn lại {(d.lam * d.ret)[duoi].max():.4f}")

for ten in ("f001_v2_cVgop", "f001_sau045_that_cVgop", "f001_sau045_that_s5_cVgop_at_2chieu_gx"):
    d = pd.read_csv(D / f"tomtat_tdsc_{ten}.csv", low_memory=False)
    d = d[(d.victim_type == "adaptive") & d.LV_chia_LA.notna()]
    rs = rho_sao_kich_ban(d)
    g = d.groupby(["scenario_id", "bp"])[["phi_tuong", "LV_chia_LA"]].mean()
    k = g.xs("khong", level="bp")
    print(f"\nlưới E2 {ten}: mức cắt L_V (%) đo được và dự báo không khớp tham số")
    for bp in [x for x in ("cap50", "cap05", "delay168", "dyncap", "pwr", "pwrd", "warn40") if x in set(d.bp)]:
        x = g.xs(bp, level="bp").reindex(k.index)
        rho = x.phi_tuong / k.phi_tuong
        p = np.array([ret_ly_thuyet(r, s) for r, s in zip(rho, rs.reindex(k.index))])
        tong = k.LV_chia_LA.sum()
        print(f"  {bp:9s} ρ trung vị {rho.median():.2f}  đo {100 * (1 - x.LV_chia_LA.sum() / tong):6.1f}  dự báo {100 * (1 - (p * k.LV_chia_LA).sum() / tong):6.1f}")

"""RQ1 của bài TDSC (Fig. 3, Sec. 7.1): khớp Theorem 1(c), Eq. (3), với lượt quét ρ của `scenarios/quet_rho.py`.

- Điểm (một mỗi kịch bản × mức co trần): ρ quan sát = trung bình phí tick tường (`phi_tuong`) có trần / không trần;
  phần nạn nhân giữ lại = trung bình `LV_chia_LA` có trần / không trần; ghép theo seed (experiment_guide E1 bước 5).
- Eq. (3): ret(ρ) = (√ρ − √ρ*)/(1 − √ρ*) nếu ρ > ρ*, ngược lại 0.
- ρ* chung: bình phương tối thiểu trên mọi điểm của 30 kịch bản (bước 6); frontR2 = 1 − SSE/SST, frontMAE = trung bình
  |sai số|, frontInScen = số kịch bản có MAE riêng < 0,1.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from metrics.e2_tdsc import commit_sach, ghi_jsonl

NGUONG_MAE = 0.1
MUC_GOC = 1.0


def ret_ly_thuyet(rho, rs):
    rho = np.asarray(rho, dtype=float)
    s = float(np.sqrt(rs))
    out = np.where(rho > rs, (np.sqrt(np.clip(rho, 0.0, None)) - s) / (1.0 - s), 0.0)
    return float(out) if out.ndim == 0 else out


def fit_rho_sao(rho, ret, tren=0.99):
    """ρ* trong [0, tren] cực tiểu tổng bình phương sai số; lưới 0,001 rồi thu hẹp quanh điểm tốt nhất."""
    rho, ret = np.asarray(rho, float), np.asarray(ret, float)
    sse = lambda rs: float(np.sum((ret_ly_thuyet(rho, rs) - ret) ** 2))
    lo, hi, buoc = 0.0, tren, 0.001
    for _ in range(4):
        luoi = np.arange(lo, hi + buoc / 2, buoc)
        tot = float(luoi[int(np.argmin([sse(x) for x in luoi]))])
        lo, hi, buoc = max(0.0, tot - buoc), min(tren, tot + buoc), buoc / 20
    return tot


def diem_tu_bang(bang: pd.DataFrame) -> pd.DataFrame:
    goc = bang[bang.rho_muc == MUC_GOC].set_index(["scenario_id", "seed"])
    rows = []
    for (sid, muc), g in bang[bang.rho_muc != MUC_GOC].groupby(["scenario_id", "rho_muc"]):
        g = g.set_index(["scenario_id", "seed"])
        chung = g.index.intersection(goc.index)
        if len(chung) == 0:
            continue
        a, b = g.loc[chung], goc.loc[chung]
        rows.append(dict(scenario_id=sid, rho_muc=muc, n_seed=len(chung),
                         rho_obs=a.phi_tuong.mean() / b.phi_tuong.mean(),
                         ret=a.LV_chia_LA.mean() / b.LV_chia_LA.mean()))
    return pd.DataFrame(rows)


def rho_sao_kich_ban(bang: pd.DataFrame) -> pd.Series:
    """ρ* riêng của từng kịch bản, không khớp tham số: ρ* = c_V·L_A/(f·V) = k. Không đọc ngược từ L_V đo được, vì nạn
    nhân nạp lệch lý thuyết (L_V/L_A = 1/√k − 1) sẽ kéo ρ* lệch theo."""
    k = bang.groupby("scenario_id")["k"].agg(["first", "nunique"])
    if (k["nunique"] != 1).any():
        raise ValueError(f"kịch bản có hơn một k: {list(k.index[k['nunique'] != 1])}")
    return k["first"]


def khoa_frontier(diem: pd.DataFrame) -> dict:
    rs = fit_rho_sao(diem.rho_obs, diem.ret)
    sai = ret_ly_thuyet(diem.rho_obs.to_numpy(), rs) - diem.ret.to_numpy()
    sst = float(np.sum((diem.ret - diem.ret.mean()) ** 2))
    mae_kb = pd.Series(np.abs(sai)).groupby(diem.scenario_id.to_numpy()).mean()
    return {"rhoStarFit": rs, "frontR2": 1.0 - float(np.sum(sai ** 2)) / sst if sst > 0 else float("nan"),
            "frontMAE": float(np.mean(np.abs(sai))), "frontInScen": int((mae_kb < NGUONG_MAE).sum())}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Khớp Eq. (3) trên bảng quét ρ; --ra ghi JSONL (exp E1) cho kit95 ingest")
    ap.add_argument("bang", help="CSV của scenarios/quet_rho.py")
    ap.add_argument("--diem", help="ghi điểm (CSV) cho Fig. 3")
    ap.add_argument("--ra", help="vd ../07_paper/journal/results/E1/e1_frontier.jsonl")
    ap.add_argument("--machine", help="bắt buộc khi có --ra")
    a = ap.parse_args(argv)
    commit = commit_sach(Path(__file__).resolve().parents[1]) if a.ra else None
    bang = pd.read_csv(a.bang)
    d = diem_tu_bang(bang)
    if a.diem:
        d.to_csv(a.diem, index=False)
    k = khoa_frontier(d)
    print(json.dumps(k, ensure_ascii=False, indent=1))
    if a.ra:
        note = (f"{d.scenario_id.nunique()} scen x {bang.seed.nunique()} seeds, cap sweep rho in "
                f"{sorted(d.rho_muc.unique().tolist())}, least squares Eq. (3)")
        ghi_jsonl(k, a.ra, commit=commit, machine=a.machine, note=note, exp="E1")


if __name__ == "__main__":
    main()

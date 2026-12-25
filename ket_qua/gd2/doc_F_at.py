"""Kẻ tấn công chọn cỡ tường: mức cắt lợi tăng thêm (lt = dc_excess + dc_farm_pnl) và mức cắt thiệt hại nạn nhân
(victim_loss_full), cùng cỡ tường mà kẻ tấn công chọn theo lt. Cỡ tường chọn trên seed 0-4, đo trên seed 5-9; lưới chỉ có một
seed thì chọn và đo trên cùng seed (in cảnh báo). KTC 95% bootstrap theo kịch bản. Dòng "cố định" là m = 1.

Dùng: python ket_qua/gd2/doc_F_at.py <file F> <file Fpwr> [thêm file ...]   (dòng trùng khóa giữ dòng đầu)
"""
import sys

import numpy as np
import pandas as pd

K = ["scenario_id", "m_LA", "bp", "victim_type", "seed"]


def doc(tep: list[str]) -> pd.DataFrame:
    d = pd.concat([pd.read_csv(f) for f in tep], ignore_index=True)
    d = d[d.m_LA <= 1].drop_duplicates(K, keep="first")
    return d.assign(lt=d.dc_excess + d.dc_farm_pnl - (d.chi_tu_quay.fillna(0.0) if "chi_tu_quay" in d else 0.0), loss=d.victim_loss_full.fillna(0.0))


def chon_co(x: pd.DataFrame, chon: list[int], do: list[int]) -> pd.DataFrame:
    tb = x[x.seed.isin(chon)].groupby(["scenario_id", "bp", "m_LA"]).lt.mean()
    m = tb.groupby(["scenario_id", "bp"]).idxmax().to_list()
    return x[x.seed.isin(do)].groupby(["scenario_id", "bp", "m_LA"])[["lt", "loss"]].mean().loc[m].reset_index()


def cat(t: pd.DataFrame, cot: str, rng: np.random.Generator) -> dict:
    P = t.pivot(index="scenario_id", columns="bp", values=cot)
    ra = {}
    for b in P.columns.drop("khong"):
        x, k = P[b].to_numpy(), P.khong.to_numpy()
        if np.isnan(x).any() or np.isnan(k).any():
            raise ValueError(f"{b}: thiếu kịch bản")
        W = rng.multinomial(len(x), np.ones(len(x)) / len(x), 4000)
        lo, hi = np.percentile(100 * (1 - W @ x / (W @ k)), [2.5, 97.5])
        ra[b] = (100 * (1 - x.sum() / k.sum()), lo, hi)
    return ra


def main(tep: list[str]) -> None:
    d = doc(tep)
    seed = sorted(d.seed.unique())
    chon, do = (seed[:len(seed) // 2], seed[len(seed) // 2:]) if len(seed) > 1 else (seed, seed)
    print(f"{len(d)} dòng, {d.scenario_id.nunique()} kịch bản, m {sorted(d.m_LA.unique().tolist())}, seed chọn {[int(s) for s in chon]}, đo {[int(s) for s in do]}")
    if len(seed) == 1:
        print("CẢNH BÁO: một seed, chọn và đo trên cùng seed")
    for vt, x in d.groupby("victim_type"):
        n0 = x[(x.bp == "khong") & (x.LV_chia_LA > 1e-6)]
        print(f"\n{vt}: lượt không phòng thủ có nạn nhân mà thiệt hại 0: {int((n0.loss <= 0).sum())}/{len(n0)}")
        t, c = chon_co(x, chon, do), x[(x.m_LA == 1) & x.seed.isin(do)].groupby(["scenario_id", "bp"])[["lt", "loss"]].mean().reset_index()
        k = t[t.bp == "khong"]
        print("cỡ tường chọn khi không phòng thủ:", k.m_LA.value_counts().sort_index().to_dict(), f"lt {k['lt'].mean():.0f} thiệt hại {k.loss.mean():.0f}")
        rng = np.random.default_rng(0)
        bang = {(ten, cot): cat(y, cot, rng) for ten, y in (("cố định", c), ("tự chọn", t)) for cot in ("lt", "loss")}
        f = pd.DataFrame({k: {b: f"{v[0]:.0f} [{v[1]:.0f}; {v[2]:.0f}]" for b, v in r.items()} for k, r in bang.items()})
        print(f.to_string())


if __name__ == "__main__":
    main(sys.argv[1:])

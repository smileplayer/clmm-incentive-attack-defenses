"""So từng cặp biện pháp, bỏ từng vụ thật và mức cắt ở từng vụ, trên các lưới của scenarios/quet_tn_that.py. Cách chọn cỡ tường
và khoảng tin cậy lấy từ doc_tn_that.py. Nhiều file thì ghép lại trước khi đọc (mỗi kiểu có thể nằm ở hai file).

Dùng: python ket_qua/gd2/doc_tn_bo_vu.py <file csv> [<file csv> ...]
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

_spec = importlib.util.spec_from_file_location("doc_tn_that", Path(__file__).with_name("doc_tn_that.py"))
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)

CAP = (("pwrd", "tat_thuong"), ("warn40", "tat_thuong"), ("tat_w40", "tat_thuong"), ("tat_w40", "pwrd"), ("pwr", "cap05"),
       ("pwr", "cap50"), ("tat_thuong", "cap05"))


def doc(tep: list) -> pd.DataFrame:
    d = pd.concat([pd.read_csv(f) for f in tep], ignore_index=True)
    d = d.drop_duplicates(["kieu_tn", "scenario_id", "bp", "m_LA", "seed"])
    return d.assign(lt=d.dc_excess_chay + d.dc_farm_pnl, loss=d.loss_sau_xa.fillna(0.0))


def cat_vu(G: pd.DataFrame) -> pd.Series:
    """% cắt Δ tổng của mỗi biện pháp trên các vụ trong G (dòng: vụ, cột: biện pháp)."""
    return 100 * (1 - G.drop(columns="khong").sum() / G.khong.sum())


def main(tep: list) -> None:
    d = doc(tep)
    seed = sorted(int(s) for s in d.seed.unique())
    chon, do = seed[:len(seed) // 2], seed[len(seed) // 2:]
    print(f"{len(d)} dòng, seed chọn {chon}, đo {do}")
    for kieu, x in d.groupby("kieu_tn", sort=False):
        t = D.F.chon_co(x, chon, do)
        t = t.assign(vu_goc=t.scenario_id.map(x.drop_duplicates("scenario_id").set_index("scenario_id").vu_goc))
        G = t.pivot_table(index="vu_goc", columns="bp", values="lt", aggfunc="sum")
        print(f"\n== {kieu} ==")
        for a, b in CAP:
            if {a, b} <= set(G):
                v = D.hieu_cat(t, "lt", a, b, np.random.default_rng(0))
                print(f"{a} trừ {b}: {v[0]:.0f} [{v[1]:.0f}; {v[2]:.0f}] điểm %")
        print("% cắt Δ khi bỏ từng vụ")
        print(pd.DataFrame({f"bỏ {v}": cat_vu(G.drop(v)) for v in G.index}).round(0).astype(int).to_string())
        print("% cắt Δ ở từng vụ")
        print(pd.DataFrame({v: cat_vu(G.loc[[v]]) for v in G.index}).round(0).astype(int).to_string())


if __name__ == "__main__":
    main(sys.argv[1:])

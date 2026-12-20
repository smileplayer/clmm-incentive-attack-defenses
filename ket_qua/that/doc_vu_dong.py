"""Đọc lưới 8 vụ chạy với --dong_sau: thiệt hại mô phỏng so với số USD của Lu, và mức cắt của từng biện pháp.
Chạy: python ket_qua/that/doc_vu_dong.py [file.csv]"""
import os, sys, warnings
from pathlib import Path
import pandas as pd
warnings.filterwarnings("ignore"); G = Path(__file__).parents[2]; sys.path.insert(0, str(G)); os.chdir(G)
from metrics.quy_mo_vu import bang, doc_thiet_hai_that, spearman
f = sys.argv[1] if len(sys.argv) > 1 else "ket_qua/that/kich_ban_vu_min_swap_cVgop_lu_dong.csv"
d = pd.read_csv(f); ts = pd.read_csv("ket_qua/that/tham_so_vu_swap.csv"); that = doc_thiet_hai_that(); d["lt"] = d.dc_excess + d.dc_farm_pnl
print(f, len(d), "lượt,", d.seed.nunique(), "seed")
for cot in ("loss_tu_lenh_sap", "loss_hai_gio"):
    b = bang(d.assign(victim_loss_full=d[cot]), that, ts); print(f"\n== {cot} (không phòng thủ), USD")
    P = b.pivot_table(index="vu", columns="victim_type", values="thiet_hai_sim_usd"); P["that"] = b.groupby("vu").thiet_hai_that_usd.first(); P["chinh_xac"] = b.groupby("vu").chinh_xac.first(); P["n_victim"] = b.groupby("vu").n_victim.first()
    for v in ("omniscient", "adaptive"): P[f"{v[:4]}/that"] = P[v] / P.that
    print(P.round(2).to_string()); print("tương quan hạng:", {v: round(spearman(P[v], P.that), 2) for v in ("omniscient", "adaptive")}, "| tỉ số trung vị:", {v: round(P[f"{v[:4]}/that"].median(), 2) for v in ("omniscient", "adaptive")})
print("\n== Mức cắt, trung vị từng vụ, %")
for vt, x in d.groupby("victim_type"):
    for c in ("lt", "loss_tu_lenh_sap"):
        P = x.pivot_table(index="scenario_id", columns="bp", values=c, aggfunc="mean"); q = 100 * (P.div(P.khong, axis=0) - 1)
        print(vt[:4], c, q.drop(columns="khong").median().round(0).to_dict())

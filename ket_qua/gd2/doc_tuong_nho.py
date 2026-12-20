"""Kẻ tấn công chọn cỡ tường: nối lưới m = 0,25–4 (_h1) với m = 0,05; 0,1; 0,15. Lợi tăng thêm lt = dc_excess + dc_farm_pnl.
Mức cắt = lợi ở cỡ tường lợi nhất khi có biện pháp / lợi ở cỡ tường lợi nhất khi không có - 1, %. KTC 95%: bootstrap theo kịch bản.
Cỡ tường chọn trên seed 0–4, lợi tính trên seed 5–9, để mức tốt nhất không bị thổi lên do chọn theo may rủi."""
from pathlib import Path
import numpy as np, pandas as pd
D = Path(__file__).parent; rng = np.random.default_rng(0); G = "tomtat_F_f001_v5_cVgop"
tep = [D / f"{G}_h1.csv"] + sorted(D.glob(f"{G}_m0.*.csv")); d = pd.concat([pd.read_csv(f) for f in tep], ignore_index=True)
print([f.name for f in tep]); K = ["scenario_id", "m_LA", "bp", "victim_type", "seed"]; print(len(d), "dòng, trùng", d.duplicated(K).sum(), "| dòng mỗi m", d.groupby("m_LA").size().to_dict())
d["loi"] = d.dc_excess + d.dc_farm_pnl; assert d["loi"].notna().all()
def tot(x, tu=0.0):
    x = x[x.m_LA >= tu]; a = x[x.seed < 5].groupby(["scenario_id", "bp", "m_LA"]).loi.mean(); i = a.groupby(["scenario_id", "bp"]).idxmax()
    b = x[x.seed >= 5].groupby(["scenario_id", "bp", "m_LA"]).loi.mean(); return b.loc[i.to_list()].reset_index()
for vt, x in d.groupby("victim_type"):
    for ten, tu in (("cỡ tường từ 0,25", 0.25), ("cỡ tường từ 0,05", 0.0)):
        t = tot(x, tu); P = t.pivot(index="scenario_id", columns="bp", values="loi"); k = P.khong.to_numpy(); W = rng.multinomial(len(P), np.ones(len(P)) / len(P), 4000); print(f"\n{vt}, {ten}: nền {k.mean():.0f}, {len(P)} kịch bản")
        for b in P.columns.drop("khong"):
            e = np.percentile(100 * ((W @ P[b].to_numpy()) / (W @ k) - 1), [2.5, 97.5]); m = t[t.bp == b].m_LA
            print(f"   {b:<9} {100 * (P[b].mean() / k.mean() - 1):6.0f} [{e[0]:.0f};{e[1]:.0f}]  m trung vị {m.median():.2f}, chọn mức nhỏ nhất {100 * (m == x[x.m_LA >= tu].m_LA.min()).mean():.0f}%")
    print("   lợi trung bình theo m:"); print(x.pivot_table(index="m_LA", columns="bp", values="loi").round(0).to_string())

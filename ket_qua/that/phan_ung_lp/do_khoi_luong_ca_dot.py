"""Khối lượng từng giờ của 8 bể trong cả đợt giữ tường, từ subgraph công khai của PancakeSwap (poolHourDatas, không cần khóa), và tỉ số giữa mức trung
bình mỗi ngày của cả đợt với ngày cuối, chỉ đếm giờ mà giá cuối giờ nằm ở tick tường.

Dùng: python ket_qua/that/phan_ung_lp/do_khoi_luong_ca_dot.py   (thư mục 04_clmm_simulator). Có sẵn khoi_luong_gio.csv thì chỉ tính lại khoi_luong_ca_dot.csv;
xóa file đó thì tải lại (cần dữ liệu ngoài repo để biết giờ rút của từng vụ)."""
import importlib.util
import json
import sys
import time
import urllib.request
from pathlib import Path
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parents[2]))
import pandas as pd
from scenarios.quet_vu_that import vu_con_tuong
sp = importlib.util.spec_from_file_location("rp", D.parent / "wall_an_theo/rut_phan_phoi.py"); rp = importlib.util.module_from_spec(sp); sp.loader.exec_module(rp)
U = "https://thegraph.pancakeswap.com/exchange-v3-bsc"; RA = D / "khoi_luong_gio.csv"
def hoi(q):
    for lan in range(5):
        try:
            r = urllib.request.Request(U, data=json.dumps({"query": q}).encode(), headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            x = json.load(urllib.request.urlopen(r, timeout=60))
            if "data" in x: return x["data"]
            loi = x
        except Exception as e: loi = e
        time.sleep(3 * (lan + 1))
    raise RuntimeError(str(loi)[:300])
if not RA.exists():
    con = {v["vu"]: v for v in vu_con_tuong("_v2")}; m = pd.read_csv(D / "manh_tuong.csv").drop_duplicates("vu").set_index("vu"); ds = []
    for V in rp.doc_vu():
        if V["vu"] not in con: continue
        t1 = int(m.t_rut[V["vu"]]); t0 = t1 - int(con[V["vu"]]["giu"] * 3600); a = t0 - 3600
        while True:
            h = hoi('{poolHourDatas(first:1000,orderBy:periodStartUnix,where:{pool:"%s",periodStartUnix_gt:%d,periodStartUnix_lt:%d}){periodStartUnix tick volumeUSD feesUSD liquidity volumeToken0 volumeToken1}}' % (V["pool"].lower(), a, t1))["poolHourDatas"]
            ds += [dict(vu=V["vu"], tl=V["tl"], t_rut=t1, giu=con[V["vu"]]["giu"], **x) for x in h]
            if len(h) < 1000: break
            a = int(h[-1]["periodStartUnix"]); time.sleep(1)
        time.sleep(1)
    pd.DataFrame(ds).to_csv(RA, index=False)
d = pd.read_csv(RA)
o = d[d.tick == d.tl]
cuoi = o[(o.t_rut - o.periodStartUnix) / 3600 <= 24].groupby("vu").volumeUSD.sum()
g = o.groupby("vu")
kq = pd.DataFrame({"gio_giu": g.giu.first(), "ngay_cuoi_trieu_usd": cuoi / 1e6, "trung_binh_ngay_trieu_usd": g.volumeUSD.sum() / g.giu.first() * 24 / 1e6})
kq["ca_dot_chia_ngay_cuoi"] = kq.trung_binh_ngay_trieu_usd / kq.ngay_cuoi_trieu_usd
kq.round(4).to_csv(D / "khoi_luong_ca_dot.csv")
print(kq.round(2).to_string())

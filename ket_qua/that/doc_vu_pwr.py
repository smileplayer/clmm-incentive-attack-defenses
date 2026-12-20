"""E7, 8 vụ thật có thêm PWR, PWR+D: phần thiệt hại (loss_tu_lenh_sap) và lợi tăng thêm (dc_excess + dc_farm_pnl) bị cắt theo
từng vụ, xếp theo số giờ tường đứng. Cột pwrd1d của thiệt hại KHÔNG dùng được: nạn nhân vào ra mỗi giờ vì lệnh mint của
chính họ kích báo động, và victim_loss tính mọi token đã rút theo giá sau sập; lợi tăng thêm của pwrd1d không bị lỗi này. Dùng: python doc_vu_pwr.py [tên file csv, nêu được nhiều file để nối]"""
import sys
from pathlib import Path

import pandas as pd

D = Path(__file__).parent
f = [D / x for x in (sys.argv[1:] or ["kich_ban_vu_swap_cVgop_lu_dong_pwr.csv"])]
d = pd.concat([pd.read_csv(x, low_memory=False) for x in f], ignore_index=True)
d["lt"] = d.dc_excess + d.dc_farm_pnl
gio = pd.read_csv(D / "tham_so_vu_swap.csv").set_index("vu_id").gio_giu
BP = [b for b in ("cap50", "cap05", "delay168", "dyncap", "warn40", "pwr", "pwr336", "pwr504", "pwrd", "pwrd336", "pwrd504", "pwrd1d") if b in set(d.bp)]
print([x.name for x in f], len(d), "dòng, trùng khóa", int(d.duplicated(["scenario_id", "bp", "victim_type", "seed"]).sum()))
pd.set_option("display.width", 220, "display.max_columns", 30)
for cot, ten in (("loss_tu_lenh_sap", "thiệt hại nạn nhân"), ("lt", "lợi tăng thêm")):
    for vt in ("adaptive", "omniscient"):
        g = d[d.victim_type == vt].groupby(["scenario_id", "bp"])[cot].mean().unstack()
        b = (100 * (1 - g[BP].div(g["khong"], axis=0))).round(0)
        b.insert(0, "khong", g["khong"].round(1))
        b.insert(0, "gio_giu", gio.reindex([i.removeprefix("VU_") for i in b.index]).round(0).values)
        b = b.sort_values("gio_giu")
        tre, gia = b.gio_giu <= 168, b.gio_giu > 168
        print(f"\n{ten}, {vt}: % bị cắt so với không phòng thủ (cột khong: mức gốc, token1)")
        print(b.to_string())
        for n, m in (("tường ≤ 168 giờ", tre), ("tường > 168 giờ", gia), ("cả 8 vụ", tre | gia)):
            t = g.loc[b.index[m]].sum()
            print(f"  {n}, gộp tổng:", {x: round(100 * (1 - t[x] / t["khong"])) for x in BP}, "| trung vị vụ:", b[m][BP].median().round(0).astype(int).to_dict())

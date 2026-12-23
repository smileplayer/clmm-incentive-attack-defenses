"""E7, 8 vụ thật có thêm PWR, PWR+D: phần thiệt hại và lợi tăng thêm bị cắt theo từng vụ, xếp theo số giờ tường đứng. File chạy với
--tuong_that có lượt đối chứng không nạn nhân: lợi tăng thêm = dc_excess_chay + dc_farm_pnl (dc_excess phát lại, sai khi xả trễ), thiệt hại
tính theo từng lô (`thiet_hai_theo_lo`). Mỗi vụ một phiếu, không gộp theo USD (cách quy ra USD chưa chốt). Ở vụ 22 giá thật hồi lại gần hết trong một giờ nên hai cách định giá phần kẹt khác nhau nhiều."""
import sys
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parents[1]))
from metrics.quy_mo_vu import cat_gop_usd, he_so_usd, kiem_du_luot, tham_so_tuong_that, ti_trong_usd

f = [D / x for x in (sys.argv[1:] or ["kich_ban_vu_swap_cVgop_lu_dong_pwr.csv"])]
d = pd.concat([pd.read_csv(x, low_memory=False) for x in f], ignore_index=True)
chay_that = "dc_excess_chay" in d
d["lt"] = d["dc_excess_chay" if chay_that else "dc_excess"] + d.dc_farm_pnl
THIET_HAI = [("loss_theo_lo_1h", "thiệt hại nạn nhân (từng lô, phần kẹt theo giá trung bình một giờ từ lệnh sập)"),
             ("loss_theo_lo", "thiệt hại nạn nhân (từng lô, phần kẹt theo giá ngay sau xả)"),
             ("loss_tu_lenh_sap", "thiệt hại nạn nhân (công thức gộp của Lu, giá trung bình một giờ)")] if chay_that \
    else [("loss_tu_lenh_sap", "thiệt hại nạn nhân")]
if chay_that:
    d[[c for c, _ in THIET_HAI]] = d[[c for c, _ in THIET_HAI]].fillna(0.0)
kiem_du_luot(d, [*(c for c, _ in THIET_HAI), "lt"])
ts = pd.read_csv(D / "tham_so_vu_swap.csv")
if "tuong_that" in d:
    if not d.tuong_that.notna().all() or d.tuong_that.astype(int).nunique() > 1:
        raise ValueError("trộn file có và không có tuong_that: hai đơn vị L_A khác nhau")
    if d.tuong_that.astype(int).iloc[0]:
        if "moc_ben" in d and not d.moc_ben.notna().all():
            raise ValueError("trộn file có và không có moc_ben: hai bản số đo lúc rút khác nhau")
        ts = tham_so_tuong_that(ts, "moc_ben" in d)
gio, he_so = ts.set_index("vu_id").gio_giu, he_so_usd(ts).add_prefix("VU_")
BP = [b for b in ("cap50", "cap05", "delay168", "dyncap", "warn40", "pwr", "pwr336", "pwr504", "pwrd", "pwrd336", "pwrd504", "pwrd1d", "tat_thuong") if b in set(d.bp)]
print([x.name for x in f], len(d), "dòng, trùng khóa", int(d.duplicated(["scenario_id", "bp", "victim_type", "seed"]).sum()))
pd.set_option("display.width", 220, "display.max_columns", 30)
for cot, ten in (*THIET_HAI, ("lt", "lợi tăng thêm")):
    for vt in ("adaptive", "omniscient"):
        g = d[d.victim_type == vt].groupby(["scenario_id", "bp"])[cot].mean().unstack()
        b = (100 * (1 - g[BP].div(g["khong"], axis=0))).round(0)
        if not chay_that:
            b.insert(0, "ti_trong_usd", ti_trong_usd(g["khong"], he_so).round(1))
        b.insert(0, "khong", g["khong"].round(1))
        b.insert(0, "gio_giu", gio.reindex([i.removeprefix("VU_") for i in b.index]).round(0).values)
        b = b.sort_values("gio_giu")
        tre, gia = b.gio_giu <= 168, b.gio_giu > 168
        print(f"\n{ten}, {vt}: % bị cắt so với không phòng thủ (cột khong: mức gốc, token1 của riêng từng vụ"
              + ("" if chay_that else "; ti_trong_usd: % của vụ trong tổng USD mô phỏng khi không phòng thủ") + ")")
        print(b.to_string())
        if chay_that:
            c = 100 * (1 - g[BP].div(g["khong"], axis=0)).loc[g["khong"] > 0]
            if len(c) < len(g):
                print(f"  chỉ {len(c)}/{len(g)} vụ có mức gốc lớn hơn 0; bỏ:", g.index[~(g["khong"] > 0)].str.removeprefix("VU_").tolist())
            print("  trung bình, mỗi vụ một phiếu:", c.mean().round(0).astype(int).to_dict(), "| trung vị:", c.median().round(0).astype(int).to_dict())
            continue
        ca, tru = f"cả {len(b)} vụ", "0x380a_26369"
        for n, m in (("tường ≤ 168 giờ", tre), ("tường > 168 giờ", gia), (ca, tre | gia), (f"{ca} trừ {tru}", b.index != f"VU_{tru}")):
            t = cat_gop_usd(g.loc[b.index[m], ["khong", *BP]], he_so)
            print(f"  {n}, % cắt trên tổng USD của mô phỏng:", {x: round(t[x]) for x in BP}, "| trung vị vụ:", b[m][BP].median().round(0).astype(int).to_dict())

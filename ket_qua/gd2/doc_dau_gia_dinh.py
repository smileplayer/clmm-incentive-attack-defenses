"""Mức cắt Δ và thiệt hại khi kẻ tấn công tự chọn cỡ tường, ở từng đầu của các giả định về tác nhân, trên bảng chính và lưới sát thật.
gốc: farmer chịu trượt giá, arbitrageur kéo về đúng giá ngoài, nạn nhân theo Lemma 4. kh: farmer mua rồi bán lại ngay trong bể. kh_ap: thêm
arbitrageur chỉ giao dịch phần có lời sau phí. e1: nạn nhân theo đường cung co giãn 1. nentren, nenduoi: phần
khối lượng không vì thưởng lấy theo số đo của từng vụ thật, theo hai quy tắc nhận ví (nentren: mọi ví ngoài ví cày; nenduoi: chỉ ví giao dịch
một chiều); hai quy tắc này không phải cận trên và cận dưới.
Thiệt hại quy về cả tick (`metrics.gd2.thiet_hai_ca_tick`).
Mọi cột: cùng 4 seed, cùng các cỡ tường; chọn cỡ trên seed 0-1, đo trên seed 2-3. Khoảng 95% lấy mẫu lại theo kịch bản (bảng chính) hoặc
theo vụ thật (lưới sát thật).

Dùng: python ket_qua/gd2/doc_dau_gia_dinh.py   (thư mục 04_clmm_simulator)
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from metrics.gd2 import chi_tu_quay, thiet_hai_ca_tick

D = Path(__file__).resolve().parent
BP = ["tat_w40", "pwrd", "warn40", "tat_thuong", "cap05", "pwr", "dyncap", "cap50", "delay168"]
CAP = (("tat_w40", "tat_thuong"), ("pwrd", "tat_thuong"), ("warn40", "tat_thuong"), ("pwr", "tat_thuong"), ("pwr", "cap05"))
DUOI = "_f001_sau045_that_s5_{}cVgop_at_2chieu_gx{}.csv"
TN = "_v2_2chieu_gx_f001_sau045_that_cVgop_at.csv"


def _mo(ten: str):
    sp = importlib.util.spec_from_file_location(ten, D / f"{ten}.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


F, TNT = _mo("doc_F_at"), _mo("doc_tn_that")


def doc_chinh(duoi: str) -> pd.DataFrame:
    ten = ["tomtat_F" + DUOI.format("v5_", duoi), "tomtat_Fpwr" + DUOI.format("", duoi)]
    if not duoi:
        ten.append("tomtat_Fmoc" + DUOI.format("v5_", duoi))
    d = F.doc([str(D / t) for t in ten])
    return d[(d.victim_type == "adaptive") & d.seed.isin(range(4))].assign(vu_goc=lambda x: x.scenario_id, loss=thiet_hai_ca_tick)


def doc_that(kieu: str, ten: list[str]) -> pd.DataFrame:
    d = pd.concat([pd.read_csv(D / t, low_memory=False) for t in ten], ignore_index=True)
    d = d[(d.kieu_tn == kieu) & (d.victim_type == "adaptive") & d.seed.isin(range(4))].drop_duplicates(TNT_K, keep="first")
    return d.assign(lt=d.dc_excess_chay + d.dc_farm_pnl - chi_tu_quay(d), loss=thiet_hai_ca_tick(d))


TNT_K = ["scenario_id", "kieu_tn", "m_LA", "bp", "victim_type", "seed"]


def phan_khong_vi_thuong(cot: dict[str, pd.DataFrame]) -> None:
    ra = {}
    for ten, d in cot.items():
        x = d[d.m_LA == 1].pivot_table(index="vu_goc", columns="bp", values="phi_tuong", aggfunc="mean")
        ra[ten] = (100 * x.tat_thuong / x.khong).round(1)
    print("phí trong tick tường còn lại khi bỏ thưởng, % theo vụ:")
    print(pd.DataFrame(ra).to_string())


def theo_Q(cot: dict[str, pd.DataFrame]) -> None:
    for ten, d in cot.items():
        t = F.chon_co(d[d.bp.isin(["khong", "tat_thuong", "tat_w40", "pwrd", "warn40"])], [0, 1], [2, 3])
        t["Q"] = t.scenario_id.map(d.groupby("scenario_id").Q.first())
        p = t.pivot_table(index="Q", columns="bp", values="lt", aggfunc="sum")
        c = 100 * (1 - p.div(p.khong, axis=0))
        phi = d[d.m_LA == 1].pivot_table(index="Q", columns="bp", values="phi_tuong", aggfunc="sum")
        print(ten)
        print(pd.DataFrame({"phí không vì thưởng %": 100 * phi.tat_thuong / phi.khong, "tat_thuong": c.tat_thuong,
                            **{f"{b} − tat_thuong": c[b] - c.tat_thuong for b in ("tat_w40", "pwrd", "warn40")}}).round(0).astype(int).to_string())


def bang(cot: dict[str, pd.DataFrame], bp: list[str] = BP) -> None:
    m = set.intersection(*(set(d.m_LA.unique()) for d in cot.values()))
    cat, hieu, muc = {}, {}, {}
    for ten, d in cot.items():
        d = d[d.m_LA.isin(m) & d.bp.isin(["khong", *bp])]
        n = d.groupby("bp").size()
        if set(n.index) != {"khong", *bp} or n.nunique() != 1 or d.seed.nunique() != 4:
            raise ValueError(f"{ten}: thiếu lượt {n.to_dict()}")
        t = F.chon_co(d, [0, 1], [2, 3])
        t["vu_goc"] = t.scenario_id.map(d.drop_duplicates("scenario_id").set_index("scenario_id").vu_goc)
        for c, nhan in (("lt", "Δ"), ("loss", "thiệt hại")):
            r = TNT.cat_theo_vu(t, c, np.random.default_rng(0))
            cat[f"{ten} {nhan}"] = {b: "{:.0f} [{:.0f}; {:.0f}]".format(*r[b]) for b in bp}
            hieu[f"{ten} {nhan}"] = {f"{a} − {b}": "{:.0f} [{:.0f}; {:.0f}]".format(*TNT.hieu_cat(t, c, a, b, np.random.default_rng(0))) for a, b in CAP}
        G = d[(d.bp == "khong") & d.seed.isin([2, 3])]
        muc[ten] = {"Δ không phòng thủ": t[t.bp == "khong"]["lt"].mean(), "không tường giữ % Δ": 100 * G[G.m_LA == min(m)].groupby("scenario_id")["lt"].mean().sum() / t[t.bp == "khong"]["lt"].sum(),
                    "cỡ tường chọn (tb)": t[t.bp == "khong"].m_LA.mean()}
    print("cỡ tường:", sorted(float(x) for x in m), "| số kịch bản:", {k: d.scenario_id.nunique() for k, d in cot.items()})
    for x in (cat, hieu):
        print(pd.DataFrame(x).to_string())
        print()
    print(pd.DataFrame(muc).round(2).to_string())


if __name__ == "__main__":
    pd.set_option("display.width", 300)
    chinh = {ten or "gốc": doc_chinh(f"_{ten}" if ten else "") for ten in ("", "kh", "kh_ap", "e1")}
    print("== Bảng chính, 30 kịch bản, nạn nhân chạy theo phí: % cắt ==")
    bang(chinh)
    print("\n== Bảng chính theo mức Q: % cắt Δ của việc bỏ thưởng và phần hơn (điểm) ==")
    theo_Q(chinh)
    goc = "that_v2_2chieu_gx"
    that = {"gốc": doc_that(goc, ["tomtat_tn_that" + TN, "tomtat_tn_moc" + TN]),
            **{k: doc_that(f"{goc}_{k}", ["tomtat_tn_kh" + TN]) for k in ("kh", "kh_ap")},
            **{k: doc_that(f"{goc}_{k}", ["tomtat_tn_nenvu" + TN]) for k in ("nentren", "kh_ap_nentren", "nenduoi")},
            "e1": doc_that(f"{goc}_e1", ["tomtat_tn_nn" + TN]),
            **{k: doc_that(f"{goc}_{k}", ["tomtat_tn_nenvu_e1" + TN]) for k in ("e1_nentren", "e1_nenduoi")}}
    bp = [b for b in BP if b != "dyncap"]
    print("\n== Lưới sát thật: % cắt ==")
    bang({k: that[k] for k in ("gốc", "kh", "kh_ap")}, bp)
    print("\n== Lưới sát thật, phần không vì thưởng theo số đo từng vụ: % cắt ==")
    bang({k: that[k] for k in ("nentren", "kh_ap_nentren", "nenduoi")}, bp)
    print("\n== Lưới sát thật, nạn nhân rút dần (ε = 1): % cắt ==")
    bang({k: that[k] for k in ("e1", "e1_nentren", "e1_nenduoi")}, [b for b in bp if b != "delay168"])
    print()
    phan_khong_vi_thuong(that)

"""Mức cắt Δ và thiệt hại khi kẻ tấn công tự chọn cỡ tường, ở từng đầu của các giả định về tác nhân, trên bảng chính và lưới sát thật.
gốc: farmer chịu trượt giá, arbitrageur kéo về đúng giá ngoài, nạn nhân theo Lemma 4. kh: farmer mua rồi bán lại ngay trong bể. kh_ap: thêm
arbitrageur chỉ giao dịch phần có lời sau phí. e1: nạn nhân theo đường cung co giãn 1.
Mọi cột: cùng 4 seed, cùng các cỡ tường; chọn cỡ trên seed 0-1, đo trên seed 2-3. Khoảng 95% lấy mẫu lại theo kịch bản (bảng chính) hoặc
theo vụ thật (lưới sát thật).

Dùng: python ket_qua/gd2/doc_dau_gia_dinh.py   (thư mục journal_sim)
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
BP = ["tat_w40", "pwrd", "warn40", "tat_thuong", "cap05", "pwr", "dyncap", "cap50", "delay168"]
CAP = (("pwrd", "tat_thuong"), ("warn40", "tat_thuong"), ("pwr", "tat_thuong"), ("pwr", "cap05"))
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
    return d[(d.victim_type == "adaptive") & d.seed.isin(range(4))].assign(vu_goc=lambda x: x.scenario_id)


def doc_that(kieu: str, ten: list[str]) -> pd.DataFrame:
    d = pd.concat([pd.read_csv(D / t, low_memory=False) for t in ten], ignore_index=True)
    d = d[(d.kieu_tn == kieu) & (d.victim_type == "adaptive") & d.seed.isin(range(4))].drop_duplicates(TNT_K, keep="first")
    return d.assign(lt=d.dc_excess_chay + d.dc_farm_pnl, loss=d.loss_sau_xa.fillna(0.0))


TNT_K = ["scenario_id", "kieu_tn", "m_LA", "bp", "victim_type", "seed"]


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
    print("== Bảng chính, 30 kịch bản, nạn nhân chạy theo phí: % cắt ==")
    bang({"gốc": doc_chinh(""), "kh": doc_chinh("_kh"), "kh_ap": doc_chinh("_kh_ap"), "e1": doc_chinh("_e1")})
    print("\n== Lưới sát thật: % cắt ==")
    goc = "that_v2_2chieu_gx"
    bang({"gốc": doc_that(goc, ["tomtat_tn_that" + TN, "tomtat_tn_moc" + TN]),
          **{k: doc_that(f"{goc}_{k}", ["tomtat_tn_kh" + TN]) for k in ("kh", "kh_ap")}}, [b for b in BP if b != "dyncap"])

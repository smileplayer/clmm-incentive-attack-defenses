"""Mức cắt Δ khi kẻ tấn công được tự quay khối lượng trong tick tường (trả phí hai lượt, chi phí đã trừ khỏi Δ), bảng chính và lưới sát thật.
Kẻ tấn công chọn cùng lúc cỡ tường và mức quay trên seed 0-1, đo trên seed 2-3. Mức quay tính bằng bội của khối lượng tối đa mà thưởng tạo ra.
"so với tấn công thường": mẫu số là Δ không phòng thủ khi không ai tự quay, tức thiệt hại hiện nay. "so với tấn công cùng quyền": mẫu số là Δ
không phòng thủ khi kẻ tấn công cũng được quay tới mức đó. Mô phỏng không cho ai phát hiện khối lượng tự quay.

Dùng: python ket_qua/gd2/doc_tu_quay.py   (thư mục journal_sim), đọc file gọn tu_quay_gon.csv. CSV thô của lưới (128 MB, không đưa lên git) chạy lại
bằng quet_gd2 --F và --F_pwr với cờ --tu_quay1, --tu_quay4, --tu_quay10, và quet_tn_that với kiểu ..._tq1, ..._tq4; có đủ file thô thì thêm --gom để dựng lại file gọn.
"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
_sp = importlib.util.spec_from_file_location("doc_dau_gia_dinh", D / "doc_dau_gia_dinh.py")
G = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(G)
GON = D / "tu_quay_gon.csv"
COT_GON = ["scenario_id", "vu_goc", "bp", "quay", "m_LA", "seed", "lt", "loss", "chi"]
BP = ["tat_w40", "pwrd", "warn40", "tat_thuong", "cap05", "pwr"]
CAP = (("tat_w40", "tat_thuong"), ("pwrd", "tat_thuong"), ("warn40", "tat_thuong"), ("pwr", "tat_thuong"))


def chon(d: pd.DataFrame, toi_da: float, sc: list[int], sd: list[int]) -> pd.DataFrame:
    x = d[d.quay <= toi_da]
    k = ["scenario_id", "vu_goc", "bp", "quay", "m_LA"]
    i = x[x.seed.isin(sc)].groupby(k).lt.mean().groupby(["scenario_id", "bp"]).idxmax().to_list()
    return x[x.seed.isin(sd)].groupby(k)[["lt", "loss"]].mean().loc[i].reset_index()


def _khoang(tu: np.ndarray, mau: np.ndarray, B: int = 4000) -> str:
    W = np.random.default_rng(0).multinomial(len(tu), np.ones(len(tu)) / len(tu), B)
    lo, hi = np.percentile(100 * (W @ tu) / (W @ mau), [2.5, 97.5])
    return f"{100 * tu.sum() / mau.sum():.0f} [{lo:.0f}; {hi:.0f}]"


def muc_cat(t: pd.DataFrame, goc: pd.DataFrame, cot: str, bp: list[str]) -> pd.DataFrame:
    a, b = (x.groupby(["vu_goc", "bp"])[cot].sum().unstack() for x in (t, goc))
    return pd.DataFrame({b_: {"so với tấn công thường": _khoang((b.khong - a[b_]).to_numpy(), b.khong.to_numpy()),
                              "so với tấn công cùng quyền": _khoang((a.khong - a[b_]).to_numpy(), a.khong.to_numpy())} for b_ in bp}).T


def hieu(t: pd.DataFrame, bp: list[str]) -> dict[str, str]:
    a = t.groupby(["vu_goc", "bp"])["lt"].sum().unstack()
    return {f"{x} − {y}": _khoang((a[y] - a[x]).to_numpy(), a.khong.to_numpy()) for x, y in CAP}


def in_bang(d: pd.DataFrame, cac_muc: list[float]) -> None:
    n = d.groupby(["bp", "quay"]).size()
    if n.nunique() != 1 or set(d.bp) != {"khong", *BP} or d.seed.nunique() != 4:
        raise ValueError(f"thiếu lượt: {n.to_dict()}")
    goc = chon(d, 0, [0, 1], [2, 3])
    cot, h, them = {}, {}, {}
    for k in cac_muc:
        t = chon(d, k, [0, 1], [2, 3])
        c = muc_cat(t, goc, "lt", BP)
        cot[f"≤{k:g}", "tấn công thường"], cot[f"≤{k:g}", "cùng quyền"] = c.iloc[:, 0], c.iloc[:, 1]
        h[f"≤{k:g}"] = hieu(t, BP)
        chi = d[d.seed.isin([2, 3])].groupby(["scenario_id", "bp", "quay", "m_LA"]).chi.mean()
        phi = pd.Series([chi[tuple(r)] for r in t[["scenario_id", "bp", "quay", "m_LA"]].itertuples(index=False)], index=t.bp).groupby(level=0).mean()
        them[f"≤{k:g}"] = {b: f"Δ {t[t.bp == b]['lt'].mean():.0f}, phí {phi[b]:.0f}, quay {t[t.bp == b].quay.mean():.1f} lần" for b in ("khong", *BP)}
    print(pd.DataFrame(cot).to_string())
    print("\nphần hơn (điểm), so với tấn công cùng quyền:")
    print(pd.DataFrame(h).to_string())
    print()
    print(pd.DataFrame(them).to_string())


def quy_mo(moc: str = "_v2") -> dict[str, float]:
    """Khối lượng cày một ngày / L tường ở vụ thật của từng kịch bản, chia cho n·Q / L_A của kịch bản. Lượng nạn nhân nạp chỉ theo tỉ số khối lượng
    trên chi phí vốn nên không đổi theo số này, còn phí tự quay thì tỉ lệ thuận với nó."""
    from scenarios.batch import cau_hinh_bien_the
    from scenarios.quet_tn_that import kich_ban, vu_con_tuong
    o = json.loads((D.parent / "that/phan_ung_lp/nen_luc_rut_v2.json").read_text(encoding="utf-8"))
    ra = {}
    for v in kich_ban():
        c = cau_hinh_bien_the(v, "f001_sau045_that")
        ra[v["id"]] = o[vu_con_tuong(v["id"], moc)["vu_id"]]["farm_24h"] / (c["n_farmers"] * c["Q"] / c["L_A"])
    return ra


def doi_chi_phi(d: pd.DataFrame, he_so) -> pd.DataFrame:
    """Δ khi phí tự quay nhân với he_so: một số, hoặc dict theo kịch bản."""
    k = d.scenario_id.map(he_so) if isinstance(he_so, dict) else he_so
    return d.assign(lt=d["lt"] + d.chi * (1 - k), chi=d.chi * k)


def chinh(duoi: str) -> pd.DataFrame:
    ra = []
    for b in (0, 1, 4, 10):
        d = G.doc_chinh("_".join(["", *([duoi] if duoi else []), *([f"tq{b}"] if b else [])]) if duoi or b else "")
        ra.append(d.assign(quay=float(b), chi=d.chi_tu_quay if b else 0.0))
    d = pd.concat(ra, ignore_index=True)
    chung = set.intersection(*(set(x.m_LA) for _, x in d.groupby("quay")))
    return d[d.bp.isin(["khong", *BP]) & d.m_LA.isin(chung)]


def that(duoi: str) -> pd.DataFrame:
    g = "that_v2_2chieu_gx"
    ten = ["tomtat_tn_nn"] if duoi else ["tomtat_tn_that", "tomtat_tn_moc"]
    ra = [G.doc_that(g + duoi, [t + G.TN for t in ten]).assign(quay=0.0, chi=0.0)]
    for b in (1, 4):
        d = G.doc_that(f"{g}{duoi}_tq{b}", ["tomtat_tn_tuquay" + G.TN])
        ra.append(d.assign(quay=float(b), chi=d.chi_tu_quay))
    d = pd.concat(ra, ignore_index=True)
    return d[d.bp.isin(["khong", *BP])]


LUOI = {"Bảng chính, LP theo Lemma 4": lambda: chinh(""), "Bảng chính, LP rút dần (ε = 1)": lambda: chinh("e1"),
        "Lưới sát thật, LP theo Lemma 4": lambda: that(""), "Lưới sát thật, LP rút dần (ε = 1)": lambda: that("_e1")}


def gom() -> None:
    pd.concat([ham()[COT_GON].assign(luoi=ten) for ten, ham in LUOI.items()]).to_csv(GON, index=False, float_format="%.6g")


if __name__ == "__main__":
    import sys
    pd.set_option("display.width", 320)
    if "--gom" in sys.argv:
        gom()
    x = pd.read_csv(GON, dtype={"vu_goc": str})
    for ten in LUOI:
        d = x[x.luoi == ten]
        print(f"\n== {ten}: % cắt Δ theo mức tự quay tối đa ==")
        in_bang(d, sorted(d.quay.unique()))

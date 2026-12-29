"""Mức cắt Δ khi kẻ tấn công được tự quay khối lượng trong tick tường: mua rồi bán lại, trả phí cả hai lượt, phí đã trừ vào Δ.
Kẻ tấn công chọn cùng lúc cỡ tường, mức quay (bội của trần thưởng n·Q một ngày) và số giờ quay trên seed 0-1, đo trên seed 2-3. Mức cắt lấy mốc là
Δ hiện nay: không phòng thủ, không ai tự quay. "cùng quyền": mốc là kẻ tấn công cũng được tự quay khi không phòng thủ.

Bảng chính của mục 18 là lưới sát thật với phí nhân theo khối lượng thật: khối lượng cày một ngày chia cho L tường ở 8 vụ thật lớn hơn n·Q / L_A của
kịch bản 4-433 lần, nhân thêm phí quay / phí do thưởng (1,1-1,8 lần, file tu_quay_he_so.csv). Δ không đổi theo tỉ lệ này (lượng nạp chỉ theo khối lượng / chi
phí vốn), phí tự quay thì tỉ lệ thuận. Hai đầu của giả định LP phản ứng
nhanh hay chậm: chỉ được quay cả đợt giữ tường, hoặc được chọn cả những giờ cuối. Bảng "LP vào nhanh như vụ thật" là ước lượng giữa hai đầu. Bảng cuối cho phí ở quy mô khối lượng của mô phỏng (hệ số 1).

Quay cả đợt thì dùng khối lượng trung bình đo suốt đợt giữ tường (khoi_luong_ca_dot.csv). Phí quay đã trừ phần chảy về chính tường của kẻ tấn công.

Dùng: python ket_qua/gd2/doc_tu_quay.py   (thư mục 04_clmm_simulator), đọc file gọn tu_quay_gon.csv. CSV thô của lưới (không đưa lên git) chạy lại
bằng quet_gd2 --F và --F_pwr với cờ --tu_quay1, --tu_quay4, --tu_quay10, và quet_tn_that với kiểu ..._tq*; có đủ file thô thì thêm --gom để dựng lại file gọn.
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
GON, HE_SO = D / "tu_quay_gon.csv", D / "tu_quay_he_so.csv"
COT_GON = ["scenario_id", "vu_goc", "bp", "quay", "gio", "m_LA", "seed", "lt", "loss", "chi", "phan_tuong"]
BP = ["tat_w40", "pwrd", "warn40", "tat_thuong", "cap05", "pwr"]
CAP = (("tat_w40", "tat_thuong"), ("pwrd", "tat_thuong"), ("warn40", "tat_thuong"), ("pwr", "tat_thuong"))


def chon(d: pd.DataFrame, toi_da: float, sc: list[int], sd: list[int]) -> pd.DataFrame:
    x = (d if "gio" in d else d.assign(gio=0))[d.quay <= toi_da]
    k = ["scenario_id", "vu_goc", "bp", "quay", "gio", "m_LA"]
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


def bang(d: pd.DataFrame, nac: dict, bp: list[str]) -> None:
    n = d.groupby(["bp", "quay", "gio"]).size()
    if n.nunique() != 1 or set(d.bp) != {"khong", *bp} or d.seed.nunique() != 4:
        raise ValueError(f"thiếu lượt: {n.to_dict()}")
    goc, cot, them = chon(d, 0, [0, 1], [2, 3]), {}, {}
    for ten, loc in nac.items():
        x = d[loc(d)]
        t = chon(x, np.inf, [0, 1], [2, 3])
        c = muc_cat(t, goc, "lt", bp)
        cot[ten, "so với hiện nay"], cot[ten, "cùng quyền"] = c.iloc[:, 0], c.iloc[:, 1]
        chi = x[x.seed.isin([2, 3])].groupby(["scenario_id", "bp", "quay", "gio", "m_LA"]).chi.mean()
        phi = pd.Series([chi[tuple(r)] for r in t[["scenario_id", "bp", "quay", "gio", "m_LA"]].itertuples(index=False)], index=t.bp).groupby(level=0).sum()
        them[ten] = {b: f"có quay {(t[t.bp == b].quay > 0).sum()}/{(t.bp == b).sum()}, phí = {100 * phi[b] / goc[goc.bp == 'khong']['lt'].sum():.0f}% Δ hiện nay" for b in ("khong", *bp)}
    print(pd.DataFrame(cot).to_string())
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


def phi_tren_thuong(goc: pd.DataFrame, quay: pd.DataFrame) -> pd.Series:
    """Phí do quay ở mức 1 (bằng trần thưởng n·Q) / phí do thưởng tạo ra trong tick tường, theo kịch bản, ở cỡ tường gốc. Lớn hơn 1 vì farmer chịu
    trượt giá nên cày ít hơn trần; khối lượng thật ứng với phần farmer cày được chứ không ứng với trần."""
    p = lambda d, bp: d[(d.bp == bp) & (d.m_LA == 1)].groupby("scenario_id").phi_tuong.mean()
    return (p(quay, "tat_thuong") - p(goc, "tat_thuong")) / (p(goc, "khong") - p(goc, "tat_thuong"))


def he_so_chi_phi(luoi: str) -> dict[str, float]:
    h = pd.read_csv(HE_SO)
    h = h[h.luoi == luoi]
    return dict(zip(h.scenario_id, h.quy_mo * h.phi_tren_thuong))


def doi_chi_phi(d: pd.DataFrame, he_so) -> pd.DataFrame:
    """Δ khi phí tự quay nhân với he_so: một số, hoặc dict theo kịch bản."""
    k = d.scenario_id.map(he_so) if isinstance(he_so, dict) else he_so
    return d.assign(lt=d["lt"] + d.chi * (1 - k), chi=d.chi * k)


def ca_dot() -> dict[str, float]:
    k = pd.read_csv(D.parent / "that/phan_ung_lp/khoi_luong_ca_dot.csv")
    return dict(zip(k.vu.astype(str), k.ca_dot_chia_ngay_cuoi))


def phi_that(d: pd.DataFrame, he_so: dict, ti_le_ca_dot: dict, ve_tuong: float = 0.67) -> pd.DataFrame:
    """Phí tự quay ở quy mô thật: nhân he_so theo kịch bản (khối lượng ngày cuối), quay cả đợt thì nhân thêm tỉ số khối lượng cả đợt / ngày cuối của
    vụ, rồi trừ phần chảy về chính tường: LP hưởng 67% phí (PancakeSwap giữ 33% ở bể 0,01%), tường hưởng theo tỉ trọng thanh khoản lúc cuối."""
    k = d.scenario_id.map(he_so) * np.where(d.gio == 0, d.vu_goc.map(ti_le_ca_dot), 1.0) * (1 - ve_tuong * d.phan_tuong)
    return d.assign(lt=d["lt"] + d.chi * (1 - k), chi=d.chi * k)


TOC_DO = {24: 0.46, 72: 0.62}


def theo_toc_do(d: pd.DataFrame) -> pd.DataFrame:
    """Δ khi LP vào nhanh như ở vụ thật: quay h giờ cuối chỉ kéo được TOC_DO[h] lượng nạp thêm so với mô phỏng, nơi LP nạp đủ ngay; quay cả đợt thì
    đủ. TOC_DO là phần vốn của nạn nhân hẹp mint lần đầu trong 24 và 72 giờ đầu kể từ khi có tường, trung bình 14 và 11 vụ có tường dài hơn mốc đó."""
    k = ["scenario_id", "bp", "m_LA", "seed"]
    goc = d[d.quay == 0].drop_duplicates(k).set_index(k)["lt"].reindex(pd.MultiIndex.from_frame(d[k])).to_numpy()
    if np.isnan(goc).any():
        raise ValueError("có lượt quay không kèm lượt không quay cùng kịch bản, biện pháp, cỡ tường, seed")
    f = d.gio.map({0: 1.0, **TOC_DO}).to_numpy()
    return d.assign(lt=np.where(d.quay == 0, d["lt"], goc + f * (d["lt"] + d.chi - goc) - d.chi))


def chinh(duoi: str) -> pd.DataFrame:
    ra = []
    for b in (0, 1, 4, 10):
        d = G.doc_chinh("_".join(["", *([duoi] if duoi else []), *([f"tq{b}"] if b else [])]) if duoi or b else "")
        ra.append(d.assign(quay=float(b), gio=0, chi=d.chi_tu_quay if b else 0.0))
    d = pd.concat(ra, ignore_index=True)
    chung = set.intersection(*(set(x.m_LA) for _, x in d.groupby("quay")))
    return d[d.bp.isin(["khong", *BP]) & d.m_LA.isin(chung)]


def that(duoi: str) -> pd.DataFrame:
    g = "that_v2_2chieu_gx"
    ten = ["tomtat_tn_nn"] if duoi else ["tomtat_tn_that", "tomtat_tn_moc"]
    ra = [G.doc_that(g + duoi, [t + G.TN for t in ten]).assign(quay=0.0, gio=0, chi=0.0)]
    for b, h in ((1, 0), (4, 0), (0.25, 24), (1, 24), (4, 24), (0.25, 72)):
        d = G.doc_that(f"{g}{duoi}_tq{b:g}" + (f"_{h}g" if h else ""), [("tomtat_tn_tuquay_gio" if h else "tomtat_tn_tuquay") + G.TN])
        ra.append(d.assign(quay=float(b), gio=h, chi=d.chi_tu_quay))
    d = pd.concat(ra, ignore_index=True).assign(phan_tuong=lambda x: 1 / (1 + x.LV_chia_LA.clip(lower=0).fillna(0)))
    return d[d.bp.isin(["khong", *BP])]


LUOI = {"Bảng chính, LP theo Lemma 4": lambda: chinh(""), "Bảng chính, LP rút dần (ε = 1)": lambda: chinh("e1"),
        "Lưới sát thật, LP theo Lemma 4": lambda: that(""), "Lưới sát thật, LP rút dần (ε = 1)": lambda: that("_e1")}
BP5 = ["tat_w40", "pwrd", "tat_thuong", "pwr"]
CA_DOT = {"không quay": lambda d: d.quay == 0, "quay cả đợt, tới 1": lambda d: (d.gio == 0) & (d.quay <= 1), "quay cả đợt, tới 4": lambda d: d.gio == 0}
CHON_GIO = {"tự chọn giờ, tới 1": lambda d: d.quay <= 1, "tự chọn giờ, tới 4": lambda d: d.quay <= 4}


def gom() -> None:
    lam, ra = quy_mo(), []
    for ten, duoi, f in zip(list(LUOI)[2:], ("", "_e1"), ("that", "nn")):
        r = phi_tren_thuong(G.doc_that(f"that_v2_2chieu_gx{duoi}", [f"tomtat_tn_{f}{G.TN}"]), G.doc_that(f"that_v2_2chieu_gx{duoi}_tq1", ["tomtat_tn_tuquay" + G.TN]))
        ra.append(pd.DataFrame({"luoi": ten, "scenario_id": r.index, "quy_mo": r.index.map(lam), "phi_tren_thuong": r.to_numpy()}))
    pd.concat(ra).to_csv(HE_SO, index=False, float_format="%.6g")
    pd.concat([ham().reindex(columns=COT_GON).assign(luoi=ten) for ten, ham in LUOI.items()]).to_csv(GON, index=False, float_format="%.6g")


def theo_vu(d: pd.DataFrame, bp: str) -> pd.DataFrame:
    goc = chon(d, 0, [0, 1], [2, 3])
    goc = goc[goc.bp == "khong"].groupby("vu_goc")["lt"].sum()
    ra = {}
    for ten, loc in {**CA_DOT, **CHON_GIO}.items():
        t = chon(d[loc(d)], np.inf, [0, 1], [2, 3])
        ra[ten] = 100 * (1 - t[t.bp == bp].groupby("vu_goc")["lt"].sum() / goc)
    return pd.DataFrame(ra).round(0).astype(int).sort_index(key=lambda i: i.astype(int)).T


if __name__ == "__main__":
    import sys
    pd.set_option("display.width", 320)
    if "--gom" in sys.argv:
        gom()
    x = pd.read_csv(GON, dtype={"vu_goc": str})
    for ten in list(LUOI)[2:]:
        s = pd.Series(he_so_chi_phi(ten))
        print(f"\nPhí quay thật / phí quay trong mô phỏng, 30 kịch bản: nhỏ nhất {s.min():.1f}, trung vị {s.median():.0f}, lớn nhất {s.max():.0f}")
        goc = x[x.luoi == ten]
        d = phi_that(goc, s.to_dict(), ca_dot())
        print(f"\n== {ten}, phí theo khối lượng thật: % cắt Δ, quay cả đợt ==")
        bang(d[d.gio == 0], CA_DOT, BP)
        print(f"\n== {ten}, phí theo khối lượng thật: % cắt Δ, được chọn cả giờ quay ==")
        bang(d[d.bp.isin(["khong", *BP5])], CHON_GIO, BP5)
        print(f"\n== {ten}, phí theo khối lượng thật: % cắt Δ, được chọn cả giờ quay, LP vào nhanh như vụ thật (24 giờ {TOC_DO[24]:.0%}, 72 giờ {TOC_DO[72]:.0%}) ==")
        bang(theo_toc_do(d[d.bp.isin(["khong", *BP5])]), CHON_GIO, BP5)
        print(f"\n== {ten}, phí theo khối lượng thật, không trừ phần phí về tường: % cắt Δ, tới 1 ==")
        g = phi_that(goc[goc.bp.isin(["khong", *BP5])], s.to_dict(), ca_dot(), ve_tuong=0.0)
        bang(g, {"không quay": CA_DOT["không quay"], "quay cả đợt": CA_DOT["quay cả đợt, tới 1"], "tự chọn giờ": CHON_GIO["tự chọn giờ, tới 1"]}, BP5)
        for b in ("tat_thuong", "tat_w40"):
            print(f"\n{b}, từng vụ, % cắt so với hiện nay:")
            print(theo_vu(d, b).to_string())
    for ten in LUOI:
        print(f"\n== {ten}, phí theo quy mô mô phỏng (hệ số 1, rẻ hơn thật): % cắt Δ, quay cả đợt ==")
        d = x[(x.luoi == ten) & (x.gio == 0)]
        bang(d, {"không quay": CA_DOT["không quay"], **{f"tới {k:g}": (lambda d, k=k: d.quay <= k) for k in sorted(set(d.quay)) if k}}, BP)

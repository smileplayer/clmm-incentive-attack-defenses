"""Kẻ tấn công tự mua khối lượng, tự chọn lịch tường, khi chỉ một phần vốn LP nghe cảnh báo (s = 1; 0,8; 0,5).

Kẻ tấn công chọn cùng lúc cỡ tường, lịch tường (đúng lịch vụ thật hoặc nuôi ít nhất 400 giờ) và cách tự mua (không mua, mua bằng trần thưởng n·Q
trong 24 giờ cuối, hoặc cả đợt) theo từng biện pháp trên seed 0-1, đo trên seed 2-3. Mẫu số là Δ khi không phòng thủ và không ai tự mua, được chọn
hai lịch. Không chạy s = 0 nên không báo ngưỡng s*. Dòng "luật đọc" xét cận dưới 95% > 0 ở cả ba mức nghe, riêng từng mô hình LP.

Phí tự mua tính theo khối lượng vụ thật như `doc_tu_quay.py`. Phí quay / phí do thưởng đo ở cỡ tường gốc, seed 0-1, lịch thật, dùng chung cho hai lịch.
Quay cả đợt khi nuôi tường: những giờ giữ thêm có khối lượng trung bình như cả đợt thật; bảng phụ cho chúng bằng ngày cuối.

Dùng: python ket_qua/gd2/doc_nghe_tu_quay.py   (thư mục 04_clmm_simulator); --gom dựng lại nghe_tu_quay_gon.csv từ CSV thô của lưới.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import doc_ti_le_nghe as N  # noqa: E402
import doc_tu_quay as Q  # noqa: E402

G, GON, HE_SO = N.G, D / "nghe_tu_quay_gon.csv", D / "nghe_tu_quay_he_so.csv"
CO_CANH_BAO = {b: [f"{b}@{s}" for s in ("0.5", "0.8", "1")] for b in ("tat_w40", "pwrd")}
O = ["khong", "tat_thuong", *CO_CANH_BAO["tat_w40"], *CO_CANH_BAO["pwrd"]]
GIU_IT_NHAT = 400
COT = ["scenario_id", "vu_goc", "o", "lich", "quay", "gio", "m_LA", "seed", "lt", "loss", "chi", "phan_tuong"]
KHOA = ["scenario_id", "vu_goc", "o", "lich", "quay", "gio", "m_LA"]
CACH = {"không tự mua": lambda d: d.quay == 0, "chỉ mua cả đợt": lambda d: d.gio == 0, "tự chọn": lambda d: d.quay >= 0}


def ti_le_dot(r: float, giu: float, giu_moi: float, nhu_ngay_cuoi: bool) -> float:
    """Khối lượng trung bình một ngày của cả đợt / ngày cuối, khi tường giữ giu_moi giờ thay cho giu giờ."""
    return (r * giu + max(0.0, giu_moi - giu)) / max(giu, giu_moi) if nhu_ngay_cuoi else r


def farm_ngay(o: dict, nen: str) -> float:
    """Khối lượng cày một ngày: ở quy tắc hẹp, mọi giao dịch trừ ví chỉ giao dịch một chiều đều là cày."""
    return o["farm_24h"] + (o["khac_24h"] - o["mot_chieu_24h"] if nen == "2%" else 0.0)


def phi_tren_thuong(goc: pd.DataFrame, quay: pd.DataFrame) -> pd.Series:
    return Q.phi_tren_thuong(*(d[d.seed.isin((0, 1))] for d in (goc, quay)))


def phi_that(d: pd.DataFrame, he_so: dict, ti_le: dict, ve_tuong: float = 0.67) -> pd.DataFrame:
    """Như `doc_tu_quay.phi_that`, tỉ lệ cả đợt / ngày cuối tra theo (vụ, lịch tường)."""
    dot = [ti_le[int(v), int(c)] if g == 0 else 1.0 for v, c, g in zip(d.vu_goc, d.lich, d.gio)]
    k = d.scenario_id.map(he_so) * np.array(dot) * (1 - ve_tuong * d.phan_tuong)
    return d.assign(lt=d["lt"] + d.chi * (1 - k), chi=d.chi * k)


def theo_toc_do(d: pd.DataFrame, f: float) -> pd.DataFrame:
    """Δ khi quay 24 giờ cuối chỉ kéo được phần f lượng nạp thêm; mốc là lượt không quay cùng ô, cùng lịch tường, cỡ và seed."""
    k = ["scenario_id", "o", "lich", "m_LA", "seed"]
    goc = d[d.quay == 0].set_index(k, verify_integrity=True)["lt"].reindex(pd.MultiIndex.from_frame(d[k])).to_numpy()
    if np.isnan(goc).any():
        raise ValueError("có lượt quay không kèm lượt không quay cùng ô, lịch tường, cỡ, seed")
    return d.assign(lt=np.where(d.gio == 24, goc + f * (d["lt"] + d.chi - goc) - d.chi, d["lt"]))


def theo_vu(d: pd.DataFrame, sc=(0, 1), sd=(2, 3)) -> pd.DataFrame:
    i = d[d.seed.isin(sc)].groupby(KHOA).lt.mean().groupby(["scenario_id", "o"]).idxmax().to_list()
    return d[d.seed.isin(sd)].groupby(KHOA)["lt"].mean().loc[i].reset_index().groupby(["vu_goc", "o"])["lt"].sum().unstack()


def ti_le_cac_vu(nhu_ngay_cuoi: bool) -> dict:
    k = pd.read_csv(D.parent / "that/phan_ung_lp/khoi_luong_ca_dot.csv")
    return {(int(v), c): ti_le_dot(r, g, max(g, c), nhu_ngay_cuoi) for v, g, r in zip(k.vu, k.gio_giu, k.ca_dot_chia_ngay_cuoi) for c in (0, GIU_IT_NHAT)}


def quy_mo(nen: str) -> dict[str, float]:
    from scenarios.batch import cau_hinh_bien_the
    from scenarios.quet_tn_that import kich_ban, vu_con_tuong
    o, ra = json.loads((D.parent / "that/phan_ung_lp/nen_luc_rut_v2.json").read_text(encoding="utf-8")), {}
    for v in kich_ban():
        c = cau_hinh_bien_the(v, "f001_sau045_that")
        ra[v["id"]] = farm_ngay(o[vu_con_tuong(v["id"], "_v2")["vu_id"]], nen) / (c["n_farmers"] * c["Q"] / c["L_A"])
    return ra


def _file(nen: str, gio: int, lich: int) -> list[str]:
    """Các lưới có tự mua của một mức giao dịch không vì thưởng và một lịch tường."""
    n, c = "1" if nen == "34%" else "2", "nuoi" if lich else "lich"
    dot2 = ["tuquay_gio" if gio else "tuquay", "C1_quay_lich"] if n == "1" and not lich else [f"C{n}_quay_{c}", f"C{n}_quay_{c}_nghe"]
    return [*dot2, f"E{n}_quay_{c}_80", f"E{n}_quay_{c}_w40"]


def kiem_du(d: pd.DataFrame) -> None:
    n = d.groupby(["o", "lich", "quay", "gio"]).size()
    if n.nunique() != 1 or set(d.o) != set(O) or len(n) != 2 * (1 + 3 * (len(O) - 1)) or d.duplicated([*KHOA, "seed"]).any():
        raise ValueError(f"thiếu hoặc trùng lượt: {n.to_dict()}")


def dat_luat(ds: list[dict]) -> bool:
    return all(z["lo"] > 0 for z in ds)


def doc_tho(lp: str, nen: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    dau, ra = f"{N.GOC}{N.LP[lp]}{N.NEN[nen]}", []

    def lay(duoi: str, f: list[str], quay: float, gio: int, lich: int) -> pd.DataFrame:
        d = G.doc_that(dau + duoi, [f"tomtat_tn_{t}{G.TN}" for t in f])
        d = d[d.bp.isin(["khong", "tat_thuong", *CO_CANH_BAO]) & d.m_LA.isin((0.01, 0.1, 0.25, 0.5, 1.0)) & ((d.bp != "khong") | (quay == 0))]
        return d.assign(o=[N.o_va_lich(dau + duoi, b)[0] for b in d.bp], lich=lich, quay=quay, gio=gio, chi=d.chi_tu_quay if quay else 0.0,
                        phan_tuong=1 / (1 + d.LV_chia_LA.clip(lower=0).fillna(0)))
    goc = N.FILE_LICH[N.LP[lp] + N.NEN[nen]]
    for lich, c in ((0, ""), (GIU_IT_NHAT, "_nuoi400")):
        ra += [lay(c, ["A_nuoi"] if lich else goc, 0.0, 0, lich)] + [lay(c + p, ["A_nghe_nuoi" if lich else "A_nghe_lich"], 0.0, 0, lich) for p in ("_nghe80", "_nghe50")]
        for gio, q in ((0, "_tq1"), (24, "_tq1_24g")):
            ra += [lay(q + c + p, _file(nen, gio, lich), 1.0, gio, lich) for p in ("", "_nghe80", "_nghe50")]
    d = pd.concat(ra, ignore_index=True)
    kiem_du(d)
    x = d[(d.lich == 0) & (d.gio == 0)]
    r, lam = phi_tren_thuong(x[x.quay == 0], x[x.quay == 1]), quy_mo(nen)
    return d[COT], pd.DataFrame({"scenario_id": r.index, "quy_mo": r.index.map(lam), "phi_tren_thuong": r.to_numpy()})


def bao_cao(d: pd.DataFrame, h: pd.DataFrame, nhu_ngay_cuoi: bool) -> None:
    x = phi_that(d, dict(zip(h.scenario_id, h.quy_mo * h.phi_tren_thuong)), ti_le_cac_vu(nhu_ngay_cuoi))
    moc = theo_vu(x[x.quay == 0]).khong
    for ten, y, c in (("không tự mua", x, "không tự mua"), ("tới 1 lần, chỉ được mua cả đợt", x, "chỉ mua cả đợt"),
                      ("tới 1 lần, chọn giờ, LP vào nhanh như vụ thật", theo_toc_do(x, Q.TOC_DO[24]), "tự chọn"), ("tới 1 lần, chọn giờ, LP vào đủ ngay", x, "tự chọn")):
        P = theo_vu(y[CACH[c](y)]).assign(khong=moc)
        print(f"  {ten}: bỏ thưởng cắt {N.cat(P, 'tat_thuong'):.0f}%")
        for bp, ds in CO_CANH_BAO.items():
            ra = {o: N.hieu(P, o, "tat_thuong") for o in ds}
            for o, z in ra.items():
                v = min(z["bo_vu"], key=z["bo_vu"].get)
                print(f"    {o:11} cắt {N.cat(P, o):3.0f}%; − bỏ thưởng {N._so(z['hieu'])} [{N._so(z['lo'])}; {N._so(z['hi'])}], bỏ vụ {v:g}: {N._so(z['bo_vu'][v])}")
            print(f"    luật đọc của {bp}: {'đạt' if dat_luat(list(ra.values())) else 'không đạt'}")


if __name__ == "__main__":
    BO = [(lp, nen) for nen in ("34%", "2%") for lp in N.LP]
    if "--gom" in sys.argv:
        ra = {k: doc_tho(*k) for k in BO}
        for i, f in enumerate((GON, HE_SO)):
            pd.concat([x[i].assign(lp=lp, nen=nen) for (lp, nen), x in ra.items()]).to_csv(f, index=False, float_format="%.7g")
    a, b = pd.read_csv(GON), pd.read_csv(HE_SO)
    for lp, nen in BO:
        for cuoi in (False, True):
            print(f"\n=== {lp}, giao dịch không vì thưởng {nen}, giờ giữ thêm {'như ngày cuối' if cuoi else 'như trung bình cả đợt'} ===")
            bao_cao(*(x[(x.lp == lp) & (x.nen == nen)] for x in (a, b)), cuoi)

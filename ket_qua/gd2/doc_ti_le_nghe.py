"""Biện pháp có cảnh báo còn hơn bỏ thưởng khi bao nhiêu phần vốn LP nghe cảnh báo.

s là phần vốn LP nghe: PWR+D ở s = 0 là PWR, "bỏ thưởng + cảnh báo" ở s = 0 là bỏ thưởng. Kẻ tấn công chọn cùng lúc cỡ tường và lịch tường (đúng
lịch vụ thật, hoặc nuôi ít nhất 400 giờ) theo từng biện pháp trên seed 0-1, đo trên seed 2-3; mẫu số là Δ khi không phòng thủ, cũng được
chọn hai lịch. Chi phí vốn của LP đo ở lịch thật cho cả hai lịch (kiểu `_nuoi400`), không dùng dòng `_gia400` cũ. Giờ vào của nạn nhân co
giãn theo thời gian giữ tường.

Khoảng 95% lấy đủ 6.435 cách chọn lại 8 vụ, có trọng số xác suất. s* chỉ báo khoảng giữa hai mốc s đã chạy, không ngoại suy.

Dùng: python ket_qua/gd2/doc_ti_le_nghe.py   (thư mục 04_clmm_simulator; cần CSV thô của lưới sát thật, kế hoạch chạy ở
05_experiments/robustness/nghe_canh_bao/lap_ke_hoach.py ngoài repo). --gom ghi lại ti_le_nghe_gon.csv từ CSV thô, không có cờ thì đọc file gọn.
"""
import itertools
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import doc_dau_gia_dinh as G  # noqa: E402

GOC, GON = "that_v2_2chieu_gx", D / "ti_le_nghe_gon.csv"
LP = {"Lemma 4": "", "ε = 1": "_e1"}
NEN = {"34%": "", "20%": "_nentren", "2%": "_nenduoi"}
S = (0.0, 0.5, 0.8, 1.0)
S0 = {"pwrd": "pwr", "tat_w40": "tat_thuong", "pwrd1000": "pwr", "pwrd15": "pwr"}
FILE_LICH = {"": ["that", "moc"], "_e1": ["nn"], "_nentren": ["nenvu"], "_nenduoi": ["nenvu"], "_e1_nentren": ["nenvu_e1"], "_e1_nenduoi": ["nenvu_e1"]}
FILE_MOI = ["A_nghe_lich", "A_nghe_nuoi", "A_nuoi", "B_hs100_lich", "B_hs100_nuoi", "F_nuoi_cap"]
COT = ["scenario_id", "vu_goc", "o", "lich", "m_LA", "seed", "lt", "loss"]


def o_va_lich(kieu: str, bp: str) -> tuple[str, int]:
    """Tên ô (biện pháp, kèm @s nếu biện pháp có cảnh báo) và lịch tường (0 = lịch thật, 400 = nuôi)."""
    if "_gia400" in kieu:
        raise ValueError(f"{kieu}: kiểu gia400 cũ đo lại chi phí vốn theo lịch tường, không trộn với _nuoi400")
    s = {"_nghe80": "0.8", "_nghe50": "0.5"}.get(kieu[-7:], "1")
    return (f"{bp}@{s}" if bp in S0 else bp), 400 if "_nuoi400" in kieu else 0


def kiem_du(d: pd.DataFrame) -> None:
    n = d.groupby(["o", "lich"]).size()
    if n.nunique() != 1 or d.duplicated(["scenario_id", "o", "lich", "m_LA", "seed"]).any():
        raise ValueError(f"thiếu hoặc trùng lượt: {n.to_dict()}")


def doc_tho(lp: str, nen: str) -> pd.DataFrame:
    dau, ra = f"{LP[lp]}{NEN[nen]}", []
    for f in [*FILE_LICH[dau], *FILE_MOI]:
        x = pd.read_csv(D / f"tomtat_tn_{f}{G.TN}", low_memory=False, usecols=["kieu_tn"]).kieu_tn.unique()
        for k in x:
            duoi = k.removeprefix(GOC + dau) if k.startswith(GOC + dau) else "khác"
            if duoi in ("", "_nuoi400", "_nghe80", "_nghe50", "_nuoi400_nghe80", "_nuoi400_nghe50"):
                y = G.doc_that(k, [f"tomtat_tn_{f}{G.TN}"])
                y = y[y.bp.isin(["khong", "tat_thuong", "cap05", "pwr", *S0]) & y.m_LA.isin((0.01, 0.1, 0.25, 0.5, 1.0))]
                o = [o_va_lich(k, b) for b in y.bp]
                ra.append(y.assign(o=[a for a, _ in o], lich=[b for _, b in o])[COT])
    d = pd.concat(ra, ignore_index=True).drop_duplicates(COT[:1] + COT[2:6])
    du = d.groupby("o").lich.nunique()
    d = d[d.o.isin(du[du == 2].index)]
    kiem_du(d)
    return d


@lru_cache(maxsize=None)
def doc(lp: str, nen: str) -> pd.DataFrame:
    x = pd.read_csv(GON)
    return x[(x.lp == lp) & (x.nen == nen)]


def theo_vu(d: pd.DataFrame, sc=(0, 1), sd=(2, 3), cot: str = "lt") -> pd.DataFrame:
    """Tổng theo vụ của từng ô, sau khi chọn cỡ và lịch tường trên seed sc rồi đo trên seed sd."""
    k = ["scenario_id", "vu_goc", "o", "lich", "m_LA"]
    i = d[d.seed.isin(sc)].groupby(k).lt.mean().groupby(["scenario_id", "o"]).idxmax().to_list()
    return d[d.seed.isin(sd)].groupby(k)[cot].mean().loc[i].reset_index().groupby(["vu_goc", "o"])[cot].sum().unstack()


@lru_cache(maxsize=None)
def moi_cach(n: int) -> tuple[np.ndarray, np.ndarray]:
    """Mọi cách chọn lại n vụ có hoàn lại (số lần mỗi vụ được chọn) và xác suất của từng cách."""
    W = np.array([np.bincount(c, minlength=n) for c in itertools.combinations_with_replacement(range(n), n)])
    return W, np.array([math.factorial(n) / math.prod(math.factorial(int(x)) for x in w) / n ** n for w in W])


def khoang(x: np.ndarray, p: np.ndarray, muc=(0.025, 0.975)) -> tuple[float, float]:
    i = np.argsort(x, kind="stable")
    c = np.cumsum(p[i])
    return tuple(float(x[i][min(np.searchsorted(c, q - 1e-12), len(x) - 1)]) for q in muc)


def cat(P: pd.DataFrame, o: str) -> float:
    return float(100 * (1 - P[o].sum() / P.khong.sum()))


def hieu(P: pd.DataFrame, a: str, b: str) -> dict:
    """Mức cắt của a trừ của b (điểm %), khoảng 95%, phần mẫu mà hiệu ≤ 0, và hiệu khi bỏ từng vụ."""
    tu, mau, (W, p) = (P[b] - P[a]).to_numpy(), P.khong.to_numpy(), moi_cach(len(P))
    x = 100 * (W @ tu) / (W @ mau)
    lo, hi = khoang(x, p)
    return {"hieu": 100 * tu.sum() / mau.sum(), "lo": lo, "hi": hi, "p0": float(p[x <= 0].sum()),
            "bo_vu": {v: 100 * (tu.sum() - t) / (mau.sum() - m) for v, t, m in zip(P.index, tu, mau)}}


def nguong(y) -> str:
    """Khoảng giữa hai mốc s đã chạy mà hiệu đổi từ ≤ 0 sang > 0. Có đổi dấu mà hiệu giảm ở đâu đó khi s tăng thì không báo ngưỡng."""
    duong = [v > 0 for v in y]
    doi = [i for i in range(1, len(duong)) if duong[i] != duong[i - 1]]
    if not doi:
        return "mọi s" if duong[0] else "không có"
    if any(b < a for a, b in zip(y, y[1:])):
        return "không đơn điệu"
    return "–".join(f"{S[i]:g}".replace(".", ",") for i in (doi[0] - 1, doi[0]))


def nguong_mau(P: pd.DataFrame, bp: str, moc: str = "tat_thuong") -> dict[str, float]:
    """Phần mẫu bootstrap rơi vào từng loại ngưỡng."""
    W, p = moi_cach(len(P))
    Y = np.array([100 * (W @ (P[moc] - P[o]).to_numpy()) / (W @ P.khong.to_numpy()) for o in cac_o(bp)]).T
    ra: dict[str, float] = {}
    for y, q in zip(Y, p):
        ra[nguong(y)] = ra.get(nguong(y), 0.0) + float(q)
    return dict(sorted(ra.items(), key=lambda x: -x[1]))


def cac_o(bp: str) -> list[str]:
    return [S0[bp], *(f"{bp}@{s:g}" for s in S[1:])]


def nua_vu_nghe(P: pd.DataFrame, co: str, khong_nghe: str, moc: str = "tat_thuong") -> tuple[float, float]:
    """Khoảng hiệu so với moc khi đúng một nửa số vụ nghe hết và nửa kia không nghe, mọi cách chọn."""
    n = len(P)
    a, b, c, m = (P[x].to_numpy() for x in (co, khong_nghe, moc, "khong"))
    x = [100 * (c - np.where(np.isin(np.arange(n), i), a, b)).sum() / m.sum() for i in itertools.combinations(range(n), n // 2)]
    return min(x), max(x)


def _so(x: float) -> str:
    return f"{x:+.1f}".replace(".", ",")


def bao_cao(lp: str, nen: str) -> None:
    d = doc(lp, nen)
    P, P3, L = theo_vu(d), theo_vu(d, sd=(3,)), theo_vu(d, cot="loss")
    print(f"\n=== {lp}, giao dịch không vì thưởng {nen} ===")
    print("mức cắt Δ (%):", {o: round(cat(P, o), 1) for o in P if o != "khong"})
    print("mức cắt thiệt hại (%):", {o: round(cat(L, o), 1) for o in L if o != "khong"})
    for bp in ("pwrd", "tat_w40", "pwrd1000"):
        co = [o for o in cac_o(bp) if o in P]
        for o in co[1:] if bp != "pwrd" else co:
            h, h3 = hieu(P, o, "tat_thuong"), hieu(P3, o, "tat_thuong")
            bo = h["bo_vu"]
            v = min(bo, key=bo.get)
            print(f"{o:13} − bỏ thưởng: {_so(h['hieu'])} [{_so(h['lo'])}; {_so(h['hi'])}], P(≤ 0) = {100 * h['p0']:.0f}%, bỏ một vụ thấp nhất {_so(bo[v])} (vụ {v:g}), chỉ seed 3: {_so(h3['hieu'])}")
        if len(co) == 4:
            print(f"  s* của {bp}: {nguong([hieu(P, o, 'tat_thuong')['hieu'] for o in co])}; theo mẫu: " + ", ".join(f"{k} {100 * x:.0f}%" for k, x in nguong_mau(P, bp).items()))
    print("  4 trong 8 vụ nghe: PWR+D − bỏ thưởng từ {} tới {}".format(*map(_so, nua_vu_nghe(P, "pwrd@1", "pwr"))))
    T = pd.DataFrame({f"tat_w40 s={s:g}": {f"pwrd s={r:g}": _so(hieu(P, a, b)["hieu"]) for r, a in zip(S, cac_o("pwrd"))} for s, b in zip(S, cac_o("tat_w40"))})
    print("PWR+D trừ (bỏ thưởng + cảnh báo), từng cặp s:\n" + T.to_string())
    k = ["scenario_id", "vu_goc", "o", "lich", "m_LA"]
    i = d[d.seed.isin((0, 1))].groupby(k).lt.mean().groupby(["scenario_id", "o"]).idxmax().to_list()
    print("số kịch bản (trên 30) chọn nuôi tường:", pd.DataFrame(i, columns=k).query("lich == 400").groupby("o").size().to_dict())


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    if "--gom" in sys.argv:
        pd.concat([doc_tho(lp, nen).assign(lp=lp, nen=nen) for lp in LP for nen in NEN]).to_csv(GON, index=False, float_format="%.7g")
    for nen in NEN:
        for lp in LP:
            bao_cao(lp, nen)

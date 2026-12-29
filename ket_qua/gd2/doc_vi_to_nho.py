"""Chia vốn nạn nhân theo ví to nhỏ của vụ thật có đổi kết quả không, so với mười ví bằng nhau (34% giao dịch không vì thưởng).

Kẻ tấn công chọn cỡ tường và lịch tường như `doc_ti_le_nghe.py`: chọn trên seed 0-1, đo trên seed 2-3. Mỗi cách chia ví có Δ không phòng thủ riêng làm
mẫu số. Hai cách chia dùng chung hệ số chi phí vốn. Khoảng 95% của phần chênh chọn lại cùng một bộ vụ cho cả hai cách chia.

Ở p = 0,5 mỗi ví nghe với xác suất một nửa, nên phần vốn nghe của từng lượt xa 50% (vụ 21 chỉ có một ví: 0% hoặc 100%). Hai seed đo có hai
tập ví nghe bù nhau, nên trung bình của chúng đúng 50%. Không suy ra gì cho 80%.

Dùng: python ket_qua/gd2/doc_vi_to_nho.py   (thư mục 04_clmm_simulator); --gom dựng lại vi_to_nho_gon.csv từ CSV thô của lưới.
"""
import sys
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import doc_ti_le_nghe as N  # noqa: E402

G, GON, NEN = N.G, D / "vi_to_nho_gon.csv", "34%"
FILE = ["D_vi_lich", "D_vi_lich_nghe", "D_vi_nuoi", "D_vi_nuoi_nghe"]
CO_CANH_BAO = ["tat_w40@0.5", "tat_w40@1", "pwrd@0.5", "pwrd@1"]
O = ["khong", "tat_thuong", "pwr", *CO_CANH_BAO]


def o_va_lich(kieu: str, bp: str) -> tuple[str, int]:
    if "_vi" not in kieu:
        raise ValueError(f"{kieu}: không phải kiểu _vi (ví to nhỏ)")
    return N.o_va_lich(kieu.replace("_vi", ""), bp)


def doc_tho(lp: str) -> pd.DataFrame:
    ra = []
    for f in FILE:
        kieu = f"{N.GOC}{N.LP[lp]}{'_nuoi400' if 'nuoi' in f else ''}_vi{'_nghe50' if 'nghe' in f else ''}"
        y = G.doc_that(kieu, [f"tomtat_tn_{f}{G.TN}"])
        o = [o_va_lich(kieu, b) for b in y.bp]
        ra.append(y.assign(o=[a for a, _ in o], lich=[b for _, b in o])[N.COT])
    d = pd.concat(ra, ignore_index=True)
    N.kiem_du(d)
    if set(d.o) != set(O) or d.groupby("o").lich.nunique().ne(2).any():
        raise ValueError(f"thiếu ô: {sorted(set(O) - set(d.o))}")
    return d


def chenh(Pv: pd.DataFrame, Pb: pd.DataFrame, a: str, b: str) -> dict:
    """(a hơn b khi ví to nhỏ) trừ (a hơn b khi ví bằng nhau), điểm %, khoảng 95% chọn lại chung một bộ vụ."""
    if list(Pv.index) != list(Pb.index):
        raise ValueError("hai cách chia ví không cùng bộ vụ")
    W, p = N.moi_cach(len(Pv))
    x = sum(dau * 100 * (W @ (P[b] - P[a]).to_numpy()) / (W @ P.khong.to_numpy()) for dau, P in ((1, Pv), (-1, Pb)))
    lo, hi = N.khoang(x, p)
    return {"hieu": N.hieu(Pv, a, b)["hieu"] - N.hieu(Pb, a, b)["hieu"], "lo": lo, "hi": hi}


def phan_von_nghe() -> pd.DataFrame:
    """Phần vốn nghe cảnh báo của từng lượt ở p = 0,5, tính bằng đúng hàm của mô phỏng."""
    from agents.nghe import von_nghe
    from scenarios.quet_tn_that import cau_hinh_bien_the, cfg_kieu, kich_ban, vu_goc
    kieu, bt, ra = f"{N.GOC}_vi_nghe50", "f001_sau045_that", []
    for v in kich_ban():
        cfg = {**cau_hinh_bien_the(v, bt), **cfg_kieu(v, kieu, bt)}
        ra += [{"scenario_id": v["id"], "vu_goc": vu_goc(v["id"], kieu), "seed": s, "von": von_nghe({**cfg, "scenario_id": v["id"]}, s)} for s in range(4)]
    return pd.DataFrame(ra)


def _khoang(z: dict) -> str:
    return f"{N._so(z['hieu'])} [{N._so(z['lo'])}; {N._so(z['hi'])}]"


def bao_cao(lp: str, d: pd.DataFrame) -> None:
    b = N.doc(lp, NEN)
    b = b[b.o.isin(O)]
    Pv, Pb = N.theo_vu(d), N.theo_vu(b)
    print(f"\n=== {lp}, giao dịch không vì thưởng {NEN} ===")
    print(f"Δ khi không phòng thủ, ví to nhỏ / ví bằng nhau: {Pv.khong.sum() / Pb.khong.sum():.3f}; từng vụ:", (Pv.khong / Pb.khong).round(2).to_dict())
    for o in O[1:]:
        s = f"{o:12} cắt {N.cat(Pv, o):5.1f}% (ví bằng nhau {N.cat(Pb, o):5.1f}%)"
        if o in CO_CANH_BAO:
            h = N.hieu(Pv, o, "tat_thuong")
            v = min(h["bo_vu"], key=h["bo_vu"].get)
            s += f"; − bỏ thưởng: {_khoang(h)}, bỏ vụ {v:g}: {N._so(h['bo_vu'][v])}; ví bằng nhau {_khoang(N.hieu(Pb, o, 'tat_thuong'))}; chênh {_khoang(chenh(Pv, Pb, o, 'tat_thuong'))}"
        print(s)


if __name__ == "__main__":
    if "--gom" in sys.argv:
        pd.concat([doc_tho(lp).assign(lp=lp) for lp in N.LP]).to_csv(GON, index=False, float_format="%.7g")
    x = phan_von_nghe()
    print("Phần vốn nghe từng lượt ở p = 0,5 (%), trung bình các kịch bản của vụ, seed 0-3:")
    print((100 * x.groupby(["vu_goc", "seed"]).von.mean().unstack()).round(0).to_string())
    print("phân vị 0, 25, 50, 75, 100 trên 120 lượt:", (100 * x.von.quantile([0, 0.25, 0.5, 0.75, 1])).round(0).tolist())
    a = pd.read_csv(GON)
    for lp in N.LP:
        bao_cao(lp, a[a.lp == lp])

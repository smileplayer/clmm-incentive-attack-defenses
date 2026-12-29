"""Tỉ trọng k của tường trong tick tường lúc dựng xong, 8 vụ còn tường lúc rút. Mệnh đề về cờ của PWR+D cần k ≥ 1 - 1/D, tức 0,99 với D = 100.

Tường: lô một tick đã rút trước khi giá rời tick hoặc của kẻ tấn công (như do_manh_tuong.py). Nạn nhân: lô một tick còn kẹt. Khác: mọi lô rộng hơn
một tick phủ tick tường. "Dựng xong" là lần đầu tường đạt 90% cỡ lúc rút. Tính ở từng giây có lệnh nạp hoặc rút.
k_cung_chu cộng thêm lô 2–9 tick của ví kẻ tấn công hoặc của ví đã có lô tường tính tới lúc dựng xong. Các lô còn lại chưa rõ của ai, nên k_moi_lo_hep là tỉ trọng nếu mọi lô dưới 10 tick, trừ nạn nhân, đều là của người dựng tường. phan_gia là phần
thanh khoản (mọi độ rộng) đã đứng trên 168 giờ, tức mẫu số của tỉ số r trong nhánh cỡ của PLD.

Dùng: python ket_qua/that/phan_ung_lp/do_ti_trong_tuong.py   (thư mục 04_clmm_simulator; cần dữ liệu vị thế ngoài repo như do_manh_tuong.py). Ra ti_trong_tuong.csv.
"""
import importlib.util
import sys
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parent


def _nap(ten: str, f: Path):
    sp = importlib.util.spec_from_file_location(ten, f)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _dung(lo: list[tuple], t: float) -> float:
    return sum(x for a, b, x in lo if a <= t and (b is None or b > t))


def vi_dung_tuong(tuong: list[tuple], ke: set, t: float) -> set:
    """Ví kẻ tấn công cộng các ví đã nạp lô tường tính tới giây t. Mỗi lô là (ví, giây nạp, giây rút hoặc None, L)."""
    return ke | {o for o, a, _, _ in tuong if a <= t}


def luc_dung_xong(tuong: list[tuple], khac: list[tuple], nan_nhan: list[tuple], L_tuong: float, phan: float = 0.9,
                  khac_hep: list[tuple] = (), cung_chu: list[tuple] = (), H: float = 168) -> dict:
    """Mỗi lô là (giây nạp tính từ t_m, giây rút hoặc None, L)."""
    t = next(t for t in sorted({a for a, _, _ in tuong if a >= 0}) if _dung(tuong, t) >= phan * L_tuong)
    w, r, n = (_dung(x, t) for x in (tuong, khac, nan_nhan))
    return {"gio_dung_xong": t / 3600, "tuong": w / L_tuong, "khac": r / L_tuong, "nan_nhan": n / L_tuong, "k": w / (w + r + n), "k_khong_nan_nhan": w / (w + r),
            "k_cung_chu": (w + _dung(cung_chu, t)) / (w + r + n), "k_moi_lo_hep": (w + _dung(khac_hep, t)) / (w + r + n), "phan_gia": sum(_dung([y for y in x if y[0] < t - H * 3600], t) for x in (tuong, khac, nan_nhan)) / (w + r + n)}


if __name__ == "__main__":
    sys.path.insert(0, str(D.parents[2]))
    dmt, rp = _nap("do_manh_tuong", D / "do_manh_tuong.py"), _nap("rut_phan_phoi", D.parent / "wall_an_theo/rut_phan_phoi.py")
    m = pd.read_csv(D / "manh_tuong_v2.csv").drop_duplicates("vu").set_index("vu")
    ra = []
    for V in rp.doc_vu():
        if V["vu"] not in (4, 7, 8, 16, 20, 21, 22, 23):
            continue
        tl, tm, r = V["tl"], int(V["t_m"]), m.loc[V["vu"]]
        d = dmt.doc_vi_the(V["pool"])
        d = d[(d.tickLower <= tl) & (tl < d.tickUpper) & (d.ts <= int(r.t_roi))]
        ke = {a.lower() for a in V["attackers"]}
        mot = (d.tickUpper - d.tickLower) == 1
        chu = d.groupby("id").owner.first().str.lower()
        rong = d.groupby("id")[["tickLower", "tickUpper"]].first().diff(axis=1).tickUpper
        lo = {b: [(i, a - tm, None if c is None else c - tm, x) for i, a, c, x in dmt.cat_manh(d[mot == b])] for b in (True, False)}
        la_tuong = [x[2] is not None or chu[x[0]] in ke for x in lo[True]]
        bo = [x[1:] for x, y in zip(lo[True], la_tuong) if y], [x[1:] for x in lo[False]], [x[1:] for x, y in zip(lo[True], la_tuong) if not y], float(r.L_tuong)
        vi = vi_dung_tuong([(chu[x[0]], *x[1:]) for x, y in zip(lo[True], la_tuong) if y], ke, 3600 * luc_dung_xong(*bo)["gio_dung_xong"])
        hep = [x for x in lo[False] if rong[x[0]] < 10]
        ra.append({"vu": V["vu"], **luc_dung_xong(*bo, khac_hep=[x[1:] for x in hep], cung_chu=[x[1:] for x in hep if chu[x[0]] in vi])})
    kq = pd.DataFrame(ra).sort_values("vu").round({c: 4 for c in ("gio_dung_xong", "tuong", "khac", "nan_nhan", "k", "k_khong_nan_nhan", "k_cung_chu", "k_moi_lo_hep")})
    kq.to_csv(D / "ti_trong_tuong.csv", index=False)
    print(kq.to_string(index=False))

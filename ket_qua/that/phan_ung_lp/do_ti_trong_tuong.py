"""Tỉ trọng k của tường trong tick tường lúc dựng xong, 8 vụ còn tường lúc rút. Mệnh đề về cờ của PWR+D cần k ≥ 1 - 1/D, tức 0,99 với D = 100.

Tường: lô một tick đã rút trước khi giá rời tick hoặc của kẻ tấn công (như do_manh_tuong.py). Nạn nhân: lô một tick còn kẹt. Khác: mọi lô rộng hơn
một tick phủ tick tường. "Dựng xong" là lần đầu tường đạt 90% cỡ lúc rút. Tính ở từng giây có lệnh nạp hoặc rút.

Dùng: python ket_qua/that/phan_ung_lp/do_ti_trong_tuong.py   (thư mục journal_sim; cần dữ liệu vị thế ngoài repo như do_manh_tuong.py). Ra ti_trong_tuong.csv.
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


def luc_dung_xong(tuong: list[tuple], khac: list[tuple], nan_nhan: list[tuple], L_tuong: float, phan: float = 0.9) -> dict:
    """Mỗi lô là (giây nạp tính từ t_m, giây rút hoặc None, L)."""
    t = next(t for t in sorted({a for a, _, _ in tuong if a >= 0}) if _dung(tuong, t) >= phan * L_tuong)
    w, r, n = (_dung(x, t) for x in (tuong, khac, nan_nhan))
    return {"gio_dung_xong": t / 3600, "tuong": w / L_tuong, "khac": r / L_tuong, "nan_nhan": n / L_tuong, "k": w / (w + r + n), "k_khong_nan_nhan": w / (w + r)}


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
        lo = {b: [(i, a - tm, None if c is None else c - tm, x) for i, a, c, x in dmt.cat_manh(d[mot == b])] for b in (True, False)}
        la_tuong = [x[2] is not None or chu[x[0]] in ke for x in lo[True]]
        ra.append({"vu": V["vu"], **luc_dung_xong([x[1:] for x, y in zip(lo[True], la_tuong) if y], [x[1:] for x in lo[False]],
                                                  [x[1:] for x, y in zip(lo[True], la_tuong) if not y], float(r.L_tuong))})
    kq = pd.DataFrame(ra).sort_values("vu").round(4)
    kq.to_csv(D / "ti_trong_tuong.csv", index=False)
    print(kq.to_string(index=False))

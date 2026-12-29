"""Tỉ trọng vốn của 10 ví nạn nhân ở 8 vụ còn tường lúc rút, cho khóa `victim_ti_trong` của lưới sát thật.

Lấy các ví còn thanh khoản kẹt lúc giá sập (L_true > 0), xếp giảm dần; hơn 10 ví thì gộp phần đuôi vào ví thứ 10, thiếu thì thêm 0.
File ra chỉ có tỉ trọng, không có địa chỉ ví.

Dùng: python ket_qua/that/phan_ung_lp/do_ti_trong_vi.py <thiet_hai_rut_ho.csv>   (cột vu, L_true; nằm ở 03_empirical/data_integrity, ngoài repo). Ra ti_trong_vi.json.
"""
import csv
import json
import sys
from pathlib import Path

D = Path(__file__).resolve().parent
SO_VI = 10


def ti_trong(L: list[float], n: int = SO_VI) -> list[float]:
    L = sorted((x for x in L if x > 0), reverse=True)
    if not L:
        raise ValueError("vụ không có ví nào còn thanh khoản kẹt")
    x = L[:n - 1] + [sum(L[n - 1:])] if len(L) > n else L + [0.0] * (n - len(L))
    return [y / sum(x) for y in x]


if __name__ == "__main__":
    sys.path.insert(0, str(D.parents[2]))
    from scenarios.quet_tn_that import kich_ban, vu_goc
    with open(sys.argv[1], encoding="utf-8", newline="") as f:
        ds = list(csv.DictReader(f))
    vu = sorted({int(vu_goc(v["id"], "that_v2_2chieu_gx")) for v in kich_ban()})
    ra = {v: ti_trong([float(d["L_true"]) for d in ds if int(d["vu"]) == v]) for v in vu}
    (D / "ti_trong_vi.json").write_text(json.dumps(ra, indent=1) + "\n", encoding="utf-8")
    print({v: [round(y, 4) for y in x] for v, x in ra.items()})

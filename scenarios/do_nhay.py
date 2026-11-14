from __future__ import annotations

import argparse
import warnings
from pathlib import Path

import pandas as pd

from scenarios.batch import chay

RA = Path("ket_qua/do_nhay")
THU_MUC = {"goc": Path("ket_qua/rq1_tohop")}


def kiem_dinh(ten: str, vao: Path) -> pd.DataFrame:
    from metrics.chay_rq1 import tom_tat_thu_muc
    from metrics.validate import validate_rq1
    tt = tom_tat_thu_muc(vao)
    kd = validate_rq1(tt)
    tt.to_csv(RA / f"tomtat_{ten}.csv", index=False, encoding="utf-8-sig")
    kd.to_csv(RA / f"kiemdinh_{ten}.csv", index=False, encoding="utf-8-sig")
    return kd


def main(seeds: int, bien_the: list[str]) -> pd.DataFrame:
    warnings.filterwarnings("ignore")
    RA.mkdir(parents=True, exist_ok=True)
    cot = {}
    for ten in ["goc", *bien_the]:
        vao = THU_MUC.get(ten, RA / f"rq1_{ten}")
        if ten != "goc":
            chay(seeds, vao, bien_the=ten)
        kd = kiem_dinh(ten, vao)
        cot[ten] = kd.set_index("dau_hieu")[["ty_le_mo_phong", "ket_qua"]]
    bang = pd.concat(cot, axis=1)
    bang.to_csv(RA / "so_sanh.csv", encoding="utf-8-sig")
    return bang


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--bien_the", nargs="+", default=["vol", "vol_prep", "vol_post", "f001"])
    a = ap.parse_args()
    print(main(a.seeds, a.bien_the).to_string())

from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd

from metrics.gd3 import (L_nen_tuong, bang_gd3, bang_gon_gd3, chon_w_A_toi_uu, chuan_bi, doi_chieu, so_sanh_wA,
                         ty_le_von_wA_giai_tich)


def chay_nen(bo_qua: set[str] = frozenset()) -> pd.DataFrame:
    from scenarios.quet_gd3 import cau_hinh_gd3, to_hop_gd3
    from scenarios.run import run_frame
    return pd.DataFrame([dict(scenario_id=v["id"], **L_nen_tuong(run_frame(cau_hinh_gd3(v, 0.0, 0, "omniscient"), 0)))
                         for v in to_hop_gd3() if v["id"] not in bo_qua])


def nen_day_du(f_nen: Path) -> pd.DataFrame:
    cu = pd.read_csv(f_nen) if f_nen.exists() else pd.DataFrame(columns=["scenario_id"])
    moi = chay_nen(set(cu["scenario_id"]))
    return cu if moi.empty else pd.concat([cu, moi], ignore_index=True)


def main(gd3: str = "ket_qua/gd3", B: int = 2000, hau_to: str = "") -> list[Path]:
    if hau_to:
        import scenarios.quet_gd3 as q
        q.BIEN_THE_GD3 = hau_to.lstrip("_")
    d = Path(gd3)
    ra = d / f"bang{hau_to}"
    ra.mkdir(parents=True, exist_ok=True)
    tt = chuan_bi(pd.read_csv(d / f"tomtat{hau_to}.csv"))
    t0 = time.time()
    dai = bang_gd3(tt, B=B)
    print(f"bảng so cặp: {time.time() - t0:.0f} s")
    gon = bang_gon_gd3(dai)
    f_nen = ra / "nen_tuong.csv"
    nen = nen_day_du(f_nen)
    out = {"danh_doi": dai, "gon": gon, "nen_tuong": nen, "doi_chieu_giai_tich": doi_chieu(gon, nen)}
    f_wa = d / f"tomtat_wA{hau_to}.csv"
    if f_wa.exists():
        wa = pd.read_csv(f_wa)
        out["wA_trung_vi"] = (wa.groupby(["scenario_id", "k", "victim_type", "alpha", "w0", "w_A"])
                              [["von_victim", "dc_excess", "vl_lai_tien", "do_sap", "w_victim"]].median().reset_index())
        mot = chuan_bi(wa[wa["w_A"] == 1])
        out["gon_wA1"] = bang_gon_gd3(bang_gd3(mot, B=B))
        for cach, hau in (("trung_vi", ""), ("theo_seed", "_theo_seed")):
            opt = chuan_bi(chon_w_A_toi_uu(wa, cach=cach))
            dai_wa = bang_gd3(opt, B=B)
            gon_wa = bang_gon_gd3(dai_wa)
            gon_wa["ty_le_von_giai_tich_wA"] = [ty_le_von_wA_giai_tich(k) for k in gon_wa["k"]]
            gon_wa = gon_wa.merge(opt.groupby(["scenario_id", "victim_type", "alpha", "w0"])["w_A_toi_uu"]
                                  .agg(lambda x: x.mode().iloc[0]).reset_index(), on=["scenario_id", "victim_type",
                                                                                     "alpha", "w0"], how="left")
            out["wA_toi_uu" + hau], out["danh_doi_wA" + hau], out["gon_wA" + hau] = opt, dai_wa, gon_wa
        out["so_sanh_wA"] = so_sanh_wA(out["gon_wA1"], out["gon_wA"])
    files = []
    for ten, bang in out.items():
        f = ra / f"{ten}.csv"
        bang.to_csv(f, index=False)
        files.append(f)
    return files


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gd3", default="ket_qua/gd3")
    ap.add_argument("--B", type=int, default=2000)
    ap.add_argument("--nhanh", action="store_true")
    ap.add_argument("--hau_to", default="", help="vd _f001: đọc tomtat_f001.csv / tomtat_wA_f001.csv, ghi vào bang_f001/")
    a = ap.parse_args()
    for f in main(a.gd3, 200 if a.nhanh else a.B, a.hau_to):
        print(f)

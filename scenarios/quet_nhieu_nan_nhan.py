from __future__ import annotations

import argparse
import csv
import json
import time
import warnings
from pathlib import Path

from scenarios import quet_gd2
from scenarios.batch import FILE_TO_HOP

N_NAN_NHAN = [1, 2, 4, 8]
BIEN_PHAP_NN = {k: quet_gd2.BIEN_PHAP[k] for k in ("khong", "cap50", "cap05", "warn15", "warn40", "dyncap")}
LOAI_VICTIM = quet_gd2.LOAI_VICTIM
KHOA = ["scenario_id", "n_victims_cfg", "bp", "victim_type", "seed"]


def do_tre_vao(n: int) -> int:
    return max(1, 30 // n)


def dong_voi_cfg(vu: dict, bp: str, victim: str, seed: int, extra: dict, bang: dict,
                 he_so: float | None = None) -> dict:
    """he_so: None = không dùng c_V gộp, không thêm cột; số = nhân c_V của nạn nhân thích nghi."""
    goc, goc_run, chi = quet_gd2.cau_hinh, quet_gd2.run_frame, []

    def run_ghi(cfg, sd, *a, **k):
        df = goc_run(cfg, sd, *a, **k)
        chi.append(float(df.attrs["meta"]["arb_da_chi"]))
        return df

    quet_gd2.cau_hinh = lambda v: {**goc(v), **extra, **({} if he_so is None else {quet_gd2.COT_C_V_GOP: he_so})}
    quet_gd2.run_frame = run_ghi
    try:
        r = quet_gd2.dong_ket_qua(vu, bp, victim, seed, None, bang)
    finally:
        quet_gd2.cau_hinh, quet_gd2.run_frame = goc, goc_run
    r["arb_da_chi"] = chi[-1]
    r["loi_them_tong"] = r["dc_excess"] + r["dc_farm_pnl"]
    r["L_victim_tong"] = r["LV_chia_LA"] * r["L_A"]
    return r if he_so is None else {**r, quet_gd2.COT_C_V_GOP: he_so}


def danh_sach_viec(seeds: int, nhanh: bool = False) -> list[tuple]:
    ds = json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))
    if nhanh:
        ds, seeds = ds[:2], 2
    return [(vu, n, bp, vt, sd) for vu in ds for n in N_NAN_NHAN for bp in BIEN_PHAP_NN
            for vt in LOAI_VICTIM for sd in range(seeds)]


def chay(seeds: int, out: Path, nhanh: bool = False, c_V_gop: bool = False) -> None:
    warnings.filterwarnings("ignore")
    out.parent.mkdir(parents=True, exist_ok=True)
    da_co, cot = set(), None
    if out.exists() and out.stat().st_size > 0:
        with out.open(encoding="utf-8", newline="") as f:
            rd = csv.DictReader(f)
            cot = rd.fieldnames
            da_co = {tuple(row[k] for k in KHOA) for row in rd}
        quet_gd2.kiem_noi_tiep(out, cot or [], c_V_gop)
    viec = [v for v in danh_sach_viec(seeds, nhanh) if (v[0]["id"], str(v[1]), v[2], v[3], str(v[4])) not in da_co]
    print(f"[nhieu_nn] {len(da_co)} lượt đã có, còn {len(viec)} lượt → {out}")
    t0 = time.time()
    ti_so: dict[str, float] = {}
    with out.open("a", encoding="utf-8", newline="") as f:
        w = None
        for i, (vu, n, bp, vt, sd) in enumerate(viec):
            h = None
            if c_V_gop:
                h = 1.0
                if vt != "omniscient":
                    if vu["id"] not in ti_so:
                        ti_so[vu["id"]] = quet_gd2.ti_so_kich_ban(vu)
                    h = ti_so[vu["id"]]
            r = dong_voi_cfg(vu, bp, vt, sd, {"n_victims": n, "victim_delay": do_tre_vao(n)}, BIEN_PHAP_NN, h)
            r["n_victims_cfg"], r["victim_delay"] = n, do_tre_vao(n)
            if w is None:
                cot = cot or list(r)
                w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
                if f.tell() == 0:
                    w.writeheader()
            w.writerow(r)
            f.flush()
            if (i + 1) % 100 == 0 or i == len(viec) - 1:
                da = time.time() - t0
                print(f"{i + 1}/{len(viec)} · {da:.0f}s · còn ≈ {da / (i + 1) * (len(viec) - i - 1) / 60:.1f} phút")
    print(f"Xong → {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--out", default=None)
    ap.add_argument("--nhanh", action="store_true")
    ap.add_argument("--c_V_gop", action="store_true",
                    help="nhân c_V của nạn nhân thích nghi với tỉ số khối lượng gộp / khối lượng farmer của kịch bản; file ra thêm đuôi _cVgop")
    a = ap.parse_args()
    mac_dinh = f"ket_qua/gd2/tomtat_nhieu_nn{'_cVgop' if a.c_V_gop else ''}.csv"
    chay(a.seeds, Path(a.out or (mac_dinh.replace(".csv", "_nhanh.csv") if a.nhanh else mac_dinh)), a.nhanh, a.c_V_gop)

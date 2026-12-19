from __future__ import annotations

import argparse
import csv
import time
import warnings
from pathlib import Path

import pandas as pd

from scenarios.batch import cau_hinh, to_hop_rq1
from scenarios.hieu_chinh import LV_chia_LA, do_sap
from scenarios.hieu_chinh_V import ti_so_V_gop
from scenarios.quet_gd2 import BIEN_PHAP, COT_C_V_GOP, kiem_noi_tiep, loi_nhuan_dia_chi
from scenarios.run import run_frame

DO_SAU = [None, 1e4, 1e5, 1e6, 1e8]
BG_NHAN = [1.0, 0.3, 0.1]
BP = ["khong", "cap50", "cap05", "warn15", "warn40", "dyncap", "delay168"]
VICTIM = ["omniscient", "adaptive"]
KHOA = ["do_sau", "bg_nhan", "bp", "victim_type", "vu", "seed"]


def cau_hinh_san(vu: dict, do_sau, bg_nhan: float) -> dict:
    cfg = cau_hinh(vu)
    cfg["bg_size"] *= bg_nhan
    if do_sau is not None:
        cfg["san_ngoai"] = {"do_sau": do_sau, "vol_prep": 0.0}
    return cfg


def mot_luot(vu: dict, do_sau, bg_nhan: float, bp: str, victim: str, seed: int, he_so: float | None = None) -> dict:
    """he_so: None = không dùng c_V gộp, không thêm cột; số = nhân c_V của nạn nhân thích nghi."""
    cfg = cau_hinh_san(vu, do_sau, bg_nhan)
    cfg.update(victim_type=victim, defense=BIEN_PHAP[bp])
    if he_so is not None:
        cfg[COT_C_V_GOP] = he_so
    df = run_frame(cfg, seed)
    m = df.attrs["meta"]
    st = df[df.kind == "step"].groupby("t").last()
    tr = m["t_rut"]
    pha = st.loc[m["t_m"]:(tr - 1 if tr is not None else None)]
    sw = df[df.kind == "swap"]
    r = loi_nhuan_dia_chi(df)
    return dict(do_sau="ghim" if do_sau is None else do_sau, bg_nhan=bg_nhan, bp=bp, victim_type=victim, vu=vu["id"],
                seed=seed, k=m["k"], ty_trong_tuong=float((pha.tick_after == m["wall_tick"]).mean()),
                vol_farmer=float(sw[sw.role == "farmer"].amount1.clip(lower=0).sum()),
                LV_chia_LA=LV_chia_LA(df) if tr is not None else float("nan"),
                loi_tang_them=r["dc_excess"] + r["dc_farm_pnl"], dc_excess=r["dc_excess"],
                do_sap=do_sap(df) if tr is not None else float("nan"),
                tro_cap=float(df[df.kind == "subsidy"].amount1.sum()),
                **({} if he_so is None else {COT_C_V_GOP: he_so}))


def tom_tat(d: pd.DataFrame) -> None:
    k = d[d.bp == "khong"]
    print(k.groupby(["victim_type", "do_sau", "bg_nhan"]).agg(
        giu_gia=("ty_trong_tuong", "median"), vol_farmer=("vol_farmer", "median"), LV_LA=("LV_chia_LA", "median"),
        loi=("loi_tang_them", "median"), sap=("do_sap", "median")).round(3).to_string())
    goc = k.set_index(["do_sau", "bg_nhan", "victim_type", "vu", "seed"])["loi_tang_them"]
    x = d.join(goc.rename("goc"), on=["do_sau", "bg_nhan", "victim_type", "vu", "seed"])
    g = x.groupby(["victim_type", "do_sau", "bg_nhan", "bp"])
    mau = g["goc"].mean()
    pct = (100 * (g["loi_tang_them"].mean() / mau.where(mau.abs() > 1.0) - 1)).unstack("bp")
    print("\n% thay đổi lợi tăng thêm so với khong (tỷ số trung bình):")
    print(pct[[b for b in BP if b in pct]].round(0).to_string())


def chay(seeds: int, out: Path, nhanh: bool = False, c_V_gop: bool = False) -> None:
    ds, sau, bg, bp = to_hop_rq1(), DO_SAU, BG_NHAN, BP
    if nhanh:
        ds, sau, bg, bp, seeds = ds[:3], [None, 1e5], [1.0, 0.1], ["khong", "cap05"], 1
    da_co = set()
    if out.exists() and out.stat().st_size > 0:
        with out.open(encoding="utf-8", newline="") as f:
            rd = csv.DictReader(f)
            da_co = {tuple(r[c] for c in KHOA) for r in rd}
        kiem_noi_tiep(out, rd.fieldnames, c_V_gop)
    viec = [(vu, s_, b_, p_, v_, sd) for s_ in sau for b_ in bg for p_ in bp for v_ in VICTIM for vu in ds
            for sd in range(seeds)
            if ("ghim" if s_ is None else str(s_), str(b_), p_, v_, vu["id"], str(sd)) not in da_co]
    t0 = time.time()
    ti_so: dict[tuple, float] = {}
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8", newline="") as f:
        w = None
        for i, (vu, s_, b_, p_, v_, sd) in enumerate(viec):
            h = None
            if c_V_gop:
                h = 1.0
                if v_ != "omniscient":
                    kb = (vu["id"], s_, b_)
                    if kb not in ti_so:
                        ti_so[kb] = ti_so_V_gop(cau_hinh_san(vu, s_, b_))
                    h = ti_so[kb]
            dong = mot_luot(vu, s_, b_, p_, v_, sd, h)
            if w is None:
                w = csv.DictWriter(f, fieldnames=list(dong))
                if f.tell() == 0:
                    w.writeheader()
            w.writerow(dong)
            f.flush()
            if (i + 1) % 200 == 0 or i + 1 == len(viec):
                tb = (time.time() - t0) / (i + 1)
                print(f"{i + 1}/{len(viec)}, {tb:.2f} s/lượt, còn ~{tb * (len(viec) - i - 1) / 60:.0f} phút", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--nhanh", action="store_true", help="3 vụ × 1 seed × (ghim, 1e5) × bg {1; 0,1} × (khong, cap05)")
    ap.add_argument("--tom_tat", action="store_true", help="chỉ in bảng từ file đã có")
    ap.add_argument("--out", default=None)
    ap.add_argument("--c_V_gop", action="store_true",
                    help="nhân c_V của nạn nhân thích nghi với tỉ số khối lượng gộp / khối lượng farmer của kịch bản; file ra thêm đuôi _cVgop")
    a = ap.parse_args()
    warnings.filterwarnings("ignore")
    out = Path(a.out or (f"ket_qua/gd2/tomtat_san{'_cVgop' if a.c_V_gop else ''}{'_nhanh' if a.nhanh else ''}.csv"))
    if not a.tom_tat:
        chay(a.seeds, out, a.nhanh, a.c_V_gop)
    tom_tat(pd.read_csv(out))
    print(f"→ {out}")

from __future__ import annotations

import argparse
import os
import itertools
import json
import time
from pathlib import Path

import pandas as pd

from scenarios.run import THU_MUC_CONFIG, nap_config, run_frame

MUC = {
    "L_A": [2e8, 4e8, 8e8],
    "k": [0.64, 0.80, 0.95],
    "sigma": [0.005, 0.01, 0.02],
    "Q": [12000, 24000, 48000],
    "bg_band": [0.15, 0.25, 0.40],
    "attacker_inventory": [15000, 25000, 40000],
}
FILE_TO_HOP = THU_MUC_CONFIG / "rq1_tohop.json"
MUC_KIEM = {
    "L_A": [3e8, 5e8, 6.5e8],
    "k": [0.70, 0.75, 0.90],
    "sigma": [0.0075, 0.015, 0.0175],
    "Q": [18000, 30000, 36000],
    "bg_band": [0.20, 0.30, 0.35],
    "attacker_inventory": [20000, 30000, 35000],
}


def mang_L27() -> list[tuple[int, ...]]:
    return [(a, b, c, (a + b + c) % 3, (a + 2 * b) % 3, (b + 2 * c) % 3)
            for a, b, c in itertools.product(range(3), repeat=3)]


def ap_k(cfg: dict) -> dict:
    cfg = dict(cfg)
    k = cfg.pop("k")
    cfg["c_V"] = k * cfg["fee"] * cfg["n_farmers"] * cfg["Q"] / cfg["L_A"]
    cfg["k"] = k
    return cfg


def to_hop_rq1(muc: dict | None = None, tien_to: str = "") -> list[dict]:
    muc = MUC if muc is None else muc
    ten = list(muc)
    vu = []
    for i, dong in enumerate(mang_L27()):
        vu.append({"id": f"{tien_to}L27_{i:02d}", "subsidy_form": "linear",
                   **{t: muc[t][m] for t, m in zip(ten, dong)}})
    for j, m in enumerate([1, 0, 2]):
        vu.append({"id": f"{tien_to}LOG_{j}", "subsidy_form": "log", **{t: muc[t][m] for t in ten}})
    return vu


def cau_hinh(vu: dict, goc: dict | None = None) -> dict:
    ten = os.environ.get("MP_BIEN_THE", "goc")
    if goc is None and ten != "goc":
        return cau_hinh_bien_the(vu, ten)
    cfg = dict(goc if goc is not None else nap_config("co_so"))
    cfg.update({k: v for k, v in vu.items() if k != "id"})
    cfg["scenario_id"] = vu["id"]
    return ap_k(cfg)


BIEN_THE = {
    "goc": {},
    "vol": {"vol_prep": "vol_pre", "vol_post": "vol_pre"},
    "vol_prep": {"vol_prep": "vol_pre"},
    "vol_post": {"vol_post": "vol_pre"},
    "f001": {"fee": 0.0001, "sigma_nhan": 0.04},
    "nen_that": {"dat": {"bg_sigma": 1.7}, "nhan": {"bg_rate": 25, "bg_size": 0.04}},
    # Dòng nền theo độ sâu (05_cai_tien_maybe/dong_nen, 07/12/2026): phép thử độ bền cho E1/E2, không phải cấu hình chính.
    "f001_sau045": {"fee": 0.0001, "sigma_nhan": 0.04, "dat": {"bg_do_sau_beta": 0.45}},
    "f001_sau070": {"fee": 0.0001, "sigma_nhan": 0.04, "dat": {"bg_do_sau_beta": 0.70}},
    "f001_sau100": {"fee": 0.0001, "sigma_nhan": 0.04, "dat": {"bg_do_sau_beta": 1.00}},
    "f001_nen45": {"fee": 0.0001, "sigma_nhan": 0.04, "dat": {"bg_sau_sap": 0.45}},
    # ghép dòng nền theo độ sâu β = 0,45 với cỡ lệnh đuôi nặng như log BSC
    "f001_sau045_that": {"fee": 0.0001, "sigma_nhan": 0.04, "dat": {"bg_do_sau_beta": 0.45, "bg_sigma": 1.7},
                         "nhan": {"bg_rate": 25, "bg_size": 0.04}},
}


def cau_hinh_bien_the(vu: dict, ten: str = "goc") -> dict:
    bt = BIEN_THE[ten]
    goc = nap_config("co_so")
    vu = dict(vu)
    if "fee" in bt:
        goc["fee"] = bt["fee"]
    if "sigma_nhan" in bt:
        vu["sigma"] = vu.get("sigma", goc["sigma"]) * bt["sigma_nhan"]
    cfg = cau_hinh(vu, goc)
    for k in ("vol_prep", "vol_post"):
        if k in bt:
            cfg[k] = cfg[bt[k]]
    cfg.update(bt.get("dat", {}))
    for k, he_so in bt.get("nhan", {}).items():
        cfg[k] = cfg[k] * he_so
    cfg["bien_the"] = ten
    return cfg


def chay(seeds: int, out: Path, nhanh: bool = False, bien_the: str = "goc", kiem: bool = False) -> None:
    out.mkdir(parents=True, exist_ok=True)
    ds = to_hop_rq1(MUC_KIEM, "KD_") if kiem else json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))
    if nhanh:
        ds, seeds = ds[:3], 1
    viec = [(vu, s) for vu in ds for s in range(seeds)]
    t0, lam = time.time(), 0
    for i, (vu, s) in enumerate(viec):
        p = out / f"{vu['id']}_s{s}.csv"
        if p.exists():
            continue
        df = run_frame(cau_hinh(vu) if bien_the == "goc" else cau_hinh_bien_the(vu, bien_the), s)
        df.to_csv(p, index=False)
        p.with_suffix(".meta.json").write_text(json.dumps(df.attrs["meta"], ensure_ascii=False,
                                                         default=lambda o: o.tolist()), encoding="utf-8")
        lam += 1
        if lam % 10 == 0 or i == len(viec) - 1:
            print(f"{i + 1}/{len(viec)} xong, {time.time() - t0:.0f}s")
    print(f"Xong {lam} lượt mới trong {time.time() - t0:.1f}s → {out}")


def doc_ket_qua(out: str | Path) -> list[pd.DataFrame]:
    dfs = []
    for p in sorted(Path(out).glob("*_s*.csv")):
        df = pd.read_csv(p)
        for c in ("position_id", "tick_lower", "tick_upper"):
            df[c] = df[c].astype("Int64")
        df.attrs["meta"] = json.loads(p.with_suffix(".meta.json").read_text(encoding="utf-8"))
        dfs.append(df)
    return dfs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--out", default="ket_qua/rq1_tohop")
    ap.add_argument("--nhanh", action="store_true")
    ap.add_argument("--tao", action="store_true", help="ghi lại scenarios/configs/rq1_tohop.json")
    ap.add_argument("--bien_the", default="goc", choices=list(BIEN_THE), help="biến thể độ nhạy RQ1")
    ap.add_argument("--kiem", action="store_true", help="bộ kiểm ngoài mẫu MUC_KIEM (30 vụ KD_*), mặc định ghi ket_qua/rq1_kiem")
    a = ap.parse_args()
    if a.kiem and a.out == "ket_qua/rq1_tohop":
        a.out = "ket_qua/rq1_kiem"
    if a.tao or not FILE_TO_HOP.exists():
        FILE_TO_HOP.write_text(json.dumps(to_hop_rq1(), ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"đã ghi {FILE_TO_HOP}")
    chay(a.seeds, Path(a.out), a.nhanh, a.bien_the, a.kiem)

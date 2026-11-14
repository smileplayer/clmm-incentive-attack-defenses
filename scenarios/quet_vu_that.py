from __future__ import annotations

import argparse
import csv
import json
import math
import time
import warnings
from pathlib import Path

import pandas as pd

from engine import MAX_TICK, MIN_TICK
from scenarios.quet_gd2 import BIEN_PHAP, dong_ket_qua

GOC = Path("ket_qua/that")
L_A_MP = 4e8
BP_VU = {k: BIEN_PHAP[k] for k in ("khong", "cap50", "cap25", "cap05", "delay168", "warn15", "warn40", "dyncap")}
KHOA = ["scenario_id", "bp", "victim_type", "seed"]
SAP_MAX = 0.95
SUC_CHUA_VONG = 0.6e-5
VONG_MAX = 300
DU_KHO = 5.0


def _z(tick: float) -> float:
    return 1.0001 ** (tick / 2)


def vi_the_nen(mep: list[int], nen_xa: list[float], nen_kia: list[float], L_A: float = L_A_MP) -> list[list[float]]:
    vt = []
    for i in range(len(mep) - 1):
        lo, hi = mep[i], min(mep[i + 1], MAX_TICK)
        vt.append([max(-hi, MIN_TICK), -lo, nen_xa[i] * L_A])
        vt.append([lo, hi, nen_kia[i] * L_A])
    return [v for v in vt if v[2] > 0 and v[0] < v[1]]


def kho_xa(sap: float, k: float, vt: list[list[float]], L_A: float = L_A_MP) -> float:
    dich = math.log(1 + max(sap, -SAP_MAX)) / math.log(1.0001)
    doan = [(lo, hi, L) for lo, hi, L in vt] + [(0, 1, L_A * (1 / math.sqrt(k) - 1))]
    tong = 0.0
    for lo, hi, L in doan:
        a, b = max(lo, dich), min(hi, 1.0)
        if b > a:
            tong += L * (1 / _z(a) - 1 / _z(b))
    return tong


def cau_hinh_vu(r, nen: dict, min_: bool = False) -> dict:
    vt = vi_the_nen(nen["mep"], nen["nen_xa"], nen["nen_kia"])
    gan = [(hi - lo, L) for lo, hi, L in vt if -1000 <= lo and hi <= 1000]
    L_gan = sum(w * L for w, L in gan) / max(sum(w for w, _ in gan), 1)
    giu = int(min(max(round(r.gio_tuong), 24), 336))
    b0 = sum(L for lo, hi, L in vt if lo <= 0 < hi) / L_A_MP
    lv = 1 / math.sqrt(float(r.k)) - 1
    k_mp = (1 + b0) / (lv + 1 + b0) ** 2
    cfg = {"id": f"VU_{r.vu_id}", "k": k_mp, "k_that": float(r.k), "L_A": L_A_MP, "bg_vi_the": vt, "bg_band": None, "bg_tail": 0.0,
            "bg_size": max(500 * L_gan / 2e5, 1e-3), "vol_pre": 0.0,
            "attacker_inventory": DU_KHO * kho_xa(float(r.sap_400), float(r.k), vt),
            "c_A": 1.0, "c_A_ty_le": (1 + max(float(r.sap_400), -SAP_MAX)) * (1 - 1e-4), "dump_steps": 1,
            "t_m": 48, "wall_schedule": [[48, 1.0]], "t_0": 48 + giu, "steps": 48 + giu + 72,
            "victim_delay": int(min(30, max(1, giu // 4)))}
    if min_ and float(r.farm_24h) > 0:
        Q = float(r.farm_24h) * L_A_MP / 3
        suc_chua = SUC_CHUA_VONG * L_A_MP
        n = int(min(max(math.ceil(Q / 24 / suc_chua), 1), VONG_MAX))
        Q_mp = min(Q, n * 24 * suc_chua)
        cfg.update(Q=Q_mp, buoc_con=n, farm_phu=Q_mp / Q)
    return cfg


def danh_sach_vu(k_max: float = 0.99, min_: bool = False) -> list[dict]:
    b = pd.read_csv(GOC / "tham_so_vu.csv")
    nen = json.loads((GOC / "tham_so_vu_nen.json").read_text(encoding="utf-8"))
    b = b[(b["k"] < k_max) & (b["sap_400"] < 0)]
    return [cau_hinh_vu(r, nen[r.vu_id], min_) for r in b.itertuples(index=False)]


def _doc_da_co(f: Path) -> tuple[set, list | None]:
    if not (f.exists() and f.stat().st_size > 0):
        return set(), None
    with f.open(encoding="utf-8", newline="") as fh:
        rd = csv.DictReader(fh)
        return {tuple(row[k] for k in KHOA) for row in rd}, rd.fieldnames


def file_phan(out: Path, i: int) -> Path:
    return out.with_name(f"{out.stem}_phan{i}.csv")


def gop(out: Path) -> int:
    ds = [out] if out.exists() else []
    ds += sorted(out.parent.glob(f"{out.stem}_phan*.csv"))
    d = pd.concat([pd.read_csv(f) for f in ds], ignore_index=True).drop_duplicates(KHOA)
    d.to_csv(out, index=False)
    return len(d)


def chay(seeds: int, out: Path, nhanh: bool = False, k_max: float = 0.99, min_: bool = False,
         phan: tuple[int, int] | None = None) -> None:
    warnings.filterwarnings("ignore")
    ds, bps = danh_sach_vu(k_max, min_), list(BP_VU)
    if nhanh:
        ds, bps, seeds = ds[:2], bps[:2], 1
    da_co, cot = _doc_da_co(out)
    if phan is not None:
        da_p, cot_p = _doc_da_co(file_phan(out, phan[0]))
        da_co |= da_p
        cot = cot_p or cot
        out = file_phan(out, phan[0])
    viec = [(vu, bp, vt, sd) for vu in ds for bp in bps for vt in ("omniscient", "adaptive") for sd in range(seeds)
            if (vu["id"], bp, vt, str(sd)) not in da_co]
    if phan is not None:
        viec = viec[phan[0]::phan[1]]
    print(f"{len(ds)} vụ; {len(da_co)} lượt đã có, còn {len(viec)} lượt → {out}", flush=True)
    t0 = time.time()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8", newline="") as f:
        w = None
        for i, (vu, bp, vt, sd) in enumerate(viec):
            r = dong_ket_qua(vu, bp, vt, sd, None, BP_VU, "f001")
            r.update(kho=vu["attacker_inventory"], giu_tuong=vu["t_0"] - vu["t_m"], k_that=vu["k_that"], buoc_con=vu.get("buoc_con", 1), farm_phu=vu.get("farm_phu", float("nan")))
            if w is None:
                cot = cot or list(r)
                w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
                if f.tell() == 0:
                    w.writeheader()
            w.writerow(r)
            f.flush()
            if (i + 1) % 20 == 0 or i == len(viec) - 1:
                da = time.time() - t0
                print(f"{i + 1}/{len(viec)} · {da:.0f}s · còn ≈ {da / (i + 1) * (len(viec) - i - 1) / 60:.1f} phút", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--nhanh", action="store_true", help="2 vụ × 2 biện pháp × 1 seed, ghi file _nhanh")
    ap.add_argument("--k_max", type=float, default=0.99, help="chỉ chạy vụ có k nhỏ hơn mức này")
    ap.add_argument("--min", dest="min_", action="store_true", help="bước thời gian mịn: khối lượng cày thật, nhiều vòng mua–bán mỗi giờ; ghi kich_ban_vu_min.csv")
    ap.add_argument("--out", default=None)
    ap.add_argument("--chia", default=None, help="i/n: chạy phần i (0 ≤ i < n) của các lượt còn thiếu, ghi <out>_phan<i>.csv; mở n lệnh song song")
    ap.add_argument("--gop", action="store_true", help="gộp <out> và <out>_phan*.csv vào <out>, bỏ lượt trùng, rồi thoát")
    a = ap.parse_args()
    ten = "kich_ban_vu" + ("_min" if a.min_ else "") + ("_nhanh" if a.nhanh else "") + ".csv"
    out = Path(a.out or GOC / ten)
    if a.gop:
        print(f"đã gộp → {out}: {gop(out)} dòng")
    else:
        i, n = map(int, a.chia.split("/")) if a.chia else (0, 0)
        chay(a.seeds, out, a.nhanh, a.k_max, a.min_, (i, n) if a.chia else None)

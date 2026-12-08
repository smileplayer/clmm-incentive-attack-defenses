"""Quét ρ cho RQ1 của bài TDSC (experiment_guide E1 bước 5; Fig. 3, Sec. 7.1).

Mỗi kịch bản (30 kịch bản của lưới E2, nạn nhân fee-chasing `adaptive`, nền cũ 720 h ở t = 0):
1. lượt không trần (rho_muc = 1, ty_le = 1) cho mọi seed;
2. với mỗi ρ ∈ MUC_RHO, chia đôi tỉ lệ trần c của {"name": "cap", "ty_le": c} (Q_eff = c·Q) đến khi
   vol_farmer(c) / vol_farmer(không trần) trên seed 0 lệch ρ không quá TOL; đoán đầu c = ρ;
3. chạy mọi seed ở trần đó (lượt seed 0 lấy lại từ phép chia đôi).
`metrics/frontier.py` đọc bảng này: ρ quan sát = phí tick tường có / không trần, phần giữ lại = L_V/L_A có / không trần.

Ghi dần từng dòng; chạy lại thì bỏ các (kịch bản, mức, seed) đã có và dùng lại trần đã tìm.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
import warnings
from pathlib import Path

from scenarios.batch import FILE_TO_HOP

MUC_RHO = [round(0.1 * i, 1) for i in range(1, 10)]
MUC_GOC = 1.0
TOL = 0.02
MAX_LAN = 12
CFG_RHO = {"bg_tuoi_dau": 720}
VICTIM = "adaptive"


def tim_tran(f, rho: float, tol: float = TOL, max_lan: int = MAX_LAN) -> tuple[float, float]:
    """c ∈ (0, 1] với |f(c) − ρ| ≤ tol, f tăng, f(0) = 0, f(1) = 1; trả (c, f(c)) tốt nhất đã thử."""
    lo, hi, c = 0.0, 1.0, rho
    tot = None
    for _ in range(max_lan):
        v = f(c)
        if tot is None or abs(v - rho) < abs(tot[1] - rho):
            tot = (c, v)
        if abs(v - rho) <= tol:
            break
        lo, hi = (lo, c) if v > rho else (c, hi)
        c = 0.5 * (lo + hi)
    return tot


def danh_sach_kich_ban() -> list[dict]:
    return json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))


def chay_mot(vu: dict, ty_le: float | None, seed: int, bien_the: str) -> dict:
    from scenarios.quet_gd2 import dong_ket_qua
    bp = "khong" if ty_le is None else "cap_rho"
    bang = {bp: None if ty_le is None else {"name": "cap", "ty_le": ty_le}}
    return dong_ket_qua(vu, bp, VICTIM, seed, None, bang, bien_the, dict(CFG_RHO))


def _k(m) -> float:
    return round(float(m), 6)


def chay(out: Path, ds: list[dict] | None = None, muc: list[float] | None = None, seeds: int = 10,
         bien_the: str = "f001", tol: float = TOL) -> None:
    warnings.filterwarnings("ignore")
    ds = danh_sach_kich_ban() if ds is None else ds
    muc = MUC_RHO if muc is None else muc
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cot, da_co, tran, vol0 = None, set(), {}, {}
    if out.exists() and out.stat().st_size > 0:
        with out.open(encoding="utf-8", newline="") as f:
            rd = csv.DictReader(f)
            cot = rd.fieldnames
            for r in rd:
                sid, m, sd = r["scenario_id"], _k(r["rho_muc"]), int(r["seed"])
                da_co.add((sid, m, sd))
                tran[(sid, m)] = (float(r["ty_le"]), float(r["rho_vol0"]))
                if m == MUC_GOC and sd == 0:
                    vol0[sid] = float(r["vol_farmer"])
    con = sum((vu["id"], _k(m), sd) not in da_co for vu in ds for m in [MUC_GOC, *muc] for sd in range(seeds))
    print(f"[rho] {len(da_co)} dòng đã có, còn {con} dòng (chưa tính lượt chia đôi) → {out}")
    t0, n_chay = time.time(), 0
    with out.open("a", encoding="utf-8", newline="") as f:
        w = None

        def ghi(r):
            nonlocal w, cot
            if w is None:
                cot = cot or list(r)
                w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
                if f.tell() == 0:
                    w.writeheader()
            w.writerow(r)
            f.flush()

        for i, vu in enumerate(ds):
            sid = vu["id"]
            nho = {}  # (ty_le, seed) → dòng đã chạy trong lượt này

            def lay(c, sd):
                nonlocal n_chay
                if (c, sd) not in nho:
                    nho[(c, sd)] = chay_mot(vu, None if c == MUC_GOC else c, sd, bien_the)
                    n_chay += 1
                return nho[(c, sd)]

            for sd in range(seeds):
                if (sid, MUC_GOC, sd) not in da_co:
                    r = lay(MUC_GOC, sd)
                    ghi({**r, "rho_muc": MUC_GOC, "ty_le": 1.0, "rho_vol0": 1.0})
                    if sd == 0:
                        vol0[sid] = r["vol_farmer"]
            for m in muc:
                if all((sid, _k(m), sd) in da_co for sd in range(seeds)):
                    continue
                if (sid, _k(m)) not in tran:
                    if sid not in vol0:
                        vol0[sid] = lay(MUC_GOC, 0)["vol_farmer"]
                    tran[(sid, _k(m))] = tim_tran(lambda c: lay(c, 0)["vol_farmer"] / vol0[sid], m, tol)
                c, v = tran[(sid, _k(m))]
                for sd in range(seeds):
                    if (sid, _k(m), sd) not in da_co:
                        ghi({**lay(c, sd), "rho_muc": m, "ty_le": c, "rho_vol0": v})
            da = time.time() - t0
            print(f"{i + 1}/{len(ds)} kịch bản · {n_chay} lượt · {da:.0f}s · còn ≈ "
                  f"{da / (i + 1) * (len(ds) - i - 1) / 60:.1f} phút")
    print(f"Xong → {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Quét ρ cho RQ1 (Fig. 3)")
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--bien_the", default="f001", help="họ f001 (phí 0,01%%): f001, f001_sau045, f001_sau045_that…")
    ap.add_argument("--muc", type=float, nargs="*", default=None, help="các mức ρ (mặc định 0,1…0,9)")
    ap.add_argument("--nhanh", action="store_true", help="2 kịch bản × ρ {0,3; 0,7} × 1 seed")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    ds = danh_sach_kich_ban()
    muc, seeds = a.muc, a.seeds
    if a.nhanh:
        ds, muc, seeds = ds[:2], [0.3, 0.7], 1
    out = Path(a.out or f"ket_qua/gd2/quet_rho_{a.bien_the}{'_nhanh' if a.nhanh else ''}.csv")
    chay(out, ds=ds, muc=muc, seeds=seeds, bien_the=a.bien_the)

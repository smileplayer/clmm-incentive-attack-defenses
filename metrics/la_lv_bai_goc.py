from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

RA = Path(__file__).resolve().parents[1] / "ket_qua" / "that" / "LA_LV_bai_goc.csv"
LUOI_K = ((0.64, 0.95), (0.10, 0.45))


def mot_vu(r: dict) -> dict:
    A, V = r.get("attacker_details", []), r.get("victim_details_tb", [])
    LA = float(sum(a["L_u_t0"] for a in A))
    LV = float(sum(v["L_u_t0"] for v in V))
    Lp = float(r["pool_liquidity"]["L_pool_t0"] or 0)
    ty = LV / LA if LA > 0 else float("nan")
    return dict(pool=r["pool"], tick=int(r["tick_key"].split("_")[0]), n_attacker=len(A), n_victim=len(V),
                n_wall=len(r.get("wall_providers", [])), LA_t0=LA, LV_t0=LV, L_pool_t0=Lp,
                ty_phan_A=LA / Lp if Lp else float("nan"), ty_phan_V=LV / Lp if Lp else float("nan"),
                LV_chia_LA=ty, k_suy=1.0 / (1.0 + ty) ** 2 if ty == ty else float("nan"))


def chay(vao: Path, ra: Path = RA) -> pd.DataFrame:
    tep = sorted((vao / "Part2" / "2-metrics" / "3-Role_dimension" / "1_role_outputs").glob("*.json"))
    if not tep:
        raise SystemExit(f"Không thấy role_outputs trong {vao}")
    d = pd.DataFrame([mot_vu(json.loads(t.read_text(encoding="utf-8"))) for t in tep])
    d["trong_luoi"] = d["k_suy"].apply(lambda k: any(a <= k <= b for a, b in LUOI_K))
    ra.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(ra, index=False, encoding="utf-8")
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--vao", required=True, help="thư mục submission đã giải nén")
    a = ap.parse_args()
    d = chay(Path(a.vao))
    co = d[(d.n_victim > 0) & (d.LA_t0 > 0)]
    print(f"{len(d)} vụ; có cả kẻ tấn công và nạn nhân: {len(co)}; k suy ra trung vị {co.k_suy.median():.3f} "
          f"(min {co.k_suy.min():.3f}, max {co.k_suy.max():.3f}); trong lưới k: {int(co.trong_luoi.sum())}")
    print(co[["pool", "tick", "n_attacker", "n_victim", "LV_chia_LA", "k_suy", "trong_luoi"]].round(3).to_string(index=False))

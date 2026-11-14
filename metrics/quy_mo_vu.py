from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

from scenarios.tai_vu_that import _o

GOC = Path(__file__).resolve().parents[1]
BANG = GOC.parent / "00_Bai_goc" / "manual-validation-events-table.md"
TOP5 = GOC.parent / "00_Bai_goc" / "top5-pool-loss-tb.md"
VAO = GOC / "ket_qua" / "that" / "kich_ban_vu.csv"
RA = GOC / "ket_qua" / "that" / "quy_mo_vu.csv"


def _f(x: str) -> float:
    x = str(x).strip()
    return float(x) if x not in ("", "nan") else 0.0


def doc_thiet_hai_that(bang: Path = BANG, top5: Path = TOP5) -> pd.DataFrame:
    dong_ = []
    for d in Path(bang).read_text(encoding="utf-8").splitlines():
        if not d.startswith("| `0x"):
            continue
        c = [_o(x) for x in d.strip().strip("|").split("|")]
        c += [""] * (15 - len(c))
        s3 = _f(c[10]) + _f(c[12]) + _f(c[14])
        dong_.append(dict(vu_id=c[0].lower()[:6] + "_" + str(int(c[1])), n_victim=int(c[7]), thiet_hai_that_usd=s3,
                          chinh_xac=int(c[7]) <= 3))
    out = pd.DataFrame(dong_)
    if Path(top5).exists():
        for d in Path(top5).read_text(encoding="utf-8").splitlines():
            m = re.match(r"\|\s*`(0x[0-9a-fA-F]{2,}).*?`\s*\|\s*(-?\d+)\s*\|.*\|\s*([\d.]+)\s*\|\s*$", d)
            if m:
                k = m.group(1).lower()[:6] + "_" + m.group(2)
                i = out.index[out["vu_id"] == k]
                out.loc[i, ["thiet_hai_that_usd", "chinh_xac"]] = [float(m.group(3)), True]
    return out


def bang(vao: pd.DataFrame, that: pd.DataFrame) -> pd.DataFrame:
    s = vao[vao["bp"] == "khong"].copy()
    s["vu_id"] = s["scenario_id"].str.replace("VU_", "", regex=False)
    g = (s.groupby(["scenario_id", "vu_id", "victim_type"])
         .agg(k=("k_that", "first"), n_seed=("seed", "nunique"), thiet_hai_sim_token1=("victim_loss_full", "median"))
         .reset_index())
    g = g.merge(that, on="vu_id", how="left")
    g["ty_so"] = g["thiet_hai_sim_token1"] / g["thiet_hai_that_usd"].where(g["thiet_hai_that_usd"] > 0)
    cot = ["scenario_id", "victim_type", "k", "n_seed", "thiet_hai_sim_token1", "thiet_hai_that_usd", "ty_so",
           "chinh_xac", "n_victim"]
    return g[cot].rename(columns={"scenario_id": "vu"})


def spearman(a: pd.Series, b: pd.Series) -> float:
    d = pd.concat([a, b], axis=1).dropna()
    return float(d.iloc[:, 0].rank().corr(d.iloc[:, 1].rank())) if len(d) >= 3 else np.nan


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vao", default=str(VAO))
    ap.add_argument("--ra", default=str(RA))
    a = ap.parse_args(argv)
    b = bang(pd.read_csv(a.vao), doc_thiet_hai_that())
    Path(a.ra).parent.mkdir(parents=True, exist_ok=True)
    b.to_csv(a.ra, index=False)
    print(b.round(3).to_string(index=False))
    for vt, g in b.groupby("victim_type"):
        print(f"Spearman sim vs thật ({vt}): {spearman(g['thiet_hai_sim_token1'], g['thiet_hai_that_usd']):.2f}"
              f" (n = {g[['thiet_hai_sim_token1', 'thiet_hai_that_usd']].dropna().shape[0]})")


if __name__ == "__main__":
    main()

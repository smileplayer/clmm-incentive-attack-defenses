from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from metrics.validate import bootstrap_ci
from scenarios.batch import doc_ket_qua
from scenarios.quet_gd2 import loi_nhuan_dia_chi


def bang_luot(vao: str | Path) -> pd.DataFrame:
    rows = []
    for df in doc_ket_qua(vao):
        m = df.attrs["meta"]
        if "pe_farmer" not in m or "Q_buoc" not in m:
            raise SystemExit(f"Log {m.get('scenario_id')} thiếu meta pe_farmer/Q_buoc (log từ phiên bản cũ): phát lại bán thẳng sẽ lệch. "
                             "Dựng lại log bằng scenarios.batch, hoặc lấy số từ dòng bp = khong của ket_qua/gd2/tomtat_v4.csv.")
        r = loi_nhuan_dia_chi(df)
        rows.append(dict(vu=m.get("scenario_id"), seed=m.get("seed"), k=m.get("k"), dc_paper=r["dc_paper"],
                         dc_ban_thang=r["dc_ban_thang"], dc_excess=r["dc_excess"]))
    d = pd.DataFrame(rows)
    d["ty_ban_thang"] = d["dc_ban_thang"] / d["dc_paper"]
    return d


def tom_tat(d: pd.DataFrame) -> pd.DataFrame:
    c = d.dropna(subset=["dc_excess"])
    lo, hi = bootstrap_ci(c, lambda x: float(np.median(x["dc_excess"])))
    r = dict(n=len(c), paper_tv=c["dc_paper"].median(), ty_ban_thang_tv=c["ty_ban_thang"].median(),
             excess_tv=c["dc_excess"].median(), excess_lo=lo, excess_hi=hi, n_duong=int((c["dc_excess"] > 1e-9).sum()))
    for k, g in c.groupby("k"):
        r[f"excess_tv_k{k:g}"] = g["dc_excess"].median()
    return pd.DataFrame([r])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--vao", default="ket_qua/rq1_tohop")
    ap.add_argument("--ra", default="ket_qua/rq1")
    a = ap.parse_args()
    d = bang_luot(a.vao)
    out = Path(a.ra)
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / "loi_du_theo_luot.csv", index=False, encoding="utf-8-sig")
    t = tom_tat(d)
    t.to_csv(out / "loi_du.csv", index=False, encoding="utf-8-sig")
    print(t.round(3).T.to_string(header=False))

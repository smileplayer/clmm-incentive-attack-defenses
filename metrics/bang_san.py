from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from metrics.validate import B_MAC_DINH, SEED_BOOT, _mau_bootstrap

GOC = Path(__file__).resolve().parents[1]
VAO = GOC / "ket_qua" / "gd2" / "tomtat_san_f001.csv"
RA = GOC / "ket_qua" / "gd2" / "bang_san"
BP = ["cap50", "cap05", "warn15", "warn40", "dyncap", "delay168"]
CHI_SO = "loi_tang_them"
NGUONG_GOC = 1.0
KHOA = ["do_sau", "bg_nhan", "vu", "seed", "victim_type"]
NHAN_VT = {"omniscient": "OM", "adaptive": "AD"}


def cap_phan_tram(df: pd.DataFrame, bp: str, cot: str = CHI_SO, nguong: float = NGUONG_GOC) -> pd.DataFrame:
    a = df[df["bp"] == bp][KHOA + [cot]]
    b = df[df["bp"] == "khong"][KHOA + [cot]].rename(columns={cot: "goc"})
    g = a.merge(b, on=KHOA).dropna(subset=[cot, "goc"])
    g = g[g["goc"] > nguong].copy()
    g["pct"] = 100.0 * (g[cot] / g["goc"] - 1.0)
    return g


def trung_vi_ci(g: pd.DataFrame, B: int = B_MAC_DINH, seed: int = SEED_BOOT) -> tuple[float, float, float]:
    if g.empty:
        return np.nan, np.nan, np.nan
    x = g["pct"].to_numpy()
    mau = _mau_bootstrap(g["vu"].to_numpy(), len(g), B, seed)
    tk = np.array([np.median(x[i]) for i in mau])
    return float(np.median(x)), float(np.quantile(tk, 0.025)), float(np.quantile(tk, 0.975))


def bang(df: pd.DataFrame, bg_nhan: float = 1.0, B: int = B_MAC_DINH) -> tuple[pd.DataFrame, list[str]]:
    d = df[(df["do_sau"].astype(str) != "ghim") & np.isclose(df["bg_nhan"].astype(float), bg_nhan)].copy()
    d["do_sau"] = d["do_sau"].astype(float)
    co = set(d["bp"].unique())
    thieu = [b for b in BP if b not in co]
    dong = []
    for ds in sorted(d["do_sau"].unique()):
        for vt in ("omniscient", "adaptive"):
            sub = d[(d["do_sau"] == ds) & (d["victim_type"] == vt)]
            if sub.empty:
                continue
            n_khong = int((sub["bp"] == "khong").sum())
            for bp in BP:
                if bp not in co:
                    continue
                g = cap_phan_tram(sub, bp)
                m, lo, hi = trung_vi_ci(g, B)
                dong.append(dict(do_sau=ds, victim_type=vt, bp=bp, trung_vi_pct=m, ci_lo=lo, ci_hi=hi,
                                 n_cap=len(g), n_loai=n_khong - len(g), n_vu=int(g["vu"].nunique())))
    return pd.DataFrame(dong), thieu


def _so(x: float) -> str:
    if np.isnan(x):
        return "--"
    v = int(round(x))
    return f"${v}$" if v < 0 else f"${v}$"


def ra_latex(b: pd.DataFrame) -> str:
    ds = sorted(b["do_sau"].unique())
    bps = [x for x in BP if x in set(b["bp"])]
    out = ["% Sinh bởi metrics/bang_san.py; ô = trung vị % thay đổi lợi tăng thêm [CI 95% bootstrap theo vụ]",
           r"\begin{tabular}{l" + "r" * (2 * len(ds)) + "}", r"\toprule",
           "Biện pháp & " + " & ".join(rf"\multicolumn{{2}}{{c}}{{$10^{{{int(round(np.log10(x)))}}}$}}" for x in ds) + r" \\",
           "".join(rf"\cmidrule(lr){{{2 + 2 * i}-{3 + 2 * i}}}" for i in range(len(ds))),
           " & " + " & ".join("OM & AD" for _ in ds) + r" \\", r"\midrule"]
    for bp in bps:
        c = []
        for x in ds:
            for vt in ("omniscient", "adaptive"):
                r = b[(b["do_sau"] == x) & (b["victim_type"] == vt) & (b["bp"] == bp)]
                if r.empty or np.isnan(r["trung_vi_pct"].iloc[0]):
                    c.append("--")
                else:
                    r = r.iloc[0]
                    c.append(f"{_so(r.trung_vi_pct)} [{_so(r.ci_lo)}; {_so(r.ci_hi)}]")
        out.append(bp + " & " + " & ".join(c) + r" \\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vao", default=str(VAO))
    ap.add_argument("--ra", default=str(RA))
    ap.add_argument("--B", type=int, default=B_MAC_DINH)
    a = ap.parse_args(argv)
    df = pd.read_csv(a.vao)
    b, thieu = bang(df, 1.0, a.B)
    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    b.to_csv(ra / "bang_san.csv", index=False)
    (ra / "bang_san.tex").write_text(ra_latex(b), encoding="utf-8")
    if thieu:
        print("Biện pháp không có trong file:", ", ".join(thieu))
    print(b.round(1).to_string(index=False))


if __name__ == "__main__":
    main()

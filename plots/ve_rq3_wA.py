from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

GOC = Path(__file__).resolve().parent.parent / "ket_qua" / "gd3" / "bang" / "so_sanh_wA.csv"


def ve(ra: Path) -> None:
    d = pd.read_csv(GOC)
    d = d[(d["victim_type"] == "omniscient") & (d["alpha"] >= 1.5)]
    plt.rcParams.update({"font.size": 8, "pdf.fonttype": 42, "ps.fonttype": 42, "font.family": "DejaVu Sans", "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5})
    fig, ax = plt.subplots(1, 2, figsize=(0.85 * 12.2 / 2.54, 5.4 / 2.54))
    mau = {"1tick": "#1f77b4", "toi_uu": "#d62728"}
    nhan = {"1tick": "one-tick wall", "toi_uu": "attacker widens the wall"}
    cot = {0: ("ty_le_von_{}", "victim capital ratio"), 1: ("dc_excess_pct_{}", "excess change (%)")}
    ks = sorted(d["k"].unique())
    x = ks
    for j in (0, 1):
        for h in ("1tick", "toi_uu"):
            g = d.groupby("k")[cot[j][0].format(h)]
            ax[j].fill_between(x, g.min().loc[ks], g.max().loc[ks], color=mau[h], alpha=0.15, linewidth=0)
            ax[j].plot(x, g.median().loc[ks], color=mau[h], marker="o", ms=2.5, lw=1, label=nhan[h])
        moc = [0.1, 0.25, 0.5, 0.64, 0.8, 0.95]
        ax[j].set_xticks(moc)
        ax[j].set_xticklabels([f"{k:g}".lstrip("0") for k in moc])
        ax[j].set_xlabel("$k$")
        ax[j].set_ylabel(cot[j][1])
        ax[j].spines[["top", "right"]].set_visible(False)
    ax[0].set_yscale("log")
    ax[0].axhline(1, color="gray", lw=0.5, ls=":")
    ax[1].axhline(0, color="gray", lw=0.5, ls=":")
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, loc="upper center", ncol=2, fontsize=8, handlelength=1.6)
    fig.tight_layout(pad=0.4, rect=(0, 0, 1, 0.88))
    ra.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ra, dpi=300)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ra", required=True, help="file hình đầu ra (.pdf hoặc .png)")
    ve(Path(ap.parse_args().ra))

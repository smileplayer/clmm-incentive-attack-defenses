"""Mức cắt Δ so với cuộc tấn công hiện nay (không phòng thủ, không ai tự quay) theo mức tự quay tối đa của kẻ tấn công, bảng chính, hai mô hình
nạn nhân. Dưới 0 là kẻ tấn công lời hơn hiện nay. Cỡ tường và mức quay chọn trên seed 0-1, đo trên seed 2-3.

Dùng: python ket_qua/gd2/hinh_tu_quay.py   (thư mục journal_sim); đọc tu_quay_gon.csv, ra hinh_tu_quay.png
"""
import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import doc_tu_quay as doc

HANG = {"tat_w40": ("bỏ thưởng + cảnh báo", "#257de0"), "pwrd": ("PWR+D", "#f47230"), "tat_thuong": ("bỏ thưởng", "#00b894"), "pwr": ("PWR", "#f2a600")}
MO_HINH = {"Bảng chính, LP theo Lemma 4": "Nạn nhân theo Lemma 4", "Bảng chính, LP rút dần (ε = 1)": "Nạn nhân rút dần (ε = 1)"}


def muc_cat(d: pd.DataFrame) -> pd.DataFrame:
    goc = doc.chon(d, 0, [0, 1], [2, 3])
    goc = goc[goc.bp == "khong"]["lt"].sum()
    return pd.DataFrame({k: 100 * (1 - doc.chon(d, k, [0, 1], [2, 3]).groupby("bp")["lt"].sum() / goc) for k in sorted(d.quay.unique())}).T


if __name__ == "__main__":
    x = pd.read_csv(doc.GON, dtype={"vu_goc": str})
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#9c9c9c", "text.color": "#191919", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666"})
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 4.8), sharey=True)
    for a, (luoi, ten) in zip(ax, MO_HINH.items()):
        c = muc_cat(x[x.luoi == luoi])
        n = range(len(c))
        a.axhline(0, color="#666666", lw=1.2)
        for b, (_, mau) in HANG.items():
            a.plot(n, c[b], color=mau, lw=2, marker="o", ms=7, mec="white", mew=1.5, zorder=3, ls="--" if b in ("pwrd", "pwr") else "-", clip_on=False)
        a.set(title=ten, xticks=list(n), xticklabels=["không quay" if k == 0 else f"{k:g} lần" for k in c.index], xlabel="Mức tự quay tối đa (bội của khối lượng do thưởng tạo ra)", ylim=(-190, 100))
        a.title.set_size(11)
        a.grid(axis="y", color="#e6e6e6", lw=0.8)
        a.spines[["top", "right"]].set_visible(False)
        for nhom in (("tat_w40", "pwrd"), ("tat_thuong", "pwr")):
            a.annotate(" / ".join(HANG[b][0] for b in nhom).replace(" / ", "\n"), (len(c) - 1, c.iloc[-1][list(nhom)].mean()), xytext=(10, 0), textcoords="offset points", va="center", fontsize=9, annotation_clip=False)
        a.annotate("Δ bằng hiện nay", (0, 0), xytext=(-4, -12), textcoords="offset points", fontsize=8.5, color="#666666")
    ax[0].set_ylabel("Mức cắt lợi tăng thêm so với hiện nay (%)")
    tay = [plt.Line2D([], [], color=m, lw=2, marker="o", ms=7, mec="white", ls="--" if b in ("pwrd", "pwr") else "-", label=t) for b, (t, m) in HANG.items()]
    fig.legend(handles=tay, loc="lower center", ncol=4, frameon=False)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(doc.D / "hinh_tu_quay.png", dpi=160)

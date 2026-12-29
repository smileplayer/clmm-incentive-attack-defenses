"""Mức cắt Δ so với hiện nay (không phòng thủ, không ai tự quay) khi kẻ tấn công tự mua khối lượng, lưới sát thật, phí theo khối lượng thật của từng
vụ. Mỗi hàng một biện pháp, mỗi chấm một mức quyền của kẻ tấn công. Dưới 0 là kẻ tấn công lời hơn hiện nay.

Dùng: python ket_qua/gd2/hinh_tu_quay.py   (thư mục 04_clmm_simulator); đọc tu_quay_gon.csv và tu_quay_he_so.csv, ra hinh_tu_quay.png
"""
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import doc_tu_quay as doc

HANG = {"tat_w40": "bỏ thưởng + cảnh báo", "pwrd": "PWR+D", "tat_thuong": "bỏ thưởng", "pwr": "PWR"}
MUC = {"không tự quay": (doc.CA_DOT["không quay"], "#a9cbf5", "o"), "quay cả đợt, tới 1 lần trần thưởng": (doc.CA_DOT["quay cả đợt, tới 1"], "#5f9fe8", "s"),
       "tự chọn giờ quay, tới 1 lần": (doc.CHON_GIO["tự chọn giờ, tới 1"], "#1f66b8", "D"), "tự chọn giờ quay, tới 4 lần": (doc.CHON_GIO["tự chọn giờ, tới 4"], "#0b2f5c", "^")}


def muc_cat(x: pd.DataFrame, luoi: str) -> pd.DataFrame:
    d = doc.phi_that(x[x.luoi == luoi], doc.he_so_chi_phi(luoi), doc.ca_dot())
    tong = lambda t: t.groupby("bp")["lt"].sum()
    goc = tong(doc.chon(d, 0, [0, 1], [2, 3])).khong
    return pd.DataFrame({m: 100 * (1 - tong(doc.chon(d[loc(d)], np.inf, [0, 1], [2, 3]))[list(HANG)] / goc) for m, (loc, *_) in MUC.items()})


if __name__ == "__main__":
    x = pd.read_csv(doc.GON, dtype={"vu_goc": str})
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#9c9c9c", "text.color": "#191919", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#191919"})
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 4.2), sharey=True, sharex=True)
    for a, luoi, ten in zip(ax, list(doc.LUOI)[2:], ("Nạn nhân theo Lemma 4", "Nạn nhân rút dần (ε = 1)")):
        c = muc_cat(x, luoi)
        a.axvline(0, color="#666666", lw=1.2)
        for i, b in enumerate(HANG):
            a.plot([c.loc[b].min(), c.loc[b].max()], [i, i], color="#d5d5d5", lw=2, zorder=1)
        for m, (_, mau, dau) in MUC.items():
            a.scatter(c[m], range(len(HANG)), color=mau, marker=dau, s=70, edgecolor="white", lw=1.2, zorder=3, label=m)
        a.set(title=ten, yticks=range(len(HANG)), yticklabels=list(HANG.values()), xlabel="Mức cắt lợi tăng thêm so với hiện nay (%)", xlim=(-100, 100))
        a.set_ylim(len(HANG) - 0.5, -0.5)
        a.title.set_size(11)
        a.grid(axis="x", color="#e6e6e6", lw=0.8)
        a.set_axisbelow(True)
        a.spines[["top", "right", "left"]].set_visible(False)
        a.tick_params(axis="y", length=0)
    ax[0].text(-3, 3.42, "lời hơn hiện nay", ha="right", fontsize=8.5, color="#666666")
    fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False, fontsize=9.5, handletextpad=0.3, columnspacing=1.4)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(doc.D / "hinh_tu_quay.png", dpi=160)

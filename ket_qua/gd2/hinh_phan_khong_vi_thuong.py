"""Mức cắt Δ theo phần phí trong tick tường không vì thưởng (phí còn lại khi bỏ thưởng / phí khi không phòng thủ), hai mô hình nạn nhân.
Mỗi điểm gộp các kịch bản của lưới sát thật có tỉ lệ nằm trong một khoảng, từ ba lưới: tỉ lệ của kịch bản, và hai quy tắc nhận ví ở vụ thật.
Kẻ tấn công chọn cỡ tường và chọn giữ theo lịch thật hay nuôi tường 400 giờ trên seed 0-1, đo trên seed 2-3; mốc là không phòng thủ, lịch thật.
"Bỏ thưởng + cảnh báo" ở hai quy tắc đo chỉ có lịch thật (ở tỉ lệ của kịch bản, nuôi tường không đổi mức cắt của nó). Vạch dọc nhỏ: tỉ lệ đo ở 8 vụ thật theo quy tắc đang dùng.

Dùng: python ket_qua/gd2/hinh_phan_khong_vi_thuong.py   (thư mục 04_clmm_simulator); ra hinh_phan_khong_vi_thuong.{png,csv}
"""
import json

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import doc_dau_gia_dinh as doc
import doc_nuoi_tuong as nuoi
import doc_tu_quay as tq

GOC, TN = "that_v2_2chieu_gx", doc.TN
LUOI = {"Lemma 4": [(GOC, ["that", "moc"]), (f"{GOC}_nentren", ["nenvu"]), (f"{GOC}_nenduoi", ["nenvu"])],
        "ε = 1": [(f"{GOC}_e1", ["nn"]), (f"{GOC}_e1_nentren", ["nenvu_e1"]), (f"{GOC}_e1_nenduoi", ["nenvu_e1"])]}
HANG = {"tat_w40": ("bỏ thưởng + cảnh báo", "#257de0"), "pwrd": ("PWR+D", "#f47230"), "tat_thuong": ("bỏ thưởng", "#00b894"), "pwr": ("PWR", "#f2a600")}
KHOANG = [0, 0.03, 0.10, 0.33, 0.45, 1.0]


def diem(kieu: str, file: list[str]) -> pd.DataFrame:
    d = doc.doc_that(kieu, [f"tomtat_tn_{f}{TN}" for f in file])
    d = d[d.bp.isin(["khong", *HANG])].assign(quay=0.0, gio=0)
    f = d[d.m_LA == 1].pivot_table(index="scenario_id", columns="bp", values="phi_tuong", aggfunc="mean")
    x = pd.read_csv(nuoi.GON)
    x = x[(x.luoi == next(t for t, (k, _) in nuoi.LUOI.items() if k == kieu)) & x.bp.isin([b for b in HANG]) & x.m_LA.isin(set(d.m_LA))].assign(quay=0.0)
    cot = [*nuoi.COT, "quay"]
    t = tq.chon(pd.concat([d[cot], x[cot]], ignore_index=True), 0, [0, 1], [2, 3]).pivot(index="scenario_id", columns="bp", values="lt")
    return t.assign(r=f.tat_thuong / f.khong)


def gop(mo_hinh: str) -> pd.DataFrame:
    d = pd.concat([diem(*x) for x in LUOI[mo_hinh]])
    g = d.groupby(pd.cut(d.r, KHOANG), observed=True)
    s = g[["khong", *HANG]].sum()
    return pd.DataFrame({"r": 100 * g.r.mean(), "n": g.size(), **{b: 100 * (1 - s[b] / s.khong) for b in HANG}}).assign(mo_hinh=mo_hinh)


if __name__ == "__main__":
    o = json.loads((doc.D.parent / "that/phan_ung_lp/nen_luc_rut_v2.json").read_text(encoding="utf-8"))
    that = [100 * x["khac_24h"] / (x["khac_24h"] + x["farm_24h"]) for x in o.values()]
    kq = {m: gop(m) for m in LUOI}
    pd.concat(kq.values()).to_csv(doc.D / "hinh_phan_khong_vi_thuong.csv", float_format="%.2f")
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#9c9c9c", "text.color": "#191919", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666"})
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 4.6), sharey=True)
    for a, (m, d) in zip(ax, kq.items()):
        for b, (ten, mau) in HANG.items():
            a.plot(d.r, d[b], color=mau, lw=2, marker="o", ms=7, mec="white", mew=1.5, label=ten, zorder=3, clip_on=False)
        a.vlines(that, -10, -7, color="#666666", lw=1.2)
        a.set(title=f"Nạn nhân theo {m}" if m != "ε = 1" else "Nạn nhân rút dần (ε = 1)", xlabel="Phần phí trong tick tường không vì thưởng (%)", xlim=(0, 60), ylim=(-10, 104))
        a.title.set_size(11)
        a.grid(axis="y", color="#e6e6e6", lw=0.8)
        a.spines[["top", "right"]].set_visible(False)
        cuoi = d.iloc[-1]
        y = pd.Series({b: cuoi[b] for b in HANG}).sort_values()
        dat = -np.inf
        for b, v in y.items():
            dat = max(v, dat + 5.5)
            a.annotate(HANG[b][0], (cuoi.r, dat), xytext=(8, 0), textcoords="offset points", va="center", fontsize=9, annotation_clip=False)
    ax[0].set_ylabel("Mức cắt lợi tăng thêm của kẻ tấn công (%)")
    ax[0].text(1, 17, "vạch nhỏ dưới đáy: 8 vụ thật", fontsize=8.5, color="#666666")
    ax[0].legend(frameon=False, ncols=4, loc="lower left", bbox_to_anchor=(0, 1.1), fontsize=9.5)
    fig.subplots_adjust(left=0.07, right=0.88, top=0.82, bottom=0.13, wspace=0.42)
    fig.savefig(doc.D / "hinh_phan_khong_vi_thuong.png", dpi=170)
    print(pd.concat(kq.values()).round(1).to_string())

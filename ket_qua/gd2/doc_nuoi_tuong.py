"""Kẻ tấn công nuôi tường cho già trước khi rút: dựng 60% tường ở giờ đầu, 40% sau 80 giờ, giữ ít nhất 400 giờ (vụ 22 vốn giữ 1.018 giờ thì để nguyên).
PWR chỉ giữ thưởng của thanh khoản trẻ và hẹp dưới 168 giờ, nên tường già được trả thưởng lại như thường.

"thanh khoản trẻ khác dày": trong tick còn thanh khoản đặt lại mỗi giờ của người khác, dày bằng tường gốc (các lưới kia: 0,1 lần). PWR vẫn giữ thưởng
của phần đó dù tường đã già. Vụ thật nằm ở đâu thì tùy bao nhiêu phần tường là của kẻ tấn công: ví trong danh sách của Lu et al. giữ 0-27%.

Mốc của mọi mức cắt là Δ hiện nay: không phòng thủ, giữ theo lịch của vụ thật. "tự chọn": kẻ tấn công chọn cách lợi hơn giữa lịch thật và nuôi tường,
cùng lúc với cỡ tường, trên seed 0-1; đo trên seed 2-3. Chưa trừ chi phí vốn của những giờ chờ thêm, cũng chưa cộng phí tường thu về trong lúc chờ.

Dùng: python ket_qua/gd2/doc_nuoi_tuong.py   (thư mục 04_clmm_simulator); đọc nuoi_tuong_gon.csv và các CSV của lưới sát thật. Có CSV thô của kiểu ..._nuoi400
(quet_tn_that, không đưa lên git) thì thêm --gom để dựng lại file gọn.
"""
import sys

import pandas as pd

import doc_dau_gia_dinh as G
from doc_tu_quay import chon, muc_cat as bang_cat

GOC, GON = "that_v2_2chieu_gx", G.D / "nuoi_tuong_gon.csv"
LUOI = {f"{lp}, {ten}": (f"{GOC}{e}{k}", f) for lp, e, fs in (("Lemma 4", "", (["that", "moc"], ["nenvu"], ["nenvu"])), ("ε = 1", "_e1", (["nn"], ["nenvu_e1"], ["nenvu_e1"])))
        for (ten, k), f in zip((("tỉ lệ của kịch bản", ""), ("quy tắc rộng", "_nentren"), ("quy tắc hẹp", "_nenduoi")), fs)}
LUOI.update({"Lemma 4, thanh khoản trẻ khác dày": ("that_bot1_v2_2chieu_gx", ["gd"]), "ε = 1, thanh khoản trẻ khác dày": ("that_bot1_v2_2chieu_gx_e1", [])})
BP = ["tat_w40", "pwrd", "pwrd15", "tat_thuong", "cap05", "pwr"]
COT = ["scenario_id", "vu_goc", "bp", "gio", "m_LA", "seed", "lt", "loss", "phi_tuong", "LV_chia_LA"]


def nguon(ten: str) -> list[tuple[str, int, list[str]]]:
    """(kiểu, số giờ nuôi, các file) của phần phải gom. Kiểu `_nuoi400` giữ chi phí vốn của lịch thật; file gia400bot chỉ còn dùng cho lượt lịch thật."""
    kieu, goc = LUOI[ten]
    f = ["F_nuoi_bot"] if "bot1" in kieu else ["A_nuoi", *([] if kieu.endswith(("nentren", "nenduoi")) else ["F_nuoi_cap"])]
    return [(f"{kieu}_nuoi400", 400, f), *([] if goc else [(kieu, 0, ["gia400bot"])])]


def gom() -> None:
    ra = [G.doc_that(k, [f"tomtat_tn_{t}{G.TN}" for t in f]).assign(gio=gio)[COT].assign(luoi=ten) for ten in LUOI for k, gio, f in nguon(ten)]
    pd.concat(ra).to_csv(GON, index=False, float_format="%.6g")


def doc(luoi: str) -> pd.DataFrame:
    kieu, f = LUOI[luoi]
    x = pd.read_csv(GON)
    x = x[x.luoi == luoi]
    goc = [G.doc_that(kieu, [f"tomtat_tn_{t}{G.TN}" for t in f]).assign(gio=0)[COT]] if f else []
    d = pd.concat([*goc, x[COT]], ignore_index=True)
    d = d[d.bp.isin(set(x.bp)) & d.m_LA.isin(set(x.m_LA))].assign(quay=0.0)
    n = d.groupby(["bp", "gio"]).size()
    if n.nunique() != 1 or len(n) != 2 * x.bp.nunique():
        raise ValueError(f"thiếu lượt: {n.to_dict()}")
    return d


def cat(luoi: str, nuoi: bool, cot: str = "lt") -> pd.DataFrame:
    """nuoi=False: chỉ lịch thật; True: tự chọn. Hai cột: so với hiện nay, so với kẻ tấn công cùng quyền khi không phòng thủ."""
    d = doc(luoi)
    goc = chon(d[d.gio == 0], 0, [0, 1], [2, 3])
    return bang_cat(chon(d if nuoi else d[d.gio == 0], 0, [0, 1], [2, 3]), goc, cot, [b for b in BP if b in set(d.bp)])


def muc_cat(luoi: str, nuoi: bool) -> dict[str, int]:
    return {b: int(x.split()[0]) for b, x in cat(luoi, nuoi).iloc[:, 0].items()}


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    if "--gom" in sys.argv:
        gom()
    for ten in LUOI:
        for cot, nhan in (("lt", "Δ"), ("loss", "phần nạn nhân mất")):
            a, b = cat(ten, False, cot), cat(ten, True, cot)
            print(f"\n== {ten}: % cắt {nhan} ==")
            print(pd.DataFrame({"lịch thật": a.iloc[:, 0], "tự chọn nuôi tường": b.iloc[:, 0], "tự chọn, cùng quyền": b.iloc[:, 1]}).to_string())
        d = doc(ten)
        t = chon(d, 0, [0, 1], [2, 3])
        print("số kịch bản (trên 30) chọn nuôi:", t[t.gio == 400].groupby("bp").size().to_dict())

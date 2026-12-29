"""Lợi của kẻ tấn công khi cộng thêm phí mà tường thu về trong lúc đứng, theo công thức (2) của Lu et al. (phí + phần ép giá - chi phí kho).
Δ ở mọi bảng khác chỉ là phần ép giá, giống cách Lu et al. đo ở vụ thật.

Phí ở quy mô thật: phí trong tick tường của mô phỏng nhân với tỉ số khối lượng thật / mô phỏng của từng kịch bản (tu_quay_he_so.csv), nhân tỉ số khối lượng
cả đợt / ngày cuối của vụ (khoi_luong_ca_dot.csv), LP hưởng 67%, tường hưởng theo tỉ trọng thanh khoản lúc cuối. Chưa trừ chi phí vốn của tường.

Dùng: python ket_qua/gd2/doc_tong_loi.py   (thư mục 04_clmm_simulator)
"""
import pandas as pd

import doc_dau_gia_dinh as G
import doc_nuoi_tuong as N
import doc_tu_quay as Q

BP = ["tat_w40", "pwrd", "pwrd15", "warn40", "tat_thuong", "cap05", "cap50", "pwr"]
LUOI = {"Lưới sát thật, LP theo Lemma 4": ("that_v2_2chieu_gx", ["that", "moc"]), "Lưới sát thật, LP rút dần (ε = 1)": ("that_v2_2chieu_gx_e1", ["nn"])}
NUOI = {"Lưới sát thật, LP theo Lemma 4": "Lemma 4", "Lưới sát thật, LP rút dần (ε = 1)": "ε = 1"}
COT = {"lt": "Δ", "loss": "nạn nhân mất", "phi": "phí tường", "tong": "tổng"}


def them_phi(d: pd.DataFrame, he_so: dict, ti_le_ca_dot: dict) -> pd.DataFrame:
    s = 1 / (1 + d.LV_chia_LA.clip(lower=0).fillna(0))
    phi = 0.67 * s * d.phi_tuong * d.scenario_id.map(he_so) * d.vu_goc.astype(int).astype(str).map(ti_le_ca_dot)
    return d.assign(phi=phi, tong=d["lt"] + phi)


def chon(d: pd.DataFrame, theo: str) -> pd.DataFrame:
    k = ["scenario_id", "vu_goc", "bp", "m_LA", "gio"]
    a = d[d.seed.isin([0, 1])].groupby(k)[theo].mean().reset_index()
    a = a.loc[a.groupby(["scenario_id", "bp"])[theo].idxmax(), k]
    return a.merge(d[d.seed.isin([2, 3])].groupby(k)[list(COT)].mean().reset_index(), on=k)


def bang(d: pd.DataFrame, theo: str, bp: list[str]) -> pd.DataFrame:
    """% cắt từng phần khi kẻ tấn công chọn cỡ tường theo cột `theo`; m là cỡ tường trung bình họ chọn, nuôi là phần kịch bản
    họ chọn giữ tường 400 giờ."""
    t = chon(d, theo)
    s = t.groupby("bp")[list(COT)].sum()
    c = (100 * (1 - s / s.loc["khong"])).round(0).loc[bp].astype(int).rename(columns=COT)
    return c.assign(m=t.groupby("bp").m_LA.mean().round(2), nuôi=(t.gio > 0).groupby(t.bp).mean().round(2))


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    for ten, (kieu, f) in LUOI.items():
        d = G.doc_that(kieu, [f"tomtat_tn_{t}{G.TN}" for t in f])
        d = d[d.bp.isin(["khong", *BP])].assign(gio=0)
        d = d[d.m_LA.isin(set.intersection(*(set(x.m_LA) for _, x in d.groupby("bp"))))]
        d = them_phi(d, Q.he_so_chi_phi(ten), Q.ca_dot())
        for theo, nhan in (("lt", "chọn cỡ tường theo Δ, như các bảng khác"), ("tong", "chọn cỡ tường theo tổng lợi")):
            print(f"\n== {ten}, {nhan}: % cắt so với không phòng thủ ==")
            print(bang(d, theo, BP).to_string())
        x = them_phi(N.doc(f"{NUOI[ten]}, tỉ lệ của kịch bản"), Q.he_so_chi_phi(ten), Q.ca_dot())
        print(f"\n== {ten}, chọn cỡ tường và chọn nuôi tường 400 giờ theo tổng lợi: % cắt so với kẻ tấn công cùng quyền khi không phòng thủ ==")
        print(bang(x, "tong", [b for b in BP if b in set(x.bp)]).to_string())
        u = d[(d.bp == "khong") & (d.m_LA == 1)].groupby("vu_goc")[["lt", "phi"]].sum()
        print("phí tường / Δ ở cỡ tường gốc, từng vụ:", {int(i): float(round(x, 2)) for i, x in (u.phi / u["lt"]).items()})

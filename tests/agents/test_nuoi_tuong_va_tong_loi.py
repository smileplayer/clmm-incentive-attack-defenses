"""Hai bảng phụ của lưới sát thật: kẻ tấn công nuôi tường 400 giờ, và lợi của kẻ tấn công khi cộng phí tường thu về."""
import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

D = Path(__file__).parents[2] / "ket_qua/gd2"


def _doc(ten):
    sys.path.insert(0, str(D))
    try:
        sp = importlib.util.spec_from_file_location(ten, D / f"{ten}.py")
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
        return m
    finally:
        sys.path.remove(str(D))


def test_phi_tuong_thu_ve():
    """Tổng phí ở tick tường 100 trong mô phỏng, khối lượng thật gấp 4, cả đợt bằng 0,75 ngày cuối, LP hưởng 67%, nạn nhân bằng 1/4 tường nên tường hưởng 80%."""
    m = _doc("doc_tong_loi")
    d = pd.DataFrame([dict(scenario_id="A", vu_goc=16, lt=1000.0, phi_tuong=100.0, LV_chia_LA=0.25)])
    x = m.them_phi(d, {"A": 4.0}, {"16": 0.75})
    assert x.phi.item() == pytest.approx(100 * 4 * .75 * .67 * .8) and x.tong.item() == pytest.approx(1000 + x.phi.item())


def test_chon_theo_tong_loi_do_rieng_tung_phan():
    m = _doc("doc_tong_loi")
    k = lambda bp, size, s, lt, phi: dict(scenario_id="A", vu_goc=16, bp=bp, m_LA=size, gio=0, seed=s, lt=lt, loss=lt / 2, phi=phi, tong=lt + phi)
    d = pd.DataFrame([k("khong", z, s, *v) for z, v in ((.5, (100, 10)), (1., (90, 50))) for s in range(4)] + [k("warn40", z, s, *v) for z, v in ((.5, (40, 10)), (1., (30, 70))) for s in range(4)])
    a, b = m.bang(d, "lt", ["warn40"]), m.bang(d, "tong", ["warn40"])
    assert a.loc["warn40", ["Δ", "nạn nhân mất"]].tolist() == [60, 60] and a.loc["warn40", "m"] == .5
    assert b.loc["warn40", ["Δ", "phí tường", "tổng"]].tolist() == [67, -40, 29] and b.loc["warn40", "m"] == 1


def test_nuoi_tuong_du_luoi():
    m = _doc("doc_nuoi_tuong")
    x = pd.read_csv(m.GON)
    n = x.groupby(["luoi", "bp", "gio"]).size()
    assert set(x.gio) == {0, 400} and n.nunique() == 1 and n.iloc[0] == 30 * 5 * 4
    assert set(x[x.luoi == "Lemma 4, tỉ lệ của kịch bản"].bp) == {"khong", "tat_w40", "pwrd", "pwrd15", "tat_thuong", "cap05", "pwr"}
    assert set(m.LUOI) == set(x.luoi) and len(m.LUOI) == 8 and set(x[x.gio == 0].luoi) == {"ε = 1, thanh khoản trẻ khác dày"}


def test_nuoi_tuong_lay_dong_co_chi_phi_von_lich_that():
    """Dòng `_gia400` cũ đo lại chi phí vốn theo lịch nuôi tường nên không được dùng nữa."""
    m = _doc("doc_nuoi_tuong")
    n = {ten: m.nguon(ten) for ten in m.LUOI}
    assert not any("_gia400" in k for ds in n.values() for k, _, _ in ds)
    assert n["Lemma 4, tỉ lệ của kịch bản"] == [("that_v2_2chieu_gx_nuoi400", 400, ["A_nuoi", "F_nuoi_cap"])]
    assert n["ε = 1, quy tắc hẹp"] == [("that_v2_2chieu_gx_e1_nenduoi_nuoi400", 400, ["A_nuoi"])]
    assert n["ε = 1, thanh khoản trẻ khác dày"] == [("that_bot1_v2_2chieu_gx_e1_nuoi400", 400, ["F_nuoi_bot"]), ("that_bot1_v2_2chieu_gx_e1", 0, ["gia400bot"])]


def test_nuoi_tuong_khi_thanh_khoan_tre_khac_day():
    """Có thêm thanh khoản trẻ, hẹp dày bằng tường gốc thì nuôi tường không làm PWR mất hết tác dụng, nhưng PWR vẫn không hơn bỏ thưởng."""
    m = _doc("doc_nuoi_tuong")
    for lp in ("Lemma 4", "ε = 1"):
        mong, day = (m.muc_cat(f"{lp}, {t}", True) for t in ("tỉ lệ của kịch bản", "thanh khoản trẻ khác dày"))
        assert day["pwr"] > mong["pwr"] + 5 and day["pwr"] <= day["tat_thuong"]


def test_tong_loi_khi_nuoi_tuong():
    """Kẻ tấn công chọn giờ giữ cùng lúc với cỡ tường; mốc là kẻ tấn công cùng quyền khi không phòng thủ."""
    m = _doc("doc_tong_loi")
    k = lambda bp, gio, s, lt, phi: dict(scenario_id="A", vu_goc=16, bp=bp, m_LA=1.0, gio=gio, seed=s, lt=lt, loss=lt, phi=phi, tong=lt + phi)
    d = pd.DataFrame([k(bp, g, s, *v) for bp, g, v in (("khong", 0, (100, 50)), ("khong", 400, (100, 100)), ("pwrd", 0, (10, 20)), ("pwrd", 400, (20, 80))) for s in range(4)])
    b = m.bang(d, "tong", ["pwrd"])
    assert b.loc["pwrd", ["Δ", "phí tường", "tổng"]].tolist() == [80, 20, 50] and b.loc["pwrd", "nuôi"] == 1
    assert m.bang(d[d.gio == 0], "tong", ["pwrd"]).loc["pwrd", "tổng"] == 80


def test_nuoi_tuong_lam_pwr_mat_tac_dung():
    """Kẻ tấn công tự chọn có nuôi tường không: PWR mất phần lớn tác dụng, bỏ thưởng và trần 5% không đổi quá 3 điểm."""
    m = _doc("doc_nuoi_tuong")
    lich, chon = (m.muc_cat("Lemma 4, tỉ lệ của kịch bản", nuoi) for nuoi in (False, True))
    assert lich["pwr"] > 40 and chon["pwr"] < 10
    assert all(abs(lich[b] - chon[b]) < 3 for b in ("tat_thuong", "cap05", "tat_w40"))

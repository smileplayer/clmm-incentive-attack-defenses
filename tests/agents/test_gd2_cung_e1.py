"""Cờ --victim_cung_e1 của quet_gd2: nạn nhân bảng chính đi theo đường cung ε = 1, hiệu chỉnh ở tường cỡ gốc."""
import math

import pytest

from scenarios import quet_gd2 as q

BT = "f001_sau045_that_s5"


@pytest.fixture(scope="module")
def vu():
    return next(v[0] for v in q.danh_sach_viec("tdsc", 1, bien_the=BT) if v[0]["id"] == "L27_02")


def test_co_co_duoi_file_rieng():
    assert q.CO_THEM["victim_cung_e1"] == "_e1"


@pytest.mark.parametrize("m", [None, 0.25])
def test_co_dat_dung_duong_cung_theo_tuong_goc(vu, m):
    """S0 và lợi suất gốc lấy ở tường cỡ gốc (m = 1), kể cả khi lượt chạy dùng tường nhỏ hơn."""
    v = vu if m is None else {**vu, "_m_LA": m}
    c = q.cau_hinh_bien_the(vu, BT)
    s = 1 / math.sqrt(c["k"]) - 1
    tay = q.dong_ket_qua(v, "khong", "adaptive", 0, None, q.BIEN_PHAP_TDSC, BT, {"victim_cung": {"eps": 1.0, "S0": s * c["L_A"], "q": 1 + s}})
    co = q.dong_ket_qua(v, "khong", "adaptive", 0, None, q.BIEN_PHAP_TDSC, BT, {"victim_cung_e1": True})
    cu = q.dong_ket_qua(v, "khong", "adaptive", 0, None, q.BIEN_PHAP_TDSC, BT, {})
    assert co["dc_excess"] == tay["dc_excess"] and co["LV_chia_LA"] == tay["LV_chia_LA"]
    assert co["dc_excess"] != cu["dc_excess"]


def test_tat_co_thi_nhu_cu(vu):
    a = q.dong_ket_qua(vu, "cap50", "adaptive", 0, None, q.BIEN_PHAP_TDSC, BT, {"victim_cung_e1": False})
    b = q.dong_ket_qua(vu, "cap50", "adaptive", 0, None, q.BIEN_PHAP_TDSC, BT, {})
    assert a["dc_excess"] == b["dc_excess"] and list(a) == list(b)

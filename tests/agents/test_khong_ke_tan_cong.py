"""Lượt "cùng bể, không có kẻ tấn công" cho volLossNo* (TDSC Sec. 6.4: khối lượng so với bể không có kẻ tấn công,
vì chỉ lượt này đo khối lượng trung thực). Không tường, không xả kho, không tài khoản farm của kẻ tấn công, giá ngoài
không bị neo vào tick tường; mọi tác nhân khác và các dòng ngẫu nhiên giữ nguyên để ghép cặp được."""
import numpy as np
import pandas as pd

from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame


def cfg(**them) -> dict:
    return dict(cau_hinh_bien_the({"id": "NA", "k": 0.8}, "f001"), victim_type="adaptive", **them)


def test_khong_co_dong_nao_cua_ke_tan_cong():
    df = run_frame(cfg(khong_ke_tan_cong=True, attacker_farm_share=0.2), seed=0)
    assert not (df.owner == "attacker:0").any()
    m = df.attrs["meta"]
    assert m["t_rut"] is None and m["wall_tick"] is None
    assert m["attacker_farm_accounts"] == 0


def test_gia_ngoai_khong_bi_neo_vao_tuong():
    # f001: vol_prep = 0 nên lượt bị tấn công giữ giá ngoài đứng yên ở tick tường trong Prep [t_m, t_0)
    a = run_frame(cfg(), seed=0).attrs["meta"]
    b = run_frame(cfg(khong_ke_tan_cong=True), seed=0).attrs["meta"]
    t_m, t_0 = a["t_m"], a["t_0"]
    assert np.ptp(list(a["pe_farmer"])[t_m + 1:t_0]) == 0.0
    assert np.ptp(list(b["pe_farmer"])[t_m + 1:t_0]) > 0.0


def test_giu_dong_ngau_nhien_va_farmer_van_mua():
    ghi_a, ghi_b = {}, {}
    run_frame(cfg(), seed=1, ghi=ghi_a)
    df = run_frame(cfg(khong_ke_tan_cong=True), seed=1, ghi=ghi_b)
    assert len(ghi_a["nen"]) == len(ghi_b["nen"])
    for (ta, ca, ua), (tb, cb, ub) in zip(ghi_a["nen"], ghi_b["nen"]):
        assert ta == tb
        np.testing.assert_array_equal(ca, cb)
        np.testing.assert_array_equal(ua, ub)
    assert ghi_a["soc"] == ghi_b["soc"]
    assert (df[(df.kind == "swap") & (df.role == "farmer")].amount1 > 0).any()


def test_truoc_khi_dung_tuong_hai_luot_trung_nhau():
    a = run_frame(cfg(), seed=2)
    b = run_frame(cfg(khong_ke_tan_cong=True), seed=2)
    t_m = a.attrs["meta"]["t_m"]
    pd.testing.assert_frame_equal(a[a.t < t_m].reset_index(drop=True), b[b.t < t_m].reset_index(drop=True))

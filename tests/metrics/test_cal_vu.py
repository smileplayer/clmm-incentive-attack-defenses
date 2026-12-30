"""Bảng hiệu chỉnh từng vụ của E7 (metrics/cal_vu.py): lỗ mô phỏng đổi ra USD so với lỗ thật của Lu, và phần lỗ PWR cắt được."""
import numpy as np
import pandas as pd
import pytest

from metrics.cal_vu import bang_cal, khoa_cal


def luoi(lo: dict) -> pd.DataFrame:
    """lo: (vụ, biện pháp) → lỗ token1 của từng seed."""
    return pd.DataFrame([dict(scenario_id=f"VU_{v}", bp=b, victim_type="adaptive", seed=s, lo=x, breached=True) for (v, b), xs in lo.items() for s, x in enumerate(xs)])


THAT = pd.DataFrame(dict(vu_id=["a", "b", "c", "la"], thiet_hai_that_usd=[100.0, 1000.0, 10.0, 7.0]))
HE_SO = pd.Series({"a": 2.0, "b": 10.0, "c": 1.0})
D = luoi({("a", "khong"): (50, 70), ("a", "pwr"): (30, 30), ("b", "khong"): (200, 200), ("b", "pwr"): (0, 0), ("c", "khong"): (5, 5), ("c", "pwr"): (5, 5)})


def test_doi_usd_tung_vu_roi_moi_cong():
    b = bang_cal(D, THAT, HE_SO, "lo", "adaptive")
    assert list(b.index) == ["a", "b", "c"]
    assert b.mo_phong_usd.to_dict() == {"a": 120.0, "b": 2000.0, "c": 5.0}
    assert b.sai_so.to_dict() == pytest.approx({"a": 0.2, "b": 1.0, "c": 0.5})


def test_khoa_cal():
    k = khoa_cal(D, THAT, HE_SO, "lo", "adaptive")
    assert k["calPredUSD"] == pytest.approx(2125.0) and k["luLossUSD"] == pytest.approx(1110.0)
    assert k["calMedRelErr"] == pytest.approx(0.5) and k["calSpear"] == pytest.approx(1.0)
    assert k["histCutLossUSD"] == pytest.approx(2125.0 - 65.0) and k["histCutLoss"] == pytest.approx(1 - 65 / 2125)
    assert k["tiTrongLonNhat"] == pytest.approx(2000 / 2125) and k["histCutLossBoLonNhat"] == pytest.approx(1 - 65 / 125)


def test_thieu_seed_hoac_thieu_he_so_thi_bao_loi():
    with pytest.raises(ValueError, match="seed"):
        khoa_cal(D.drop(index=D.index[0]), THAT, HE_SO, "lo", "adaptive")
    with pytest.raises(ValueError, match="hệ số"):
        khoa_cal(D, THAT, HE_SO.drop("b"), "lo", "adaptive")
    with pytest.raises(ValueError, match="lỗ thật"):
        khoa_cal(D, THAT[THAT.vu_id != "b"], HE_SO, "lo", "adaptive")


def test_tuong_quan_mo_hinh_cu_khong_doi_don_vi():
    from metrics.cal_vu import spear_don_vi_mo_hinh
    assert spear_don_vi_mo_hinh(D, THAT, "lo", "adaptive") == pytest.approx(1.0)
    dao = D.assign(lo=np.where(D.scenario_id == "VU_b", 1.0, D.lo))
    assert spear_don_vi_mo_hinh(dao, THAT, "lo", "adaptive") == pytest.approx(-0.5)


def test_mo_hinh_cu_luot_khong_sap_la_lo_0():
    """Bản hội nghị để trống lỗ ở lượt không sập: mô hình đoán không ai lỗ, nên tính là 0. Lượt có sập mà trống lỗ thì là thiếu số."""
    from metrics.cal_vu import spear_don_vi_mo_hinh
    trong = D.assign(lo=D.lo.where(D.scenario_id != "VU_b"), breached=D.scenario_id != "VU_b")
    assert spear_don_vi_mo_hinh(trong, THAT, "lo", "adaptive") == pytest.approx(-0.5)
    with pytest.raises(ValueError, match="b"):
        spear_don_vi_mo_hinh(trong.assign(breached=True), THAT, "lo", "adaptive")

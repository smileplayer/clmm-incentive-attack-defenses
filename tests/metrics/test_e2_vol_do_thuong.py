"""Khóa volIndNo*: phần khối lượng do thưởng tạo ra bị mất ở bể không có kẻ tấn công (đặt cạnh volLossNo*, không thay)."""
import pandas as pd
import pytest

from metrics.e2_tdsc import mat_do_thuong


def bang(vol: dict, ke: int = 0) -> pd.DataFrame:
    return pd.DataFrame([{"scenario_id": s, "seed": sd, "bp": b, "victim_type": "adaptive", "ke_tan_cong": ke, "vol_tong": h * v}
                         for b, v in vol.items() for s, h in (("a", 1.0), ("b", 3.0)) for sd in (0, 1)])


def test_ti_so_tren_phan_do_thuong_tao_ra():
    d = bang({"khong": 110.0, "tat_thuong": 100.0, "pwr": 109.0, "cap05": 102.0})
    assert mat_do_thuong(d, "pwr") == pytest.approx(0.1) and mat_do_thuong(d, "cap05") == pytest.approx(0.8)
    assert mat_do_thuong(d, "tat_thuong") == pytest.approx(1.0)


def test_chi_dung_be_khong_ke_tan_cong():
    d = pd.concat([bang({"khong": 110.0, "tat_thuong": 100.0, "pwr": 109.0}), bang({"khong": 500.0, "tat_thuong": 1.0, "pwr": 1.0}, 1)])
    assert mat_do_thuong(d, "pwr") == pytest.approx(0.1)


def test_thieu_moc_thi_bao_loi():
    with pytest.raises(ValueError):
        mat_do_thuong(bang({"khong": 110.0, "pwr": 109.0}), "pwr")


def test_khoa_moi_co_khi_co_moc_tat_thuong_va_khoa_cu_giu_nguyen():
    from metrics import e2_tdsc as e
    f = "ket_qua/gd2/tomtat_tdsc_f001_sau045_that_s5_cVgop_at_2chieu_gx.csv"
    d = pd.read_csv(f, low_memory=False)
    d = d[d.seed == 0].assign(loi_tang_them=lambda x: x.dc_excess + x.dc_farm_pnl)
    k, cu = e.khoa_e2(d, B=2), e.khoa_e2(d[d.bp != "tat_thuong"], B=2)
    assert not [x for x in cu if x.startswith("volIndNo")] and all(k[x] == cu[x] for x in cu)
    assert set(k) - set(cu) == {"volIndNo" + x[len("volLossNo"):] for x in cu if x.startswith("volLossNo")}
    assert k["volIndNoPwr"] == pytest.approx(0.07, abs=0.03) and k["volIndNoCfive"] == pytest.approx(0.78, abs=0.05)

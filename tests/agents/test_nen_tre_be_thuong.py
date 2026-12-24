"""Khối lượng do thưởng tạo ra ở bể không bị tấn công, và PWR khi nền gồm vị thế trẻ và hẹp (scenarios/quet_nen_tre.py)."""
import pandas as pd
import pytest

from scenarios import quet_nen_tre as m


def bang(**vol):
    return pd.DataFrame([{"scenario_id": s, "seed": 0, "muc": b, "vol_tong": k * v} for b, v in vol.items()
                         for s, k in (("a", 1.0), ("b", 2.0))])


def test_phan_mat_tinh_tren_khoi_luong_do_thuong_tao_ra():
    """Không phòng thủ 110, tắt thưởng 100: thưởng tạo ra 10. Biện pháp còn 108 là mất 2 trong 10, tức 20%."""
    r = m.phan_mat(bang(khong=110.0, tat_thuong=100.0, pwr=108.0, cap05=101.0))
    assert r.loc["pwr", "mat"] == pytest.approx(20) and r.loc["cap05", "mat"] == pytest.approx(90)
    assert r.loc["pwr", "lo"] == pytest.approx(20) and r.loc["pwr", "hi"] == pytest.approx(20)
    assert "khong" not in r.index and r.loc["tat_thuong", "mat"] == pytest.approx(100)


def test_thieu_moc_tat_thuong_hoac_thieu_kich_ban_thi_bao_loi():
    with pytest.raises(ValueError):
        m.phan_mat(bang(khong=110.0, pwr=108.0))
    d = bang(khong=110.0, tat_thuong=100.0, pwr=108.0)
    with pytest.raises(ValueError):
        m.phan_mat(d.iloc[:-1])


@pytest.fixture(scope="module")
def mot_kich_ban():
    vu = next(v for v in m.kich_ban() if v["id"] == "L27_02")
    return pd.DataFrame(m.chay_mot((vu, (0.0, 0.5, 1.0), (0,)))).set_index("muc")


def test_nen_tre_hep_het_thi_pwr_nhu_tat_thuong(mot_kich_ban):
    """Nền toàn vị thế trẻ và hẹp thì PWR giữ hết thưởng: bể phải còn đúng khối lượng như khi tắt thưởng."""
    d = mot_kich_ban
    assert d.loc["pwr_1", "subsidy_total"] == pytest.approx(0, abs=1e-9)
    assert d.loc["pwr_1", "vol_tong"] == pytest.approx(d.loc["tat_thuong", "vol_tong"], rel=2e-3)


def test_nen_cang_tre_hep_thi_mat_cang_nhieu(mot_kich_ban):
    v = mot_kich_ban.vol_tong
    assert v["khong"] >= v["pwr_0"] > v["pwr_0.5"] > v["pwr_1"]


def test_farmer_van_mua_chenh_gia_khi_khong_con_thuong(mot_kich_ban):
    """Vì vậy vol_farmer không phải thước đo khối lượng do thưởng tạo ra."""
    d = mot_kich_ban
    assert d.loc["pwr_1", "vol_farmer"] > 0.5 * d.loc["khong", "vol_farmer"] and d.loc["tat_thuong", "vol_farmer"] == 0

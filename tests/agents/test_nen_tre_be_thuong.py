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


def test_farmer_khu_hoi_khong_mua_chenh_gia_va_cay_du_tran(mot_kich_ban):
    """PWR giữ hết thưởng thì farmer khứ hồi nghỉ hẳn, còn farmer một lượt vẫn mua chênh giá. Thưởng tạo ra nhiều khối lượng hơn vì
    trượt giá không cản."""
    vu = next(v for v in m.kich_ban() if v["id"] == "L27_02")
    r, d = pd.DataFrame(m.chay_mot((vu, (0.0, 1.0), (0,), {"farmer_khu_hoi": True}))).set_index("muc"), mot_kich_ban
    assert r.vol_farmer["pwr_1"] == 0 < d.vol_farmer["pwr_1"]
    assert r.vol_tong["khong"] - r.vol_tong["tat_thuong"] > 5 * (d.vol_tong["khong"] - d.vol_tong["tat_thuong"])
    assert r.vol_farmer["cap50"] == pytest.approx(0.5 * r.vol_farmer["khong"])


def test_gia_yen_thi_pwr_mat_gan_het_du_nen_deu_gia():
    """Giá đứng yên trong một tick (6/8 bể thật trước khi dựng tường): LP thường một tick nằm trong khoảng giá, mà lô của họ trẻ và hẹp,
    nên PWR giữ gần hết thưởng dù mọi thanh khoản nền đều già. Giá trôi thì LP đó ở ngoài khoảng và PWR trông như không tốn gì."""
    vu = next(v for v in m.kich_ban() if v["id"] == "L27_02")
    mat = {}
    for ten, co in (("troi", {}), ("yen", m.co_them(gia_yen=True))):
        r = pd.DataFrame(m.chay_mot((vu, (0.0,), (0,), co))).set_index("muc").vol_tong
        mat[ten] = (r["khong"] - r["pwr_0"]) / (r["khong"] - r["tat_thuong"])
    assert mat["troi"] < 0.15 and mat["yen"] > 0.5


def test_co_them():
    assert m.co_them() == {} and m.co_them(farmer_khu_hoi=True, gia_yen=True) == {"farmer_khu_hoi": True, "vol_pre": 0.0}

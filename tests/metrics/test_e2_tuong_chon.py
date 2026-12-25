"""Khóa E2 khi kẻ tấn công tự chọn cỡ tường (metrics.e2_tdsc.chon_tuong): chọn trên nửa đầu số seed, đo trên nửa còn lại."""
import pandas as pd
import pytest

from metrics import e2_tdsc as e


def bang(lt: dict, seeds=(0, 1, 2, 3)) -> pd.DataFrame:
    """lt: (biện pháp, m) → Δ ở nửa chọn, Δ ở nửa đo."""
    return pd.DataFrame([{"scenario_id": s, "seed": sd, "bp": b, "victim_type": "adaptive", "m_LA": m, "loi_tang_them": v[sd >= 2]}
                         for (b, m), v in lt.items() for s in ("a", "b") for sd in seeds])


def test_chon_tren_nua_dau_do_tren_nua_sau():
    """Cỡ 0,1 lời hơn ở nửa chọn, dù nửa đo thì cỡ 1 lời hơn: phải lấy cỡ 0,1 và báo số của nửa đo."""
    r = e.chon_tuong(bang({("khong", 0.1): (9.0, 5.0), ("khong", 1.0): (8.0, 50.0), ("pwr", 0.1): (1.0, 2.0), ("pwr", 1.0): (4.0, 3.0)}))
    assert set(r.seed) == {2, 3} and len(r) == 8
    assert set(r[r.bp == "khong"].m_LA) == {0.1} and set(r[r.bp == "khong"].loi_tang_them) == {5.0}
    assert set(r[r.bp == "pwr"].m_LA) == {1.0} and set(r[r.bp == "pwr"].loi_tang_them) == {3.0}
    assert set(r.ke_tan_cong) == {1}


def test_moi_bien_phap_phai_do_cung_cac_co_tuong():
    with pytest.raises(ValueError, match="cỡ tường"):
        e.chon_tuong(bang({("khong", 0.1): (9.0, 5.0), ("khong", 1.0): (8.0, 5.0), ("pwr", 1.0): (4.0, 3.0)}))


def test_it_nhat_hai_seed():
    with pytest.raises(ValueError, match="seed"):
        e.chon_tuong(bang({("khong", 0.1): (9.0, 5.0)}, seeds=(0,)))


DUOI = "f001_sau045_that_s5_{}cVgop_at_2chieu_gx.csv"
CHON = ["ket_qua/gd2/tomtat_F_" + DUOI.format("v5_"), "ket_qua/gd2/tomtat_Fpwr_" + DUOI.format("")]


def test_khoa_theo_tuong_tu_chon_khop_so_da_bao():
    """Số mục 1 của file cần chốt; khóa ở bể không kẻ tấn công vẫn lấy từ lưới --tdsc."""
    k = e.khoa_e2_chon(CHON, "ket_qua/gd2/tomtat_tdsc_" + DUOI.format(""), B=20)
    assert k["cutAdaptPwr"] == pytest.approx(0.60, abs=0.01) and k["cutAdaptCfive"] == pytest.approx(0.58, abs=0.01)
    assert k["cutAdaptWrn"] == pytest.approx(0.82, abs=0.01) and k["cutAdaptPwrd"] == pytest.approx(0.90, abs=0.01)
    assert k["volLossNoCfive"] == pytest.approx(0.75, abs=0.01) and k["volIndNoPwr"] == pytest.approx(0.066, abs=0.01)
    assert k["lossTickPwr"] == pytest.approx(0.55, abs=0.02) and k["lossTickPwrd"] == pytest.approx(0.88, abs=0.02)
    assert k["lossTickPwr"] < k["lossCutPwr"] and "lossTickPen" not in k
    assert "cutAdaptPen" not in k and "volLossNoPen" not in k

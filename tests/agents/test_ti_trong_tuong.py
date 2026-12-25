"""Tỉ trọng của tường trong tick lúc dựng xong, đo từ vị thế NFT (do_ti_trong_tuong.py)."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

D = Path(__file__).parents[2] / "ket_qua/that/phan_ung_lp"


def _doc():
    sp = importlib.util.spec_from_file_location("do_ti_trong_tuong", D / "do_ti_trong_tuong.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def test_luc_dung_xong():
    """Tường 100 lúc rút: lô 60 ở giây 0, lô 35 ở giây 10 (đủ 90%), lô nhỏ ở giây 20. Nền rộng 5 có sẵn, nạn nhân nạp 95 ở giây 5 và còn kẹt."""
    m = _doc()
    tuong, khac, nan_nhan = [(0, 50, 60.), (10, 50, 35.), (20, 50, 5.)], [(-9, None, 5.)], [(5, None, 95.)]
    x = m.luc_dung_xong(tuong, khac, nan_nhan, 100.0)
    assert x["gio_dung_xong"] == pytest.approx(10 / 3600)
    assert x["k"] == pytest.approx(95 / 195) and x["k_khong_nan_nhan"] == pytest.approx(95 / 100)


def test_lo_da_rut_khong_tinh():
    m = _doc()
    x = m.luc_dung_xong([(0, 5, 95.), (10, 50, 95.)], [(0, 8, 1000.)], [], 200.0, phan=0.45)
    assert x["gio_dung_xong"] == 0 and x["k"] == pytest.approx(95 / 1095)


def test_lo_hep_khac_va_phan_gia():
    """Lô khác gồm lô hẹp 20 (tính được là tường nếu cùng chủ) và lô rộng 5 đã đứng 200 giờ, tức già hơn 168 giờ."""
    m = _doc()
    x = m.luc_dung_xong([(0, None, 75.)], [(-200 * 3600, None, 5.), (-60, None, 20.)], [], 75.0, khac_hep=[(-60, None, 20.)], cung_chu=[(-60, None, 12.)])
    assert x["k"] == pytest.approx(.75) and x["k_moi_lo_hep"] == pytest.approx(.95) and x["k_cung_chu"] == pytest.approx(.87) and x["phan_gia"] == pytest.approx(.05)


def test_vi_dung_tuong_chi_tinh_toi_luc_dung_xong():
    """Ví C chỉ nạp lô một tick sau lúc dựng xong nên chưa phải ví dựng tường (vụ 8: ví 0xa71d nạp lô một tick đầu tiên ở giờ 161, tường xong ở giờ 123)."""
    m = _doc()
    assert m.vi_dung_tuong([("b", 0, 50, 1.), ("c", 30, 50, 1.)], {"a"}, 20) == {"a", "b"}


def test_so_da_do():
    """Điều kiện k ≥ 0,99 của mệnh đề về cờ với D = 100: hai vụ nếu chỉ tính lô một tick, ba vụ nếu cộng lô rộng hơn của cùng ví, sáu vụ nếu mọi lô hẹp đều của người dựng tường."""
    x = pd.read_csv(D / "ti_trong_tuong.csv").set_index("vu")
    assert sorted(x.index) == [4, 7, 8, 16, 20, 21, 22, 23]
    assert sorted(x.index[x.k >= .99]) == [4, 20] and sorted(x.index[x.k < .45]) == [7, 8, 23]
    assert (x.k_khong_nan_nhan >= x.k - 1e-9).all()
    assert sorted(x.index[x.k_cung_chu >= .99]) == [4, 20, 22]
    assert sorted(x.index[x.k_cung_chu.between(.9, .99)]) == [16, 21] and x.k_cung_chu[8] < .4
    assert sorted(x.index[x.k_moi_lo_hep >= .99]) == [4, 7, 8, 16, 20, 22] and (x.k_moi_lo_hep >= x.k_cung_chu).all() and x.phan_gia.max() < 1e-4

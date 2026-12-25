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


def test_so_da_do():
    """Chỉ hai vụ đạt điều kiện k ≥ 0,99 của mệnh đề về cờ với D = 100; ba vụ dưới 0,45."""
    x = pd.read_csv(D / "ti_trong_tuong.csv").set_index("vu")
    assert sorted(x.index) == [4, 7, 8, 16, 20, 21, 22, 23]
    assert sorted(x.index[x.k >= .99]) == [4, 20] and sorted(x.index[x.k < .45]) == [7, 8, 23]
    assert (x.k_khong_nan_nhan >= x.k - 1e-9).all()

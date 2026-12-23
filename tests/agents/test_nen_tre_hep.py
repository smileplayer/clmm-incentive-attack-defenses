"""Đo phần thanh khoản trẻ và hẹp ở tick đang hoạt động (ket_qua/that/phan_ung_lp/do_nen_tre_hep.py)."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

F = Path(__file__).resolve().parents[2] / "ket_qua" / "that" / "phan_ung_lp" / "do_nen_tre_hep.py"
s = importlib.util.spec_from_file_location("do_nen_tre_hep", F)
n = importlib.util.module_from_spec(s)
s.loader.exec_module(n)
G = 3600


def _do(ev, mau, **k):
    d = pd.DataFrame(ev, columns=["ts", "id", "d", "tickLower", "tickUpper"])
    return n.lat(d, mau, nhom=lambda i: "tuong" if i == "T" else "khac", **k)


def test_tach_tre_hep_khoi_cu_va_rong():
    ev = [(0, "a", 10, 0, 1), (200 * G, "b", 20, 0, 1), (200 * G, "c", 40, -50, 50)]
    r = _do(ev, [(201 * G, 0)], H=168, w_min=10)[0]
    assert r["khac"] == 70 and r["khac_th"] == 20


def test_chi_tinh_vi_the_phu_tick():
    ev = [(0, "a", 10, 5, 6), (0, "b", 3, 0, 1)]
    assert _do(ev, [(G, 0)], H=168, w_min=10)[0]["khac"] == 3


def test_rut_mot_phan_lay_lo_tre_nhat_cua_vi_the_do():
    ev = [(0, "a", 11, 0, 1), (100 * G, "b", 5, 0, 1), (200 * G, "a", 9, 0, 1), (201 * G, "a", -10, 0, 1)]
    r = _do(ev, [(202 * G, 0)], H=168, w_min=10)[0]
    assert r["khac"] == 15 and r["khac_th"] == 5


def test_tach_nhom_theo_vi_the():
    ev = [(0, "T", 7, 0, 1), (0, "b", 3, 0, 1)]
    r = _do(ev, [(G, 0)], H=168, w_min=10)[0]
    assert (r["tuong"], r["khac"]) == (7, 3)


def test_mau_phai_xep_theo_thoi_gian():
    with pytest.raises(ValueError):
        _do([], [(2, 0), (1, 0)], H=168, w_min=10)

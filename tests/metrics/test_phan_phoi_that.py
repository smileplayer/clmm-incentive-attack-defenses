import math

import numpy as np
import pandas as pd
import pytest

from metrics.phan_phoi_that import do_luong_nen, ks_log, lich_tan_cong, phan_vi, tick_spacing

MOC = pd.DataFrame({"block": [0, 100_000], "ts": [0, 100_000 * 3600]})


def _ev(rows):
    d = pd.DataFrame(rows, columns=["block", "kind", "tick_lower", "tick_upper", "L"])
    d["tx_index"], d["log_index"] = 0, np.arange(len(d))
    return d


def test_tick_spacing_la_uoc_chung():
    ev = _ev([(1, "mint", -20, 30, 1.0), (2, "mint", 10, 40, 1.0)])
    assert tick_spacing(ev) == 10


def test_lich_dung_giu_rut():
    ev = _ev([(100, "mint", 5, 6, 60.0), (110, "mint", 5, 6, 40.0),
              (150, "burn", 5, 6, 70.0), (160, "burn", 5, 6, 30.0),
              (120, "mint", 0, 1000, 1e6)])
    r = lich_tan_cong(ev, MOC, 5, 100, 170, nen_L=10.0)
    assert r["L_dinh"] == pytest.approx(100.0)
    assert r["so_lan_nap"] == 2 and r["ty_trong_nap"] == "0.600;0.400"
    assert r["ty_trong_lan_dau"] == pytest.approx(0.6)
    assert r["thoi_gian_dung_gio"] == pytest.approx(10.0)
    assert r["thoi_gian_giu_gio"] == pytest.approx(40.0)
    assert r["thoi_gian_rut_gio"] == pytest.approx(10.0)
    assert r["so_lat_rut"] == 2
    assert r["khoang_rut_tb_gio"] == pytest.approx(20.0)
    assert r["ty_so_nen"] == pytest.approx(10.0)
    assert r["do_rong_boi"] == pytest.approx(1.0 / r["ts"])


def test_khong_xuong_toi_20pct_thi_nan():
    ev = _ev([(100, "mint", 5, 6, 100.0), (150, "burn", 5, 6, 10.0)])
    r = lich_tan_cong(ev, MOC, 5, 100, 170)
    assert math.isnan(r["thoi_gian_rut_gio"]) and math.isnan(r["ty_so_nen"])
    assert math.isnan(r["thoi_gian_giu_gio"]) is False


def test_khong_co_vi_the_hep_thi_nan():
    ev = _ev([(100, "mint", 0, 5000, 1.0), (101, "mint", 1, 2, 1.0)])
    r = lich_tan_cong(ev, MOC, 5, 100, 170)
    assert r["so_su_kien_hep"] == 0 and math.isnan(r["L_dinh"])


def test_phan_vi_kich_thuoc():
    x = np.arange(1, 101, dtype=float)
    q = phan_vi(x, "kt")
    assert q["kt_p50"] == pytest.approx(50.5) and q["kt_p10"] == pytest.approx(10.9)
    assert all(math.isnan(v) for v in phan_vi(np.array([]), "kt").values())


def test_ks_log_hop_lognormal():
    rng = np.random.default_rng(0)
    k = ks_log(rng.lognormal(1.0, 0.5, 5000))
    assert k["mu"] == pytest.approx(1.0, abs=0.03) and k["sigma"] == pytest.approx(0.5, abs=0.03)
    assert k["ks_lognormal"] < 0.03 and k["hop_nhat"] == "lognormal"
    assert math.isnan(ks_log(np.ones(5))["ks_lognormal"])


def test_do_luong_nen_cuong_do_va_ty_le_mua():
    a0 = [-1e18] * 4 + [1e18] * 6
    from metrics.thoi_gian_block import BLOCK_MAXWELL
    b0 = BLOCK_MAXWELL + 1000
    sw = pd.DataFrame(dict(block=np.arange(10) * 100 + b0 + 0.0, a0=a0, a1=[-x * 2 for x in a0],
                           L=[1e20] * 10, sqrtP=[1.0] * 10))
    r = do_luong_nen(sw, b0, b0 + 9600)
    assert r["n_swap_mau"] == 10 and r["swap_moi_gio"] == pytest.approx(600.0)
    assert r["ty_le_mua0_lenh"] == pytest.approx(0.4) and r["ty_le_mua0_khoi_luong"] == pytest.approx(0.4)
    assert r["kt_token1_p50"] == pytest.approx(2.0)
    assert r["kt_chuan_p50"] == pytest.approx(2e18 / 1e20)


def test_do_luong_nen_gio_theo_thoi_gian_that():
    from metrics.thoi_gian_block import BLOCK_MAXWELL
    b0 = BLOCK_MAXWELL - 100_000
    sw = pd.DataFrame(dict(block=np.arange(10) * 100 + b0 + 0.0, a0=[-1e18] * 10, a1=[2e18] * 10, L=[1e20] * 10, sqrtP=[1.0] * 10))
    assert do_luong_nen(sw, b0, b0 + 9600)["gio_pha"] == pytest.approx(4.0)
    moc = pd.DataFrame(dict(block=[b0, b0 + 9600], ts=[0, 9600 * 1.25]))
    r = do_luong_nen(sw, b0, b0 + 9600, moc)
    assert r["gio_pha"] == pytest.approx(9600 * 1.25 / 3600) and r["swap_moi_gio"] == pytest.approx(10 * 120 / r["gio_pha"])

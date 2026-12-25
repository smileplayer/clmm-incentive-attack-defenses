"""Thiệt hại quy về cả tick: thanh khoản nạn nhân còn kẹt lúc rút nhân với phần mất khi tick đổi trọn từ token1 sang token0. Không phụ thuộc nạn
nhân nạp lúc giá nằm ở đâu trong tick, khác với thiệt hại so với giữ token."""
import math

import numpy as np
import pandas as pd
import pytest

from metrics.gd2 import thiet_hai_ca_tick


def _d(**k):
    return pd.DataFrame([{"LV_chia_LA": 0.5, "L_A": 1e7, "m_LA": 0.1, "do_sap": -0.4, **k}])


def test_dung_cong_thuc_doi_tron_tick():
    z = math.sqrt(1.0001)
    L = 0.5 * 1e7
    assert thiet_hai_ca_tick(_d()).iloc[0] == pytest.approx(L * ((z - 1) - 0.6 * (1 - 1 / z)), rel=1e-12)


def test_cot_L_A_da_nhan_co_tuong():
    assert thiet_hai_ca_tick(_d(m_LA=1.0)).iloc[0] == thiet_hai_ca_tick(_d(m_LA=0.01)).iloc[0]


def test_tuyen_tinh_theo_thanh_khoan_va_bang_khong_khi_khong_sap():
    assert thiet_hai_ca_tick(_d(LV_chia_LA=1.0)).iloc[0] == pytest.approx(2 * thiet_hai_ca_tick(_d()).iloc[0])
    for khong_sap in (-0.0999, 0.0, np.nan):
        assert thiet_hai_ca_tick(_d(do_sap=khong_sap)).iloc[0] == 0.0
    assert thiet_hai_ca_tick(_d(LV_chia_LA=np.nan)).iloc[0] == 0.0
    assert thiet_hai_ca_tick(_d(LV_chia_LA=-1e-9)).iloc[0] == 0.0


def test_gia_ve_khong_thi_mat_het_phan_token1():
    z = math.sqrt(1.0001)
    assert thiet_hai_ca_tick(_d(do_sap=-1.0)).iloc[0] == pytest.approx(5e6 * (z - 1), rel=1e-12)

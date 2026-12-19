"""Nạn nhân rút một phần mà bể số nguyên (int_nhanh) làm tròn thành rút hết.

Lỗi gặp 12/12 (quet_hai_nan_nhan): vụ 0x30d5_254139, pwr, adaptive, seed 3, engine int_nhanh. Nạn nhân rút
rut = L_p − 6e-11 (sai số float của can_rut); PoolInt.burn coi phần còn lại ≤ 1e-12·L là 0 nên rút hết và bỏ vị thế
khỏi positions(), còn victim vẫn giữ pid trong vi_the (vì rut < L_p). Lần rút sau, next(...) không thấy pid →
StopIteration. Sửa: pid không còn trong bể thì bỏ khỏi vi_the và đi tiếp. Lượt không gặp lỗi không đổi (test SHA-256).
"""
import warnings
from pathlib import Path

import pytest

import scenarios.quet_gd2 as Q
from scenarios.quet_vu_that import danh_sach_vu


VU_MOI = Path(__file__).resolve().parents[2] / "ket_qua" / "that" / "tham_so_vu_moi.csv"


@pytest.mark.skipif(not VU_MOI.exists(), reason="thiếu tham_so_vu_moi.csv")
def test_rut_mot_phan_thanh_rut_het_khong_loi():
    warnings.filterwarnings("ignore")
    vu = [v for v in danh_sach_vu(k_max=1.01, bo_vu="moi") if v["id"] == "VU_0x30d5_254139"][0]
    bang = {"pwr": Q.BIEN_PHAP_TDSC["pwr"]}
    r = Q.dong_ket_qua(vu, "pwr", "adaptive", 3, None, bang, "f001",
                       cfg_them={"engine": "int_nhanh"})
    assert r["t_rut"] is not None


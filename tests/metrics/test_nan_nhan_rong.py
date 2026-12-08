"""Nạn nhân dải rộng dưới phí theo độ rộng (lưới --tdsc_wid): nạn nhân tự chọn w > 1 tick nhưng vẫn phủ tick tường và
hứng cú xả, nên phải được đếm là nạn nhân và có lỗ; nhận diện dùng cùng độ rộng w_victim_chon như attacker_profit."""
import json
import warnings

import pytest

from scenarios.batch import FILE_TO_HOP
from scenarios.quet_gd2 import _viec_tdsc_wid, dong_ket_qua


def _dong(bp: str) -> dict:
    warnings.filterwarnings("ignore")
    ds = json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))[:1]
    vu, bp_, vt, sd, fs, bang, ex = next(v for v in _viec_tdsc_wid(ds, 1)
                                         if v[1] == bp and v[2] == "adaptive" and v[6]["cot"]["ke_tan_cong"] == 1)
    return dong_ket_qua(vu, bp_, vt, sd, fs, bang, "f001", dict(ex["cfg"]), ex["cot"])


def test_nan_nhan_dai_rong_duoc_dem_va_co_lo():
    r = _dong("wid_a1.0_w50")
    assert r["n_victims"] >= 1
    assert r["victim_loss_full"] > 0
    assert r["dc_excess"] > 0


def test_khong_phong_thu_mot_tick_khong_doi():
    r = _dong("khong")
    assert r["n_victims"] >= 1 and r["victim_loss_full"] > 0

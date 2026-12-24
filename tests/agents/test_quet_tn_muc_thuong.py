"""Lưới sát thật bản chính chỉ có thưởng 5 lần phí; hai kiểu `_s3` và `_s8` (hai đầu khoảng ước 0,03–0,08% từ dữ liệu) chỉ đổi mức thưởng, mọi khóa khác giữ nguyên.

Hai lượt phí nên farmer hết lời khi thưởng còn dưới 2 lần phí. Trả trễ 168 giờ nhân thưởng với 0,995^168 = 0,43:
3 × 0,43 < 2 (hết farm), 5 × 0,43 = 2,15 (vừa đủ lời), 8 × 0,43 > 2 (vẫn farm).
"""
import pytest

from scenarios.batch import cau_hinh_bien_the
from scenarios.quet_gd2 import BIEN_PHAP_TDSC
from scenarios.quet_tn_that import cfg_kieu, kich_ban
from scenarios.run import run_frame

GOC, BT = "that_v2_2chieu_gx", "f001_sau045_that"
VU = {v["id"]: v for v in kich_ban()}


@pytest.mark.parametrize("ten,sigma", [("_s3", 3e-4), ("_s8", 8e-4)])
@pytest.mark.parametrize("vu", ["L27_08", "LOG_1"])
def test_chi_doi_muc_thuong(ten, sigma, vu):
    a, b = cfg_kieu(VU[vu], GOC, BT), cfg_kieu(VU[vu], GOC + ten, BT)
    assert a.pop("sigma") == 5e-4 and b.pop("sigma") == sigma and a == b


def farm(kieu, bp):
    vu = VU["L27_08"]
    cfg = {**cau_hinh_bien_the(vu, BT), **cfg_kieu(vu, kieu, BT), "victim_type": "adaptive", "defense": BIEN_PHAP_TDSC[bp]}
    df = run_frame(cfg, 0)
    s = df[(df.kind == "swap") & df.owner.str.startswith("farmer") & (df.t < cfg["t_0"])]
    return s.amount1.sum()


def test_tra_tre_chi_dung_farm_khi_thuong_thap():
    ti_le = {k: farm(GOC + k, "delay168") / farm(GOC + k, "khong") for k in ("_s3", "_s8")}
    assert ti_le["_s3"] < 0.01 and ti_le["_s8"] > 0.9

"""Nạn nhân toàn tri dưới trả thưởng trễ: thưởng biên sau chiết khấu không còn lớn hơn phí thì farmer nghỉ, nên V = 0.
Số mốc đầu-cuối lấy từ mã ở HEAD trước khi sửa (nền f001, arb_truoc_nn, seed 0)."""
import warnings
from types import SimpleNamespace

import pytest

from agents.victim import VictimToanTri
from defenses.thuong import LichTraThuong
from scenarios.quet_gd2 import danh_sach_viec, dong_ket_qua, ti_so_kich_ban

HE_SO_168 = LichTraThuong.tu_defense({"name": "delay", "D": 168, "chiet_khau": 0.995}).he_so_cam_nhan
POOL = SimpleNamespace(fee=1e-4)


@pytest.mark.parametrize("sigma_bien, ky_vong", [(2e-4, 0.0), (4e-4, 1000.0)])
def test_uoc_V_theo_thuong_bien_sau_chiet_khau(sigma_bien, ky_vong):
    nn = VictimToanTri("victim:0", V=1000.0, c_V=1e-8, sigma_bien=sigma_bien, chiet_khau_thuong=HE_SO_168)
    assert nn.uoc_V(0, POOL) == ky_vong


def test_uoc_V_khong_chiet_khau_giu_V():
    nn = VictimToanTri("victim:0", V=1000.0, c_V=1e-8, sigma_bien=0.5e-4)
    assert nn.uoc_V(0, POOL) == 1000.0


def test_co_chiet_khau_thi_can_sigma_bien():
    with pytest.raises(ValueError):
        VictimToanTri("victim:0", V=1000.0, c_V=1e-8, chiet_khau_thuong=HE_SO_168)


VIEC = danh_sach_viec("tdsc", seeds=1)


def _chay(sid: str, bp: str, loai: str = "omniscient") -> dict:
    vu, bp, loai, sd, fs, bang, ex = next(
        v for v in VIEC if v[0]["id"] == sid and v[1] == bp and v[2] == loai and v[6]["cot"]["ke_tan_cong"] == 1)
    cfg = {**ex["cfg"], "arb_truoc_nn": True}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if loai == "adaptive":
            cfg["he_so_c_V_thich_nghi"] = ti_so_kich_ban(vu, "f001", dict(cfg))
        return dong_ket_qua(vu, bp, loai, sd, fs, bang, "f001", cfg, {})


def test_delay168_thuong_bien_duoi_phi_nan_nhan_khong_nap():
    assert _chay("L27_12", "delay168")["LV_chia_LA"] == 0.0


def test_delay168_thuong_bien_tren_phi_nan_nhan_nap_nhu_khong_phong_thu():
    r = _chay("L27_04", "delay168")
    assert r["LV_chia_LA"] > 0
    assert r["LV_chia_LA"] == pytest.approx(_chay("L27_04", "khong")["LV_chia_LA"], rel=1e-9)


MOC = {
    ("L27_12", "khong", "omniscient"): (0.11779692001934275, 205.5986331182089, 1020.5858754371402, 763725.3229978428),
    ("L27_12", "cap50", "omniscient"): (0.0, 0.0, 4.3291947804391384e-10, 417462.71680811216),
    ("L27_12", "warn40", "omniscient"): (0.0, 0.0, 4.3655745685100555e-10, 763725.3229978428),
    ("L27_12", "pwr", "omniscient"): (0.0, 0.0, 4.474713932722807e-10, 59016.61611317522),
    ("L27_12", "delay168", "adaptive"): (0.0, 0.0, 4.474713932722807e-10, 63701.601255108726),
    ("L27_04", "delay168", "omniscient"): (0.11755977060209409, 53.254528859018365, 77.37018654992426,
                                           637025.5041788695),
    ("LOG_1", "delay168", "omniscient"): (0.24967175542340278, 127.75541335859862, 216.2530112660279,
                                          131343.23236484718),
}


@pytest.mark.parametrize("khoa", list(MOC), ids=["-".join(k) for k in MOC])
def test_truong_hop_khac_khong_doi(khoa):
    r = _chay(*khoa)
    do = (r["LV_chia_LA"], r["victim_loss_full"], r["dc_excess"], r["vol_farmer"])
    assert do == pytest.approx(MOC[khoa], rel=1e-9)

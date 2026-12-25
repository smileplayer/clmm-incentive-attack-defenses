"""Kiểu lưới đặt phần khối lượng không vì thưởng theo số đo lúc rút của từng vụ thật, thay cho cỡ lệnh nền của kịch bản."""
import json
import math
from pathlib import Path

import pytest

from scenarios import quet_tn_that as tn
from scenarios.quet_gd2 import cau_hinh_bien_the
from scenarios.run import run_frame

BT = "f001_sau045_that"
GOC = Path(__file__).resolve().parents[2]
DO = json.loads((GOC / "ket_qua/that/phan_ung_lp/nen_luc_rut_v2.json").read_text(encoding="utf-8"))
DS = tn.kich_ban()
COT = {"nentren": "khac_24h", "nenduoi": "mot_chieu_24h"}


@pytest.mark.parametrize("goc", ["that_v2_2chieu_gx", "that_v2_2chieu_gx_kh_ap", "that_v2_2chieu_gx_e1"])
@pytest.mark.parametrize("dau", ["nentren", "nenduoi"])
def test_co_lenh_nen_theo_ti_le_do_o_vu_that(goc, dau):
    for vu in DS[::5]:
        a, b = tn.cfg_kieu(vu, goc, BT), tn.cfg_kieu(vu, f"{goc}_{dau}", BT)
        c = cau_hinh_bien_the(vu, BT)
        o = DO[tn.vu_con_tuong(vu["id"], "_v2")["vu_id"]]
        r = o[COT[dau]] / (o["khac_24h"] + o["farm_24h"])
        co = b.pop("bg_size")
        nen = 12 * c["bg_rate"] * co * math.exp(0.125) / (c["n_farmers"] * c["Q"])
        assert tn.HE_SO_NEN * nen == pytest.approx(r / (1 - r), rel=1e-9)
        assert "bg_size" not in a and a == b


def _phan_khong_vi_thuong(vu, kieu):
    phi = {}
    for ten, bao in (("khong", None), ("tat", {"name": "cap", "ty_le": 0.0})):
        c = {**cau_hinh_bien_the(vu, BT), "victim_type": "adaptive", **tn.cfg_kieu(vu, kieu, BT)}
        if bao:
            c["defense"] = bao
        d = run_frame(c, 0)
        t = d.attrs["meta"]["t_rut"]
        s = d[(d.kind == "swap") & d.t.between(t - 24, t - 1)]
        phi[ten] = float(s.amount1.abs().sum())
    return phi["tat"] / phi["khong"]


def test_chay_that_ra_gan_ti_le_can_dat():
    vu = next(v for v in DS if tn.vu_goc(v["id"], "that_v2_2chieu_gx") == 8)
    o = DO[tn.vu_con_tuong(vu["id"], "_v2")["vu_id"]]
    r = o["khac_24h"] / (o["khac_24h"] + o["farm_24h"])
    tren, duoi = (_phan_khong_vi_thuong(vu, f"that_v2_2chieu_gx_{d}") for d in ("nentren", "nenduoi"))
    assert tren == pytest.approx(r, abs=0.12)
    assert duoi < 0.2 and duoi < tren

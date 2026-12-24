"""Khóa `arb_theo_phi`: arbitrageur chỉ giao dịch phần có lời sau phí, nên giá bể được lệch giá ngoài tới một lần phí."""
import math

import pandas as pd
import pytest

from agents.arb import Arbitrageur
from engine import Pool, sqrt_price_at_tick
from scenarios import quet_gd2 as q
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

FEE = 0.003


class ThiTruong:
    def __init__(self, p_e):
        self.p_e = p_e

    def external_price(self, t):
        return self.p_e


def be() -> Pool:
    p = Pool(FEE, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    p.mint("bg:1", -5000, 5000, 1e6)
    return p


def cfg(**k):
    return dict(cau_hinh_bien_the({"id": "ARB_PHI", "k": 0.6}, "f001_sau045_that_s5"),
                **{"farmer_hai_chieu": True, "gia_ngoai_luc_xa": True, "arb_truoc_nn": True, "bg_tuoi_dau": 720, **k})


@pytest.mark.parametrize("lech", [-0.0029, -0.001, 0.0, 0.001, 0.0029])
def test_trong_dai_phi_thi_dung_yen(lech):
    p = be()
    Arbitrageur(theo_phi=True).act(0, p, ThiTruong(p.sqrt_price ** 2 * (1 + lech)))
    assert not [r for r in p.log.rows if r["kind"] == "swap"]


@pytest.mark.parametrize("lech", [-0.05, -0.0035, 0.0035, 0.05])
def test_ngoai_dai_thi_dung_o_mep_va_co_lai(lech):
    p = be()
    p_e = p.sqrt_price ** 2 * (1 + lech)
    Arbitrageur(theo_phi=True).act(0, p, ThiTruong(p_e))
    x = next(r for r in p.log.rows if r["kind"] == "swap")
    P = p.sqrt_price ** 2
    assert P == pytest.approx(p_e * (1 - FEE) if lech > 0 else p_e / (1 - FEE), rel=1e-12)
    assert -x["amount1"] - p_e * x["amount0"] > 0
    q_them = p.quote_swap(zero_for_one=lech < 0, amount_in=1.0 if lech < 0 else p_e)
    ra = q_them.amount_out - p_e if lech < 0 else p_e * q_them.amount_out - p_e
    assert ra <= 1e-6


def test_mac_dinh_van_keo_dung_gia_ngoai():
    p = be()
    p_e = p.sqrt_price ** 2 * 1.001
    Arbitrageur().act(0, p, ThiTruong(p_e))
    assert p.sqrt_price ** 2 == pytest.approx(p_e, rel=1e-12)


def test_khoa_sai_bao_loi_va_vang_mat_thi_nhu_cu():
    with pytest.raises(ValueError, match="arb_theo_phi"):
        run_frame(cfg(arb_theo_phi=1), 0)
    pd.testing.assert_frame_equal(run_frame(cfg(), 0), run_frame(cfg(arb_theo_phi=False), 0))


def test_arb_khong_bao_gio_lo():
    """Trên cả lượt chạy, mọi lệnh arb đều có lời theo giá ngoài của giờ đó; bản cũ thì có lệnh lỗ."""
    def lai(b):
        df = run_frame(cfg(arb_theo_phi=b), 0)
        x = df[(df.kind == "swap") & (df.owner == "arb:0")]
        gia = df[df.kind == "step"].groupby("t").external_price.last()
        return (-x.amount1 - x.t.map(gia) * x.amount0) / x.amount1.abs()
    assert lai(False).min() < -1e-6 and lai(True).min() > -1e-9 and len(lai(True)) > 10


def test_co_trong_cac_luoi():
    from scenarios.quet_tn_that import KIEU
    assert q.CO_THEM["arb_theo_phi"] == "_ap"
    assert KIEU["that_v2_2chieu_gx_ap"] == {**KIEU["that_v2_2chieu_gx"], "arb_theo_phi": True}
    assert KIEU["that_v2_2chieu_gx_kh_ap"] == {**KIEU["that_v2_2chieu_gx_kh"], "arb_theo_phi": True}

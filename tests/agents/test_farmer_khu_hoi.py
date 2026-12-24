"""Khóa `farmer_khu_hoi`: ví cày mua rồi bán lại ngay trong bể, chỉ tốn hai lần phí, không chịu trượt giá và không ăn chênh giá ngoài."""
import pandas as pd
import pytest

from agents.farmer import Farmer, thuong_tuyen_tinh
from defenses.pwr import PWR
from engine import Pool, sqrt_price_at_tick
from scenarios import quet_gd2 as q
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

FEE = 0.0001
C = 1 - (1 - FEE) ** 2


class ThiTruong:
    def __init__(self, p_e):
        self.p_e = p_e

    def external_price(self, t):
        return self.p_e


def be(L: float = 1e8) -> Pool:
    p = Pool(FEE, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    p.mint("bg:1", -5000, 5000, L)
    return p


def farmer(sigma=5e-4, khu_hoi=True, **k):
    return Farmer("farmer:0", thuong_tuyen_tinh(sigma, 1e9), Q=1e9, v_tran=50.0, hai_chieu=True, khu_hoi=khu_hoi, **k)


def cfg(**k):
    return dict(cau_hinh_bien_the({"id": "KHU_HOI", "k": 0.6}, "f001_sau045_that_s5"),
                **{"farmer_hai_chieu": True, "farmer_khu_hoi": True, "gia_ngoai_luc_xa": True, "arb_truoc_nn": True, "bg_tuoi_dau": 720, **k})


@pytest.mark.parametrize("p_e", [0.5, 1.0, 2.0])
def test_loi_ich_chi_mat_hai_lan_phi_va_khong_theo_gia_ngoai(p_e):
    assert farmer().loi_ich(be(1e4), p_e, 20.0) == pytest.approx((5e-4 - C) * 20.0, rel=1e-12)


@pytest.mark.parametrize("L", [1e4, 1e8])
def test_ban_lai_het_token_trong_cung_be_va_ton_dung_hai_lan_phi(L):
    p, f = be(L), farmer()
    z = p.sqrt_price
    f.act(0, p, ThiTruong(z ** 2))
    mua, ban = [r for r in p.log.rows if r["kind"] == "swap"]
    assert mua["amount1"] == pytest.approx(50.0) and mua["amount0"] + ban["amount0"] == pytest.approx(0.0, abs=1e-9)
    assert mua["amount1"] + ban["amount1"] == pytest.approx(C * 50.0, rel=0.02)
    assert p.sqrt_price == pytest.approx(z, rel=2e-6) and f.v_cua_so == pytest.approx(50.0)


def test_be_mong_van_cay_du_tran_con_ban_mot_luot_thi_khong():
    p = be(1e3)
    p_e = p.sqrt_price ** 2
    assert farmer().ke_hoach(p, p_e)[0] == pytest.approx(50.0)
    assert farmer(khu_hoi=False).ke_hoach(p, p_e)[0] < 5.0


def test_thuong_duoi_hai_lan_phi_thi_nghi_du_gia_ngoai_cao_hon():
    p = be()
    assert farmer(1.9e-4).ke_hoach(p, 1.01 * p.sqrt_price ** 2) == (0.0, 0.0)
    assert farmer(1.9e-4, khu_hoi=False).ke_hoach(p, 1.01 * p.sqrt_price ** 2)[0] > 0


def test_pwr_giu_het_thuong_thi_nghi():
    p = be()
    p.t = 200
    p.burn(next(iter(p.positions())).id, 1e8)
    p.mint("attacker:0", 0, 1, 1e8)
    assert farmer(pwr=PWR(168, 10, 1.0)).ke_hoach(p, p.sqrt_price ** 2) == (0.0, 0.0)


def test_khoa_sai_thi_bao_loi():
    with pytest.raises(ValueError, match="farmer_hai_chieu"):
        run_frame(cfg(farmer_hai_chieu=False), 0)
    with pytest.raises(ValueError, match="bool"):
        run_frame(cfg(farmer_khu_hoi=1), 0)


def _bang(**k):
    df = run_frame(cfg(**k), 0)
    return df[(df.role == "farmer") & (df.kind == "swap")]


def test_moi_lan_mua_ban_lai_ngay():
    x = _bang()
    mua, ban = x[x.amount1 > 0], x[x.amount1 < 0]
    assert len(mua) == len(ban) > 100 and (ban.seq.to_numpy() - mua.seq.to_numpy() == 1).all()
    assert (mua.amount0.to_numpy() + ban.amount0.to_numpy()) == pytest.approx(0.0, abs=1e-6)


def test_vang_mat_thi_log_nhu_cu():
    goc = cfg()
    goc.pop("farmer_khu_hoi")
    a, b = run_frame(goc, 0), run_frame({**goc, "farmer_khu_hoi": False}, 0)
    pd.testing.assert_frame_equal(a, b)


@pytest.mark.parametrize("tre", [0, 3])
@pytest.mark.parametrize("bp", ["khong", "pwr"])
def test_phat_lai_khong_bo_ai_thi_ra_dung_tien_xa(tre, bp):
    """Không có nạn nhân: phát lại từ lúc rút tường phải ra đúng số tiền xả trong log, kể cả khi farmer còn cày giữa lúc rút và lúc xả."""
    d = q.BIEN_PHAP_TDSC[bp]
    df = run_frame(cfg(n_victims=0, tre_xa=tre, **({"defense": d} if d else {})), 0)
    xa = df[(df.kind == "swap") & (df.owner == "attacker:0") & (df.amount0 > 0)]
    r = q.phat_lai_ban_thang(df)
    assert r["ban_thang"] - r["x_left"] * df.attrs["meta"]["c_A"] == pytest.approx(-xa.amount1.sum(), rel=1e-6)


def test_co_trong_cac_luoi():
    from scenarios.quet_tn_that import KIEU
    assert q.CO_THEM["farmer_khu_hoi"] == "_kh"
    assert KIEU["that_v2_2chieu_gx_kh"] == {**KIEU["that_v2_2chieu_gx"], "farmer_khu_hoi": True}

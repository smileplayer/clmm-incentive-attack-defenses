"""Khóa `farmer_hai_chieu`: ví cày mua rồi bán lại trong cùng bể nên trả phí cả hai lượt. Tắt (mặc định) thì log trùng từng bit."""
import pandas as pd
import pytest

from agents.farmer import Farmer, thuong_tuyen_tinh
from agents.victim import VictimToanTri
from defenses.pwr import PWR
from engine import Pool, sqrt_price_at_tick
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

FEE = 0.0001


def be(ti_le_tre: float = 0.0) -> Pool:
    """Bể dày 1e8 ở tick 0, trong đó phần `ti_le_tre` là lô mới và hẹp."""
    p = Pool(FEE, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    p.mint("bg:1", -5000, 5000, 1e8 * (1 - ti_le_tre))
    p.t = 200
    if ti_le_tre:
        p.mint("attacker:0", 0, 1, 1e8 * ti_le_tre)
    return p


def farmer(sigma, hai_chieu, **k):
    return Farmer("farmer:0", thuong_tuyen_tinh(sigma, 1e9), Q=1e9, v_tran=50.0, hai_chieu=hai_chieu, **k)


def goc(**k):
    return dict(cau_hinh_bien_the({"id": "HAI_CHIEU", "k": 0.6}, "f001"), **k)


def test_loi_ich_tru_them_phi_luot_ban():
    p, v = be(), 20.0
    p_e = p.sqrt_price ** 2
    r = p.quote_swap(zero_for_one=False, amount_in=v)
    mot, hai = (farmer(4e-4, h).loi_ich(p, p_e, v) for h in (False, True))
    assert mot == pytest.approx(4e-4 * v - (v - p_e * r.amount_out), rel=1e-12)
    assert mot - hai == pytest.approx(FEE * p_e * r.amount_out, rel=1e-6)


@pytest.mark.parametrize("pwr", [None, PWR()])
def test_dao_ham_khop_sai_phan_cua_loi_ich(pwr):
    p, v, h = be(0.3), 20.0, 0.5
    p_e, fa = p.sqrt_price ** 2, farmer(9e-4, True, pwr=pwr)
    sai_phan = (fa.loi_ich(p, p_e, v + h) - fa.loi_ich(p, p_e, v - h)) / (2 * h)
    assert fa.dao_ham(p, p_e, v) == pytest.approx(sai_phan, abs=2e-8)


@pytest.mark.parametrize("sigma,mot,hai", [(0.9 * FEE, 0, 0), (1.5 * FEE, 50, 0), (2.5 * FEE, 50, 50)])
def test_nguong_nghi_doi_tu_mot_lan_phi_sang_hai_lan(sigma, mot, hai):
    p = be()
    assert [farmer(sigma, h).ke_hoach(p, p.sqrt_price ** 2)[0] for h in (False, True)] == [pytest.approx(mot), pytest.approx(hai)]


@pytest.mark.parametrize("pi,mot,hai", [(0.4, 50, 50), (0.6, 50, 0), (0.8, 0, 0)])
def test_nguong_pi_cua_pwr(pi, mot, hai):
    """σ/phí = 4: trả một chiều thì nghỉ khi π > 0,75, trả hai chiều thì nghỉ khi π > 0,5."""
    p = be(pi)
    assert [farmer(4 * FEE, h, pwr=PWR()).ke_hoach(p, p.sqrt_price ** 2)[0] for h in (False, True)] == [pytest.approx(mot), pytest.approx(hai)]


def test_tat_khoa_thi_log_trung_tung_bit():
    a, b = run_frame(goc(victim_type="adaptive"), 0), run_frame(goc(victim_type="adaptive", farmer_hai_chieu=False), 0)
    pd.testing.assert_frame_equal(a, b, check_exact=True)


def _khoi_luong(**k):
    """Khối lượng farmer mua lúc tường đứng, khi giá ngoài đứng yên; lúc khác farmer còn mua chênh giá, không phải cày thưởng."""
    c = goc(victim_type="adaptive", bg_size=1e-6, **k)
    df = run_frame(c, 0)
    return float(df[(df.kind == "swap") & (df.role == "farmer") & (df.t > c["t_m"]) & (df.t < c["t_0"])].amount1.clip(lower=0).sum())


def test_luot_chay_tra_tre_farmer_nghi_khi_tinh_hai_chieu():
    """delay168: thưởng còn 0,995^168 = 0,43 giá trị, nhân σ/phí = 4 được 1,72: hơn một lần phí, kém hai lần phí."""
    d = {"name": "delay", "D": 168, "chiet_khau": 0.995}
    assert goc()["sigma"] == pytest.approx(4 * goc()["fee"])
    assert _khoi_luong(defense=d) > 1e5 and _khoi_luong(defense=d, farmer_hai_chieu=True) == 0
    assert _khoi_luong(farmer_hai_chieu=True) == pytest.approx(_khoi_luong(), rel=1e-3)


@pytest.mark.parametrize("ck,mot,hai", [(0.2, 4.0, 4.0), (0.43, 10.0, 4.0), (0.6, 10.0, 10.0)])
def test_nan_nhan_toan_tri_biet_farmer_tra_hai_chieu(ck, mot, hai):
    be_ = type("B", (), {"fee": FEE})()
    v = [VictimToanTri("victim:0", V=10.0, c_V=1.0, V_nen=4.0, sigma_bien=4 * FEE, chiet_khau_thuong=ck, farmer_hai_chieu=h) for h in (False, True)]
    assert [x.uoc_V(0, be_) for x in v] == [mot, hai]


@pytest.mark.parametrize("pi,mot,hai", [(0.4, 10.0, 10.0), (0.6, 10.0, 0.0), (0.8, 0.0, 0.0)])
def test_nan_nhan_toan_tri_duoi_pwr(pi, mot, hai):
    p = be(pi)
    v = [VictimToanTri("victim:0", V=10.0, c_V=1.0, sigma_bien=4 * FEE, pwr=PWR(), farmer_hai_chieu=h) for h in (False, True)]
    assert [x.uoc_V(0, p) for x in v] == [mot, hai]


def test_toan_tri_khong_bien_phap_ma_thuong_khong_bu_hai_lan_phi():
    """σ = 1,5 phí: farmer hai chiều nghỉ hẳn dù không có biện pháp, nạn nhân toàn tri phải thấy điều đó."""
    k = dict(victim_type="omniscient", sigma=1.5 * FEE)
    nap = [len(d[(d.role == "victim") & (d.kind == "mint")]) for d in (run_frame(goc(**k, farmer_hai_chieu=h), 0) for h in (False, True))]
    assert nap[0] > 0 and nap[1] == 0


def test_phat_lai_ban_thang_dung_cung_chi_phi_farmer(monkeypatch):
    import agents.farmer as af
    from scenarios.quet_gd2 import phat_lai_ban_thang
    df, thay = run_frame(goc(victim_type="adaptive", farmer_hai_chieu=True, tre_xa=5), 0), []
    khoi = af.Farmer.__init__

    def ghi(self, *a, **k):
        khoi(self, *a, **k)
        thay.append(self.hai_chieu)
    monkeypatch.setattr(af.Farmer, "__init__", ghi)
    phat_lai_ban_thang(df)
    assert thay and all(thay)


def test_khoa_sai_kieu_va_chua_dung_cung_ke_tan_cong_cay_thuong():
    with pytest.raises(ValueError, match="farmer_hai_chieu"):
        run_frame(goc(farmer_hai_chieu=1), 0)
    with pytest.raises(ValueError, match="farmer_hai_chieu"):
        run_frame(goc(farmer_hai_chieu=True, attacker_farm_share=0.5), 0)

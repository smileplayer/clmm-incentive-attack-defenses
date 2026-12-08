"""Test PWR (Algorithm 1, bài TDSC Sec. 4.2): π = k cho tường tươi một tick (Theorem 3), lot già/rộng không bị trừ,
rút một phần, swap qua nhiều đoạn, và PWR không có lot trẻ trùng lượt không phòng thủ."""
import pytest

from defenses.pwr import PWR
from defenses.thuong import ten_bien_phap
from engine import Pool, sqrt_price_at_tick
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

L_BG = 1_000_000.0


def be_co_tuong(k: float, t_tuong: int = 200, w: int = 1, tick_tuong: int | None = None) -> tuple[Pool, int]:
    """Nền rộng cũ (mint t = 0) + tường mint ở t_tuong, chiếm phần k thanh khoản hoạt động của tick chứa giá."""
    pool = Pool(0.0001, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    pool.t = 0
    pool.mint("bg:1", -5000, 5000, L_BG)
    pool.t = t_tuong
    lo = pool.tick if tick_tuong is None else tick_tuong
    pid, _, _ = pool.mint("attacker:0", lo, lo + w, k / (1 - k) * L_BG)
    return pool, pid


@pytest.mark.parametrize("k", [0.3, 0.5, 0.8, 0.95])
def test_theorem3_tuong_tuoi_mot_tick_pi_bang_k(k):
    pool, _ = be_co_tuong(k)
    pwr = PWR(H=168, w_min=10, delta=1.0)
    r = pool.quote_swap(zero_for_one=False, amount_in=1.0)  # lệnh nhỏ, không ra khỏi tick tường
    assert r.tick_after == pool.tick
    assert pwr.pi_cua(pool, r) == pytest.approx(k, rel=1e-12)
    assert pwr.du_dieu_kien(pool, r) == pytest.approx(1.0 * (1 - k), rel=1e-9)
    assert pwr.ty_le_bien(pool, r) == pytest.approx(1 - k, rel=1e-12)


def test_delta_mot_phan():
    pool, _ = be_co_tuong(0.8)
    r = pool.quote_swap(zero_for_one=False, amount_in=1.0)
    assert PWR(delta=0.5).du_dieu_kien(pool, r) == pytest.approx(1 - 0.5 * 0.8, rel=1e-9)
    assert PWR(delta=0.0).du_dieu_kien(pool, r) == pytest.approx(1.0, rel=1e-12)


def test_tuong_gia_khong_bi_tru():
    pool, _ = be_co_tuong(0.8, t_tuong=10)
    pool.t = 10 + 168  # đúng H giờ sau: t − t_j < H sai → hết trẻ
    r = pool.quote_swap(zero_for_one=False, amount_in=1.0)
    assert PWR(H=168).pi_cua(pool, r) == 0.0
    pool.t = 10 + 167
    assert PWR(H=168).pi_cua(pool, r) == pytest.approx(0.8, rel=1e-12)


def test_tuong_rong_khong_bi_tru():
    pool, _ = be_co_tuong(0.8, w=10, tick_tuong=0)
    r = pool.quote_swap(zero_for_one=False, amount_in=1.0)
    assert PWR(w_min=10).pi_cua(pool, r) == 0.0
    assert PWR(w_min=11).pi_cua(pool, r) == pytest.approx(0.8, rel=1e-12)


def test_rut_mot_phan_tru_vao_lot():
    k = 0.8
    pool, pid = be_co_tuong(k)
    L_A = k / (1 - k) * L_BG
    pool.burn(pid, L_A / 2)
    r = pool.quote_swap(zero_for_one=False, amount_in=1.0)
    k_moi = (L_A / 2) / (L_A / 2 + L_BG)
    assert PWR().pi_cua(pool, r) == pytest.approx(k_moi, rel=1e-12)


def test_swap_qua_nhieu_doan_bang_trung_binh_co_trong_so():
    k = 0.8
    pool, _ = be_co_tuong(k)
    z_tren = sqrt_price_at_tick(pool.tick + 1)
    v_trong_tuong = (z_tren - pool.sqrt_price) * (L_BG / (1 - k)) / (1 - pool.fee)
    v = 3 * v_trong_tuong  # vượt qua tường sang vùng chỉ có nền
    r = pool.quote_swap(zero_for_one=False, amount_in=v)
    assert len(r.doan) >= 2
    assert r.doan[0][1] == pytest.approx(v_trong_tuong, rel=1e-9)
    assert PWR().pi_cua(pool, r) == pytest.approx(k * v_trong_tuong / v, rel=1e-9)
    assert PWR().ty_le_bien(pool, r) == pytest.approx(1.0)  # đoạn cuối không còn tường


def test_doan_khop_tong_luong_vao():
    pool, _ = be_co_tuong(0.5)
    for zfo, a in ((False, 5e6), (True, 3e6)):
        r = pool.quote_swap(zero_for_one=zfo, amount_in=a)
        assert sum(v for _, v, _ in r.doan) == pytest.approx(r.amount_in, rel=1e-12)


def test_ten_bien_phap_hop_le():
    assert ten_bien_phap({"name": "pwr"}) == "pwr"
    assert PWR.tu_defense({"name": "pwr", "H": 72, "w_min": 3}).H == 72
    assert PWR.tu_defense({"name": "cap", "ty_le": 0.5}) is None
    assert PWR.tu_defense(None) is None


def _tom_tat(df):
    sw = df[df.kind == "swap"]
    return (len(sw), round(float(sw.amount1.abs().sum()), 6),
            round(float(df[df.kind == "subsidy"].amount1.sum()), 9))


def test_pwr_khong_lot_tre_trung_luot_khong_phong_thu():
    cfg = cau_hinh_bien_the({"id": "PWR_TEST", "k": 0.8}, "f001")
    goc = run_frame(dict(cfg, defense=None), seed=3)
    h0 = run_frame(dict(cfg, defense={"name": "pwr", "H": 0, "w_min": 10}), seed=3)
    assert _tom_tat(goc) == _tom_tat(h0)


def test_pwr_mac_dinh_cat_thuong_cua_tuong():
    cfg = cau_hinh_bien_the({"id": "PWR_TEST", "k": 0.8}, "f001")
    goc = run_frame(dict(cfg, defense=None), seed=3)
    pwr = run_frame(dict(cfg, defense={"name": "pwr", "H": 168, "w_min": 10}), seed=3)
    tro_cap = lambda df: float(df[df.kind == "subsidy"].amount1.sum())
    mua_farmer = lambda df: float(df[(df.kind == "swap") & (df.role == "farmer") & (df.t >= 48) & (df.t < 168)].amount1.sum())
    assert tro_cap(pwr) < tro_cap(goc)
    assert mua_farmer(pwr) < mua_farmer(goc)
    assert pwr.attrs["meta"]["pwr_ghi"] is not None

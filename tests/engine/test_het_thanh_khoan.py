"""Việc C: bể hết thanh khoản thì giá chạy tới giới hạn lệnh như Uniswap v3 (DAC_TA_SUA_SO_VOI_LU.md, C1–C3).

Chuẩn đối chiếu: tính tay trên một vị thế và `engine.pool_q96.PoolQ96` (chép theo hợp đồng).
"""
import random

import pytest

from engine import MAX_TICK, MIN_TICK, Pool, PoolInt, sqrt_price_at_tick, tao_pool
from engine.pool_q96 import MAX_SQRT_RATIO, MIN_SQRT_RATIO, PoolQ96, get_sqrt_ratio_at_tick

DONG_CO = ["float", "int", "int_nhanh"]
MOI, CU = "toi_gioi_han", "dung"
PHI, L0 = 0.0005, 1e6
E18 = 10 ** 18


def z(t: float) -> float:
    return 1.0001 ** (t / 2)


def be(dc: str, che: str | None = MOI, vi_the=((-10, 10, L0),), **kw):
    cfg = {"engine": dc}
    if che is not None:
        cfg["het_thanh_khoan"] = che
    p = tao_pool(cfg, PHI, 1.0, **kw)
    for k, (lo, hi, L) in enumerate(vi_the):
        p.mint(f"lp:{k}", lo, hi, L)
    return p


def trang_thai(p) -> tuple:
    ids = [x.id for x in p.positions()]
    return (p.sqrt_price, p.tick, p.liquidity, p.liquidity_weighted, p.fee_growth_global0, p.fee_growth_global1,
            len(p.log), dict(p.phi_tick), [p.fees_owed(i) for i in ids], [p.position_amounts(i) for i in ids])


def ket_qua(r) -> tuple:
    return (r.amount_in, r.amount_out, r.fee, r.sqrt_price_before, r.sqrt_price_after, r.tick_before, r.tick_after,
            r.ticks_crossed, r.doan)


@pytest.mark.parametrize("dc", DONG_CO)
def test_c1_tao_pool_gan_thuoc_tinh(dc):
    assert be(dc, MOI, ()).het_thanh_khoan == MOI
    assert be(dc, CU, ()).het_thanh_khoan == CU
    assert be(dc, None, ()).het_thanh_khoan == CU
    assert tao_pool(dc, PHI, 1.0).het_thanh_khoan == CU
    assert type(be(dc, MOI, ())) is (Pool if dc == "float" else PoolInt)


def test_c1_tao_pool_khong_cau_hinh_van_la_dung():
    assert tao_pool(None, PHI, 1.0).het_thanh_khoan == CU


@pytest.mark.parametrize("dc", DONG_CO)
@pytest.mark.parametrize("la", ["", "toi gioi han", "TOI_GIOI_HAN", 1])
def test_c1_gia_tri_la_bao_loi(dc, la):
    with pytest.raises(ValueError):
        tao_pool({"engine": dc, "het_thanh_khoan": la}, PHI, 1.0)


@pytest.mark.parametrize("dc", DONG_CO)
@pytest.mark.parametrize("xuong", [True, False])
def test_mac_dinh_dung_o_mep_thanh_khoan(dc, xuong):
    """Neo tính tay cách cũ: hết vị thế [−10, 10) thì giá đứng ở đúng mép."""
    cac = [be(dc, None), be(dc, CU)]
    gh = z(-1000.5) if xuong else z(1000.5)
    kq = [p.swap("x", xuong, 1e9, gh) for p in cac]
    assert ket_qua(kq[0]) == ket_qua(kq[1]) and trang_thai(cac[0]) == trang_thai(cac[1])
    assert cac[0].sqrt_price == pytest.approx(z(-10 if xuong else 10), rel=1e-12)
    assert cac[0].liquidity == 0


@pytest.mark.parametrize("dc", DONG_CO)
@pytest.mark.parametrize("xuong", [True, False])
@pytest.mark.parametrize("luong", [None, 1e9], ids=["khong_luong", "co_luong"])
def test_c2_gia_toi_gioi_han_chi_tra_cho_phan_co_thanh_khoan(dc, xuong, luong):
    p = be(dc)
    t = -1001 if xuong else 1000
    gh = z(t + 0.5)
    r = p.swap("x", xuong, luong, gh)
    rong = L0 * (z(10) - 1)
    assert r.amount_in == pytest.approx(rong / (1 - PHI), rel=1e-9)
    assert r.amount_out == pytest.approx(L0 * (1 - z(-10)), rel=1e-9)
    assert r.fee == pytest.approx(rong / (1 - PHI) * PHI, rel=1e-9)
    assert p.sqrt_price == pytest.approx(gh, rel=1e-12) and r.sqrt_price_after == p.sqrt_price
    assert p.tick == r.tick_after == t
    assert p.liquidity == 0 and p.liquidity_weighted == 0
    dong = p.log.rows[-1]
    assert dong["sqrt_price_after"] == p.sqrt_price and dong["tick_after"] == t and dong["liquidity_active_after"] == 0


@pytest.mark.parametrize("dc", DONG_CO)
@pytest.mark.parametrize("xuong", [True, False])
def test_c2_phi_va_luong_giong_het_che_do_dung(dc, xuong):
    """Đoạn L = 0 miễn phí nên hai chế độ chỉ được khác nhau ở giá và tick cuối."""
    a, b = be(dc, CU), be(dc, MOI)
    gh = z(-3000.5) if xuong else z(3000.5)
    ra, rb = a.swap("x", xuong, 1e9, gh), b.swap("x", xuong, 1e9, gh)
    assert (ra.amount_in, ra.amount_out, ra.fee, ra.doan) == (rb.amount_in, rb.amount_out, rb.fee, rb.doan)
    assert a.phi_tick == b.phi_tick and a.fees_owed(1) == b.fees_owed(1)
    assert (a.fee_growth_global0, a.fee_growth_global1) == (b.fee_growth_global0, b.fee_growth_global1)
    assert b.sqrt_price == pytest.approx(gh, rel=1e-12) and a.sqrt_price != b.sqrt_price


@pytest.mark.parametrize("dc", DONG_CO)
def test_c2_gioi_han_dung_tick_thi_tick_khop_gia(dc):
    for t, xuong in ((-777, True), (777, False)):
        p = be(dc)
        p.swap("x", xuong, None, sqrt_price_at_tick(t))
        assert p.sqrt_price == pytest.approx(z(t), rel=1e-12) and p.tick == t


@pytest.mark.parametrize("dc", DONG_CO)
def test_c2_khong_gioi_han_thi_toi_bien_mac_dinh(dc):
    p = be(dc)
    r = p.swap("x", True, 1e9)
    assert r.amount_in == pytest.approx(L0 * (z(10) - 1) / (1 - PHI), rel=1e-9)
    assert p.sqrt_price == pytest.approx(z(MIN_TICK), rel=1e-6) and p.tick == MIN_TICK
    q = be(dc)
    q.swap("x", False, 1e9)
    assert q.sqrt_price == pytest.approx(z(MAX_TICK), rel=1e-6) and q.tick in (MAX_TICK - 1, MAX_TICK)
    assert p.liquidity == q.liquidity == 0
    p.swap("x", False, None, 1.0)
    q.swap("x", True, None, 1.0)
    for b in (p, q):
        assert b.sqrt_price == pytest.approx(1.0, rel=1e-12) and b.liquidity == pytest.approx(L0)


@pytest.mark.parametrize("dc", ["int", "int_nhanh"])
def test_c2_bien_mac_dinh_ban_nguyen_la_cua_hop_dong(dc):
    p, q = be(dc), be(dc)
    p.swap("x", True, 1e9)
    q.swap("x", False, 1e9)
    assert p.sqrt_price_x96 == MIN_SQRT_RATIO + 1 and q.sqrt_price_x96 == MAX_SQRT_RATIO - 1


@pytest.mark.parametrize("dc", DONG_CO)
def test_c2_be_rong_ngay_tu_dau(dc):
    p = be(dc, MOI, ())
    r = p.swap("x", True, 5.0, z(-500.5))
    assert (r.amount_in, r.amount_out, r.fee) == (0, 0, 0)
    assert p.sqrt_price == pytest.approx(z(-500.5), rel=1e-12) and p.tick == -501
    r = p.swap("x", False, 5.0, z(700.5))
    assert (r.amount_in, r.amount_out, r.fee) == (0, 0, 0)
    assert p.sqrt_price == pytest.approx(z(700.5), rel=1e-12) and p.tick == 700
    assert (p.fee_growth_global0, p.fee_growth_global1) == (0, 0)


@pytest.mark.parametrize("dc", DONG_CO)
def test_c2_het_luong_trong_thanh_khoan_thi_khong_nhay(dc):
    p = be(dc)
    vao = 0.5 * L0 * (z(10) - 1)
    p.swap("x", False, vao, z(1000.5))
    assert p.sqrt_price == pytest.approx(1 + vao * (1 - PHI) / L0, rel=1e-12)
    assert p.liquidity == pytest.approx(L0)


@pytest.mark.parametrize("dc", DONG_CO)
def test_c2_gioi_han_sai_phia_khong_keo_gia_nguoc(dc):
    p = be(dc, MOI, ())
    p.swap("x", True, None, z(200.5))
    assert p.sqrt_price == 1.0 and p.tick == 0
    p.swap("x", False, None, z(-200.5))
    assert p.sqrt_price == 1.0 and p.tick == 0


@pytest.mark.parametrize("dc", DONG_CO)
@pytest.mark.parametrize("xuong", [True, False])
def test_c2_quote_bang_swap_va_khong_doi_trang_thai(dc, xuong):
    p = be(dc)
    p.swap("truoc", False, 100.0)
    tr = trang_thai(p)
    gh = z(-2000.5) if xuong else z(2000.5)
    q = p.quote_swap(xuong, 1e9, gh)
    assert trang_thai(p) == tr
    assert q.sqrt_price_after == pytest.approx(gh, rel=1e-12)
    assert ket_qua(q) == ket_qua(p.swap("x", xuong, 1e9, gh))


@pytest.mark.parametrize("dc", DONG_CO)
@pytest.mark.parametrize("xuong", [True, False])
def test_c2_swap_nguoc_ve_nhu_chua_tung_nhay(dc, xuong):
    """Khoảng trống không tốn token, nên quay về giá 1 phải giống hệt bản đứng ở mép."""
    a, b = be(dc, CU), be(dc, MOI)
    ve = []
    for p in (a, b):
        p.swap("x", xuong, 1e9, z(-3000.5) if xuong else z(3000.5))
        ve.append(p.swap("x", not xuong, None, 1.0))
    assert ve[1].amount_in == pytest.approx(ve[0].amount_in, rel=1e-12)
    assert ve[1].amount_out == pytest.approx(ve[0].amount_out, rel=1e-12)
    assert b.sqrt_price == 1.0 and b.tick == a.tick and b.liquidity == pytest.approx(L0)
    assert b.fees_owed(1) == pytest.approx(a.fees_owed(1), rel=1e-9)
    assert ve[1].amount_in * (1 - PHI) == pytest.approx(L0 * (1 - z(-10)), rel=1e-9)


@pytest.mark.parametrize("dc", DONG_CO)
@pytest.mark.parametrize("xuong", [True, False])
def test_c2_mint_quanh_gia_moi_roi_swap_nguoc(dc, xuong):
    p = be(dc)
    s = -1 if xuong else 1
    p.swap("x", xuong, 1e9, z(s * 1000))
    lo, hi = s * 1000 - 20, s * 1000 + 20
    pid, a0, a1 = p.mint("moi", lo, hi, 2 * L0)
    assert p.liquidity == pytest.approx(2 * L0)
    assert a0 == pytest.approx(2 * L0 * (1 / z(s * 1000) - 1 / z(hi)), rel=1e-9)
    assert a1 == pytest.approx(2 * L0 * (z(s * 1000) - z(lo)), rel=1e-9)
    assert p.fees_owed(pid) == (0, 0)
    cu = p.fees_owed(1)
    r = p.swap("x", not xuong, None, 1.0)
    if xuong:
        moi, cu_ = 2 * L0 * (z(hi) - z(-1000)), L0 * (1 - z(-10))
    else:
        moi, cu_ = 2 * L0 * (1 / z(lo) - 1 / z(1000)), L0 * (1 - 1 / z(10))
    k = 1 if xuong else 0
    assert r.amount_in == pytest.approx((moi + cu_) / (1 - PHI), rel=1e-9)
    assert p.fees_owed(pid)[k] == pytest.approx(moi * PHI / (1 - PHI), rel=1e-8)
    assert p.fees_owed(1)[k] - cu[k] == pytest.approx(cu_ * PHI / (1 - PHI), rel=1e-8)
    assert p.fees_owed(pid)[1 - k] == pytest.approx(0, abs=1e-9)
    assert p.liquidity == pytest.approx(L0) and p.tick in (-1, 0)


@pytest.mark.parametrize("dc", DONG_CO)
def test_c2_co_trong_so_phi(dc):
    p = be(dc, MOI, ((-10, 10, L0), (-5, 5, L0)), fee_weight=lambda w: 0.5 if w <= 10 else 1.0)
    r = p.swap("x", True, None, z(-900.5))
    assert p.liquidity == 0 and p.liquidity_weighted == 0 and p.tick == -901
    assert p.fees_owed(1)[0] + p.fees_owed(2)[0] == pytest.approx(r.fee, rel=1e-9)


@pytest.mark.parametrize("dc", DONG_CO)
def test_c2_rut_het_roi_swap(dc):
    """Thanh khoản về 0 vì burn (không phải vì giá đi qua) cũng phải cho giá chạy tự do."""
    p = be(dc)
    p.burn(1)
    r = p.swap("x", True, 3.0, z(-400.5))
    assert r.amount_in == 0 and p.tick == -401 and p.sqrt_price == pytest.approx(z(-400.5), rel=1e-12)


def _cap(dc, vi_the, che=MOI):
    p, q = be(dc, che, ()), PoolQ96(500, 1 << 96, 1)
    for k, (lo, hi, L) in enumerate(vi_the):
        p.mint_int(f"lp:{k}", lo, hi, L)
        q.modify(lo, hi, L)
    return p, q


def _swap_q(q, xuong, luong, gh=None):
    a0, a1 = q.swap(xuong, luong, gh)
    return (a0, -a1) if xuong else (a1, -a0)


@pytest.mark.parametrize("t", [-1000, -777, -769, -768, -257, 255, 256, 511, 777, None])
def test_c2_int_khop_tung_wei_hop_dong(t):
    for xuong in ((True, False) if t is None else (t < 0,)):
        p, q = _cap("int", [(-10, 10, 10 ** 24), (-40, 30, 3 * 10 ** 23)])
        gh = None if t is None else get_sqrt_ratio_at_tick(t)
        vao, ra, _ = p.swap_int("x", xuong, 10 ** 40, gh)
        assert (vao, ra) == _swap_q(q, xuong, 10 ** 40, gh)
        assert (p.sqrt_price_x96, p.tick, p.liquidity_int) == (q.sqrt_price_x96, q.tick, q.liquidity)
        if t is not None:
            assert p.sqrt_price_x96 == gh


@pytest.mark.parametrize("dc", ["int", "int_nhanh"])
def test_c2_chuoi_lenh_ngau_nhien_khop_hop_dong(dc):
    """mint, swap hai chiều, nhiều lần rơi vào khoảng trống. int khớp từng wei; int_nhanh không dừng ở biên word nên
    được lệch vài wei, còn giá khi hết thanh khoản phải đúng bằng giới hạn."""
    rng, trong = random.Random(7), 0
    for _ in range(25):
        p, q = _cap(dc, [(-10, 10, 10 ** 24)])
        for _ in range(12):
            if rng.random() < 0.3:
                lo = p.tick + rng.randint(-60, 20)
                hi, L = lo + rng.randint(1, 80), rng.randint(10 ** 22, 10 ** 24)
                p.mint_int("lp:m", lo, hi, L)
                q.modify(lo, hi, L)
                assert p.liquidity_int == q.liquidity
                continue
            xuong = rng.random() < 0.5
            gh = get_sqrt_ratio_at_tick(p.tick + (-1 if xuong else 1) * rng.randint(5, 1500)) + 12345
            luong = rng.choice([10 ** 40, rng.randint(10 ** 18, 10 ** 22)])
            vao, ra, _ = p.swap_int("x", xuong, luong, gh)
            vq, rq = _swap_q(q, xuong, luong, gh)
            if dc == "int":
                assert (vao, ra, p.sqrt_price_x96) == (vq, rq, q.sqrt_price_x96)
            else:
                assert abs(vao - vq) <= 200 and abs(ra - rq) <= 200
                assert p.sqrt_price_x96 == pytest.approx(q.sqrt_price_x96, rel=1e-15)
            assert (p.tick, p.liquidity_int) == (q.tick, q.liquidity)
            if q.liquidity == 0 and q.sqrt_price_x96 == gh:
                trong += 1
                assert p.sqrt_price_x96 == gh
            if dc == "int_nhanh":
                q.dat_gia(p.sqrt_price_x96)
    assert trong >= 20


def test_c2_float_khop_hop_dong():
    for xuong, t in ((True, -1500), (False, 1500)):
        p = be("float")
        q = PoolQ96(500, 1 << 96, 1)
        q.modify(-10, 10, int(L0) * E18)
        gh = int(z(t + 0.5) * 2 ** 96)
        r = p.swap("x", xuong, 1e9, z(t + 0.5))
        vao, ra = _swap_q(q, xuong, 10 ** 27, gh)
        assert r.amount_in == pytest.approx(vao / E18, rel=1e-9) and r.amount_out == pytest.approx(ra / E18, rel=1e-9)
        assert p.sqrt_price == pytest.approx(q.sqrt_price_x96 / 2 ** 96, rel=1e-12)
        assert (p.tick, p.liquidity) == (q.tick, 0)


@pytest.mark.parametrize("dc", DONG_CO)
@pytest.mark.parametrize("xuong", [True, False])
def test_c3_con_tick_phia_truoc_thi_hai_che_do_trung_khit(dc, xuong):
    """Có khoảng trống L = 0 giữa hai vị thế nhưng phía trước còn tick: cách cũ vốn đã đi qua đúng."""
    vt = ((-10, 10, L0), (-600, -500, L0), (500, 600, L0))
    s = -1 if xuong else 1
    for gh in (z(s * 300.5), z(s * 500), z(s * 550.5)):
        a, b = be(dc, CU, vt), be(dc, MOI, vt)
        ra, rb = (p.swap("x", xuong, None, gh) for p in (a, b))
        assert ket_qua(ra) == ket_qua(rb) and trang_thai(a) == trang_thai(b)
        assert b.sqrt_price == pytest.approx(gh, rel=1e-12)


@pytest.mark.parametrize("dc", DONG_CO)
def test_c3_chuoi_lenh_con_nen_toan_dai_trung_khit(dc):
    vt = ((-50000, 50000, L0 / 10), (-10, 10, L0), (30, 90, L0))
    a, b = be(dc, CU, vt), be(dc, MOI, vt)
    rng = random.Random(3)
    for _ in range(60):
        xuong, v = rng.random() < 0.5, rng.uniform(1, 5000)
        assert ket_qua(a.swap("x", xuong, v)) == ket_qua(b.swap("x", xuong, v))
    assert trang_thai(a) == trang_thai(b)


@pytest.mark.parametrize("dc", ["float", "int_nhanh"])
def test_run_xa_qua_nen_hep_toi_dung_muc_dung_xa(dc):
    from scenarios.run import nap_config, run_frame
    cfg = dict(nap_config("co_so"), engine=dc, bg_vi_the=[[-30, 31, 2e6]], c_A_ty_le=0.7, dump_steps=1,
               t_0=100, steps=110, attacker_inventory=1e6)

    def sau_xa(che):
        df = run_frame(dict(cfg, **({} if che is None else {"het_thanh_khoan": che})), 0)
        m = df.attrs["meta"]
        P = df[df.kind == "step"].set_index("t").sqrt_price_after ** 2
        return P.loc[m["t_rut"]], P.loc[m["t_rut"] - 1], m

    P, P_truoc, m = sau_xa(MOI)
    assert P == pytest.approx(m["c_A"] / (1 - cfg["fee"]), rel=1e-9)
    assert P / P_truoc - 1 == pytest.approx(-0.3, abs=0.01)
    for che in (None, CU):
        P_cu, P0, _ = sau_xa(che)
        assert P_cu == pytest.approx(1.0001 ** -30, rel=1e-9) and P0 == P_truoc

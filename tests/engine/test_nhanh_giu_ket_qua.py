"""Các đường tính nhanh của engine và farmer phải cho kết quả trùng từng bit với cách tính gốc (viết lại ở đây làm đối chứng)."""
from __future__ import annotations

import bisect
import math
import random

import pytest

from agents.farmer import Farmer, thuong_log, thuong_tuyen_tinh
from defenses.pld import PLD
from defenses.pwr import PWR
from engine import Pool
from engine.pool_int import PoolInt, _tick_tai, _z_tick
from engine.pool_q96 import MAX_SQRT_RATIO, MAX_TICK, MIN_SQRT_RATIO, MIN_TICK, compute_swap_step, get_tick_at_sqrt_ratio
from engine.tick_math import sqrt_price_at_tick


def _loi_goc(p, down, amount_in, lim):
    """Vòng lặp swap viết bằng compute_swap_step của pool_q96, không rút gọn gì."""
    if lim is None:
        lim = MIN_SQRT_RATIO + 1 if down else MAX_SQRT_RATIO - 1
    else:
        lim = min(max(int(lim), MIN_SQRT_RATIO + 1), MAX_SQRT_RATIO - 1)
    z, tick, L = p.sqrt_price_x96, p.tick, p.liquidity_int
    con = 1 << 255 if amount_in is None else int(amount_in)
    tin = tout = tfee = 0
    doan, nhan, noi = [], tick, False
    while con > 0 and (z > lim if down else z < lim):
        if L == 0 and p.het_thanh_khoan == "dung" and p._next_initialized(down, tick) is None:
            break
        t_ke, khoi_tao = p._tick_ke(tick, down)
        t_ke = max(MIN_TICK, min(MAX_TICK, t_ke))
        z_ke = _z_tick(t_ke)
        dich = max(lim, z_ke) if down else min(lim, z_ke)
        z_dau = z
        z, a_in, a_out, phi = compute_swap_step(z, dich, L, con, p.fee_pips)
        con -= a_in + phi
        tin, tout, tfee = tin + a_in + phi, tout + a_out, tfee + phi
        if a_in + phi > 0:
            if noi:
                doan[-1][1] += a_in + phi
            else:
                doan.append([nhan, a_in + phi, L])
                noi = True
        if z == z_ke:
            if khoi_tao:
                L += -p._ticks[t_ke].net if down else p._ticks[t_ke].net
            tick = t_ke - 1 if down else t_ke
            if khoi_tao:
                nhan, noi = tick, False
        elif z != z_dau:
            tick = get_tick_at_sqrt_ratio(z)
    return tin, tout, tfee, z, tick, doan


def _be(seed, theo_word=True):
    r = random.Random(seed)
    p = PoolInt(r.choice([0.0001, 0.0005, 0.003, 0.01]), sqrt_price_at_tick(r.randint(-300, 300)) * (1 + r.random() * 4e-5), 1)
    p.theo_word = theo_word
    ma = []
    for k in range(r.randint(3, 14)):
        lo = p.tick + r.randint(-600, 400)
        ma.append(p.mint(f"lp:{k % 4}", lo, lo + r.choice([1, 1, 2, 10, 60, 700]), 10 ** r.uniform(0, 7))[0])
    if r.random() < 0.7:
        p.mint("bg:1", -20000, 20000, 10 ** r.uniform(2, 5))
    return r, p, ma


@pytest.mark.parametrize("theo_word", [True, False])
@pytest.mark.parametrize("seed", range(60))
def test_loi_swap_trung_cong_thuc_goc(seed, theo_word):
    r, p, ma = _be(seed, theo_word)
    for _ in range(40):
        down = r.random() < 0.5
        a = None if r.random() < 0.1 else int(10 ** r.uniform(0, 25))
        lim = None
        if a is None or r.random() < 0.3:
            t = p.tick + (-1 if down else 1) * r.randint(0, 500)
            lim = _z_tick(t) if r.random() < 0.5 else _z_tick(t) + r.randint(-10 ** 20, 10 ** 20)
        mong = _loi_goc(p, down, a, lim)
        assert p._swap_core_int(down, a, lim, commit=False) == mong
        if r.random() < 0.5:
            assert p._swap_core_int(down, a, lim, commit=True) == mong
            assert (p.sqrt_price_x96, p.tick) == mong[3:5]
            if p._in_range(p._positions[ma[0]].pos) or p.liquidity_int:
                assert p.liquidity_int == p._active_sums_int(p.tick)[0]
        if ma and r.random() < 0.15:
            p.burn(ma.pop(r.randrange(len(ma))))
        if r.random() < 0.15:
            lo = p.tick + r.randint(-30, 30)
            ma.append(p.mint("lp:9", lo, lo + r.randint(1, 40), 10 ** r.uniform(0, 7))[0])
        if not ma:
            break


def test_tick_tai_dung_dinh_nghia():
    r = random.Random(3)
    for _ in range(4000):
        t = r.randint(-3000, 3000) if r.random() < 0.8 else r.randint(MIN_TICK, MAX_TICK - 1)
        z = _z_tick(t) + r.choice([0, 0, 1, -1, r.randint(0, 10 ** 24)])
        if MIN_SQRT_RATIO <= z < MAX_SQRT_RATIO:
            assert _tick_tai(z) == get_tick_at_sqrt_ratio(z)
    for z in (MIN_SQRT_RATIO, MAX_SQRT_RATIO - 1):
        assert _tick_tai(z) == get_tick_at_sqrt_ratio(z)
    for z in (MIN_SQRT_RATIO - 1, MAX_SQRT_RATIO):
        with pytest.raises(ValueError):
            _tick_tai(z)


@pytest.mark.parametrize("Be", [Pool, PoolInt])
def test_vi_the_con_song_trung_cach_loc_ca_bang(Be):
    r = random.Random(7)
    p, ma = Be(0.003, 1.0, 1), []
    for t in range(300):
        p.t = t
        if ma and r.random() < 0.45:
            pid = r.choice(ma)
            if r.random() < 0.6:
                p.burn(pid)
                ma.remove(pid)
            else:
                p.burn(pid, p._positions[pid].pos.liquidity * 0.3)
        else:
            lo = r.randint(-20, 20)
            ma.append(p.mint(f"lp:{r.randint(0, 3)}", lo, lo + r.randint(1, 9), 10 ** r.uniform(0, 5))[0])
        song = [st for st in p._positions.values() if st.pos.liquidity > 0]
        assert PLD._lot(p) == song and PLD.tuoi_be(p) == t - min(st.t_mint for st in p._positions.values())
        for o in (None, "lp:0", "lp:2", "la:1"):
            assert p.positions(o) == [st.pos for st in song if o in (None, st.pos.owner)]
    assert all(a is not st.pos for a, st in zip(p.positions(), PLD._lot(p)))


@pytest.mark.parametrize("Be", [Pool, PoolInt])
def test_tuoi_be_theo_kip_khi_nen_duoc_lui_tuoi(Be):
    from scenarios.run import dung_nen
    p = Be(0.0001, 1.0, 1)
    p.t = 5
    p.mint("bg:0", -10, 10, 1.0)
    assert PLD.tuoi_be(p) == 0
    dung_nen(p, dict(bg_range=100, L_bg=1000.0, bg_tuoi_dau=720), 1.0)
    assert PLD.tuoi_be(p) == 720


def _ke_hoach_goc(f, pool, p_e):
    """Chia đôi đủ so_vong vòng như bản gốc."""
    hi = f.v_tran if f.Q is None else max(0.0, min(f.v_tran, f.Q - f.v_cua_so))
    if hi <= 0:
        return 0.0, 0.0
    a, b = 1e-9 * hi, hi
    if f.dao_ham(pool, p_e, a) <= 0:
        return 0.0, 0.0
    if f.dao_ham(pool, p_e, b) >= 0:
        v = b
    else:
        for _ in range(f.so_vong):
            m = (a + b) / 2
            if f.dao_ham(pool, p_e, m) > 0:
                a = m
            else:
                b = m
        v = (a + b) / 2
    u = f.loi_ich(pool, p_e, v)
    return (v, u) if u > 0 else (0.0, 0.0)


def _dao_ham_goc(f, pool, p_e, v):
    r = pool.quote_swap(zero_for_one=False, amount_in=v)
    if r.amount_in < v * (1 - 1e-9):
        return -1.0
    h = 1e-7 * max(v, 1.0)
    if f.pwr is None:
        thuong_bien = (f.thuong(f.v_cua_so + v) - f.thuong(f.v_cua_so + v - h)) / h
    else:
        e = f.e_cua_so + f.pwr.du_dieu_kien(pool, r)
        thuong_bien = (f.thuong(e) - f.thuong(e - h)) / h * f.pwr.ty_le_bien(pool, r)
    ban_lai = p_e * (1 - pool.fee) / r.sqrt_price_after ** 2
    if f.hai_chieu:
        ban_lai *= 1 - pool.fee
    return thuong_bien - 1 + ban_lai


@pytest.mark.parametrize("Be", [Pool, PoolInt])
@pytest.mark.parametrize("pwr", [False, True])
def test_farmer_dung_som_van_ra_dung_so_cu(Be, pwr):
    r = random.Random(11)
    giua = 0
    for k in range(60):
        p = Be(0.0001, sqrt_price_at_tick(r.randint(-50, 50)) * (1 + r.random() * 4e-5), 1)
        p.mint("bg:1", -5000, 5000, 10 ** r.uniform(3, 6))
        lo = p.tick - r.randint(0, 3)
        p.t = 200
        p.mint("attacker:0", lo, lo + r.randint(1, 5), 10 ** r.uniform(4, 7))
        thuong = r.choice([thuong_tuyen_tinh, thuong_log])(10 ** r.uniform(-4, -2), 1e5)
        f = Farmer("farmer:0", thuong, 1e5, v_tran=10 ** r.uniform(2, 5), pwr=PWR() if pwr else None, hai_chieu=k % 2 == 0)
        f.v_cua_so = f.e_cua_so = r.choice([0.0, 1234.5])
        p_e = p.sqrt_price ** 2 * (1 + r.uniform(-2e-4, 6e-4))
        for v in (1.0, 77.7, f.v_tran):
            assert f.dao_ham(p, p_e, v) == _dao_ham_goc(f, p, p_e, v)
        moi = f.ke_hoach(p, p_e)
        assert moi == _ke_hoach_goc(f, p, p_e)
        giua += 0 < moi[0] < f.v_tran
    assert giua >= 5


def test_farmer_khong_hoi_gia_qua_75_lan():
    p = PoolInt(0.0001, 1.0, 1)
    p.mint("bg:1", -5000, 5000, 1e5)
    f = Farmer("farmer:0", thuong_tuyen_tinh(0.002, 1e6), 1e6, v_tran=1e5)
    dem, goc = [0], p._swap_core_int

    def bao(*a, **k):
        dem[0] += 1
        return goc(*a, **k)
    p._swap_core_int = bao
    v, u = f.ke_hoach(p, 1.0)
    assert 0 < v < 1e5 and u > 0 and dem[0] <= 75


def test_dong_log_giu_thu_tu_cot_va_chan_cot_la():
    from engine.log import COLUMNS, EventLog
    lg = EventLog()
    a = lg.append(3, "swap", "farmer:1", amount0=1.0, sqrt_price_after=1.5)
    b = lg.append(3, "mint", "bg:1")
    c = lg.append(4, "step", "x")
    assert list(a) == COLUMNS and [d["seq"] for d in (a, b, c)] == [0, 1, 0] and a["role"] == "farmer"
    assert a["amount0"] == 1.0 and a["amount1"] == a["fee0"] == a["fee1"] == 0.0 and math.isnan(a["liquidity"]) and b["amount0"] == 0.0
    with pytest.raises(ValueError, match="cột lạ"):
        lg.append(4, "swap", "x", gia=1.0)
    with pytest.raises(ValueError, match="kind"):
        lg.append(4, "la", "x")
    assert len(lg) == 3 and bisect.bisect_left([d["t"] for d in lg.rows], 4) == 2

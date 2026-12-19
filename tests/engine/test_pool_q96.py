"""Engine số nguyên Q96: phải khớp từng wei với các swap thật trên chuỗi (bể 0x08a10ae0, PancakeSwap v3, phí 100 pip).

Đáp án lấy từ log Swap thật (04_Simulator/ket_qua/that/vu/0x08a10ae0_50727251/swap_day_du.csv).
Engine số thực lệch 1,3e-5 ở swap 111886 vì sai số giá bị tường 1,9e28 khuếch đại; số nguyên thì không được lệch.
"""
import random

import pytest

from engine.pool_q96 import (
    MAX_SQRT_RATIO, MAX_TICK, MIN_SQRT_RATIO, MIN_TICK, PoolQ96, get_sqrt_ratio_at_tick, get_tick_at_sqrt_ratio,
)

PHI = 100


def test_hang_so_tick_math():
    assert get_sqrt_ratio_at_tick(0) == 2 ** 96
    assert get_sqrt_ratio_at_tick(MIN_TICK) == MIN_SQRT_RATIO == 4295128739
    assert get_sqrt_ratio_at_tick(MAX_TICK) == MAX_SQRT_RATIO == 1461446703485210103287273052203988822378723970342
    assert get_tick_at_sqrt_ratio(MIN_SQRT_RATIO) == MIN_TICK
    assert get_tick_at_sqrt_ratio(MAX_SQRT_RATIO - 1) == MAX_TICK - 1


def test_tick_nghich_dao():
    rd = random.Random(7)
    for t in [-6990, -6989, 0, 1, -1, 50366, -41499] + [rd.randint(MIN_TICK + 1, MAX_TICK - 1) for _ in range(300)]:
        z = get_sqrt_ratio_at_tick(t)
        assert get_tick_at_sqrt_ratio(z) == t
        assert get_tick_at_sqrt_ratio(z - 1) == t - 1


def _be_hai_tang(z: int) -> PoolQ96:
    """Tick -6989 có L1 (tường), tick -6990 có L2 — đúng thanh khoản hoạt động ghi trong log."""
    L1, L2 = 19045173488255170940548889901, 108642248323335155997372501
    p = PoolQ96(PHI, z)
    p.modify(-7100, -6900, L2)
    p.modify(-6989, -6900, L1 - L2)
    assert p.liquidity == L1 if p.tick == -6989 else True
    return p


def test_ban_vuot_tuong_khop_tung_wei():
    p = _be_hai_tang(55862872688502088623383703421)
    assert p.tick == -6989
    a0, a1 = p.swap(True, 21554190613780198843848)
    assert (a0, a1) == (21554190613780198843848, -10714557260724133302467)
    assert p.sqrt_price_x96 == 55861792336725778465946439650
    assert p.tick == -6990
    assert p.liquidity == 108642248323335155997372501


def test_ban_trong_tick_khop_tung_wei():
    p = _be_hai_tang(55861792336725778465946439650)
    a0, a1 = p.swap(True, 2081847550819831738414)
    assert (a0, a1) == (2081847550819831738414, -1034832809732792343998)
    assert p.sqrt_price_x96 == 55861037677251311456399120162


@pytest.mark.parametrize("z0, a0, a1, z1", [
    (55867025990692109800035245220, -275723478512808689303, 137109997214885686787, 55867026409426760934008073317),
    (55867027885396632267678853575, -1014594574483642162840, 504531105808934095964, 55867029426237277505508960031),
])
def test_mua_trong_tick_khop_tung_wei(z0, a0, a1, z1):
    p = PoolQ96(PHI, z0)
    p.modify(-7100, -6900, 25939785052280997892165266139)
    assert p.tick == -6988
    assert p.swap(False, a1) == (a0, a1)
    assert p.sqrt_price_x96 == z1


def test_tuong_lon_rut_ra_khong_mat_so():
    p = PoolQ96(PHI, get_sqrt_ratio_at_tick(5) + 12345)
    p.modify(0, 10, 10 ** 20 + 7)
    p.modify(5, 6, 10 ** 30)
    p.modify(5, 6, -(10 ** 30))
    assert p.liquidity == 10 ** 20 + 7
    p.modify(0, 10, -(10 ** 20 + 7))
    assert p.liquidity == 0
    assert p.so_tick_khoi_tao() == 0


def test_rut_qua_tay_bao_loi():
    p = PoolQ96(PHI, 2 ** 96)
    p.modify(-10, 10, 1000)
    with pytest.raises(ValueError):
        p.modify(-10, 10, -1001)


def test_gioi_han_gia_dung_dung_cho():
    p = PoolQ96(PHI, 2 ** 96)
    p.modify(-100, 100, 10 ** 24)
    lim = get_sqrt_ratio_at_tick(-3)
    a0, a1 = p.swap(True, 10 ** 30, sqrt_price_limit_x96=lim)
    assert p.sqrt_price_x96 == lim and 0 < a0 < 10 ** 30 and a1 < 0


def test_hoi_gia_khong_doi_trang_thai():
    p = _be_hai_tang(55862872688502088623383703421)
    truoc = (p.sqrt_price_x96, p.tick, p.liquidity)
    kq = p.swap(True, 21554190613780198843848, ghi=False)
    assert kq == (21554190613780198843848, -10714557260724133302467)
    assert (p.sqrt_price_x96, p.tick, p.liquidity) == truoc


def test_ra_chinh_xac():
    p = _be_hai_tang(55861792336725778465946439650)
    a0, a1 = p.swap(True, -1034832809732792343998)
    assert a1 == -1034832809732792343998 and a0 > 0

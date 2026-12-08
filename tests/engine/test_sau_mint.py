"""Hook sau mint (cho PLD đánh giá mỗi Mint tại block của nó, TDSC Sec. 4.3): gọi sau khi trạng thái đã cập nhật."""
from engine import Pool, sqrt_price_at_tick


def test_sau_mint_goi_sau_khi_cap_nhat():
    pool = Pool(0.0001, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    goi = []
    pool.sau_mint = lambda pid, owner, lo, hi: goi.append((pid, owner, lo, hi, pool.liquidity_at(lo),
                                                           pool._positions[pid].pos.liquidity))
    pid, _, _ = pool.mint("lp:0", -10, 10, 5.0)
    assert goi == [(pid, "lp:0", -10, 10, 5.0, 5.0)]


def test_mac_dinh_khong_co_hook():
    pool = Pool(0.0001, sqrt_price_at_tick(0))
    assert pool.sau_mint is None
    pool.mint("lp:0", -10, 10, 5.0)

"""Bù lịch sử mint/burn thiếu cho phát lại số nguyên: dữ liệu đóng băng thiếu mint cũ -> lệch; có bù -> khớp."""
import pandas as pd

from engine.pool_q96 import PoolQ96, get_sqrt_ratio_at_tick
from metrics.tai_hien_q96 import phat_lai, them_mb_bo_sung

Z0 = get_sqrt_ratio_at_tick(0)


def _dung_log():
    """Bể thật: mint rộng ở block 1, mint hẹp ở block 2; 6 swap ở block 10.. ; burn một phần ở block 5."""
    p = PoolQ96(100, Z0)
    p.modify(-600, 600, 10**15)
    p.modify(-10, 10, 4 * 10**15)
    sw = []
    for i in range(6):
        zfo = i % 2 == 0
        a0, a1 = p.swap(zfo, 10**13 * (i + 1))
        sw.append(dict(kind="swap", block=10 + i, tx_index=0, log_index=i, amount0=a0, amount1=a1,
                       sqrt_price_x96=p.sqrt_price_x96, tick=p.tick, liquidity_active=p.liquidity,
                       liquidity=None, tick_lower=None, tick_upper=None))
    return sw


def _mb_day_du():
    return pd.DataFrame([
        dict(kind="mint", ts=1, block=1, log_index=1, tx="0xa", origin="o", owner="w", tickLower=-600, tickUpper=600, amount=str(10**15)),
        dict(kind="mint", ts=2, block=2, log_index=1, tx="0xb", origin="o", owner="w", tickLower=-10, tickUpper=10, amount=str(4 * 10**15)),
    ])


def _d_dong_bang():
    d = pd.DataFrame(_dung_log())
    for c in ("amount0", "amount1", "sqrt_price_x96", "tick", "liquidity_active"):
        d[c] = d[c].astype(str)
    return d


def test_khong_bo_sung_thi_lech():
    d = _d_dong_bang()
    kq = phat_lai(d, [(10, 15)], 100)
    assert kq["ti_le_khop"] < 1.0 or kq["n_swap"] == 0 or kq["lech"] >= 0
    assert kq["lech"] > 0


def test_bo_sung_thi_khop_tung_wei():
    d = them_mb_bo_sung(_d_dong_bang(), _mb_day_du())
    kq = phat_lai(d, [(10, 15)], 100)
    assert kq["n_swap"] == 5 and kq["lech"] == 0 and kq["L_reset_lech"] == 0


def test_khong_trung_dong_da_co():
    d = _d_dong_bang()
    mint = pd.DataFrame([dict(kind="mint", block=1, tx_index=3, log_index=1, tick_lower=-600, tick_upper=600,
                              liquidity=str(10**15))])
    d2 = pd.concat([mint, d], ignore_index=True)
    out = them_mb_bo_sung(d2, _mb_day_du())
    assert (out.kind == "mint").sum() == 2


def test_bo_qua_sau_block_cuoi_va_liquidity_0():
    mb = _mb_day_du()
    mb.loc[len(mb)] = dict(kind="mint", ts=3, block=99, log_index=0, tx="0xc", origin="o", owner="w", tickLower=0, tickUpper=1, amount="5")
    mb.loc[len(mb)] = dict(kind="burn", ts=3, block=3, log_index=0, tx="0xd", origin="o", owner="w", tickLower=0, tickUpper=1, amount="0")
    out = them_mb_bo_sung(_d_dong_bang(), mb)
    assert (out.kind == "mint").sum() == 2 and (out.kind == "burn").sum() == 0


def test_mac_dinh_khong_doi():
    d = _d_dong_bang()
    a = phat_lai(d, [(10, 15)], 100)
    assert a["lech"] > 0


def test_gioi_han_du_swap_cat_giua_chung():
    """Người dùng đặt giới hạn giá và lượng vào lớn hơn mức bể hấp thụ: log chỉ ghi lượng đã dùng.
    Thử spec = đúng lượng đã dùng không dừng ở giới hạn; chỉ khi spec dư (--gioi_han_du) mới khớp."""
    p = PoolQ96(100, Z0)
    p.modify(-100, 100, 10**15)
    lim = get_sqrt_ratio_at_tick(50)
    a0, a1 = p.swap(False, 10**20, lim)
    assert p.sqrt_price_x96 == lim
    sw = pd.DataFrame([
        dict(kind="swap", block=10, tx_index=0, log_index=0, amount0="0", amount1="0", sqrt_price_x96=str(Z0), tick="0",
             liquidity_active=str(10**15), liquidity=None, tick_lower=None, tick_upper=None),
        dict(kind="swap", block=11, tx_index=0, log_index=0, amount0=str(a0), amount1=str(a1), sqrt_price_x96=str(lim),
             tick="50", liquidity_active=str(10**15), liquidity=None, tick_lower=None, tick_upper=None)])
    mint = pd.DataFrame([dict(kind="mint", block=1, tx_index=0, log_index=0, tick_lower=-100, tick_upper=100,
                              liquidity=str(10**15))])
    d = pd.concat([mint, sw], ignore_index=True)
    base = phat_lai(d, [(10, 11)], 100)
    plus = phat_lai(d, [(10, 11)], 100, gioi_han_du=True)
    assert plus["lech"] == 0 and plus["n_swap"] == 1
    assert base["lech"] >= plus["lech"]

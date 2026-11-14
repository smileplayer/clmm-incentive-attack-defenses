import pandas as pd

from engine.pool import Pool
from metrics.tai_hien_vu import phat_lai, tom_tat


def _log_gia(dung_tuong_giua_chung: bool = False) -> pd.DataFrame:
    pool = Pool(fee=1e-4, sqrt_price=1.00002, tick_spacing=1)
    dong, blk = [], 0

    def nap(lo, hi, L):
        nonlocal blk
        blk += 1
        pool.mint("x", lo, hi, L)
        dong.append(dict(kind="mint", block=blk, log_index=0, tick_lower=lo, tick_upper=hi, L=L, a0=0.0, a1=0.0, sqrtP=0.0, tick=float("nan"), L_log=0.0))

    def doi(ban0, vao):
        nonlocal blk
        blk += 1
        kq = pool.swap("x", zero_for_one=ban0, amount_in=vao)
        a0, a1 = (vao, -kq.amount_out) if ban0 else (-kq.amount_out, vao)
        dong.append(dict(kind="swap", block=blk, log_index=0, tick_lower=float("nan"), tick_upper=float("nan"), L=0.0, a0=a0, a1=a1,
                         sqrtP=pool.sqrt_price, tick=float(pool.tick), L_log=pool.liquidity))

    nap(-200, 200, 1e6)
    nap(0, 1, 1e9)
    for i in range(40):
        if dung_tuong_giua_chung and i == 20:
            nap(pool.tick, pool.tick + 1, 5e9)
        doi(i % 2 == 0, 30.0 if i % 7 else 6e4)
    return pd.DataFrame(dong)


def test_phat_lai_khop_log_cua_chinh_engine():
    kq = phat_lai(_log_gia(), 1e-4)
    t = tom_tat(kq)
    assert t["n_swap"] == 39 and t["n_vuot_tick"] > 0
    assert t["gia"]["max"] < 1e-9 and t["L"]["max"] < 1e-9 and t["ra"]["max"] < 1e-6


def test_dong_bo_khong_doi_ket_qua_khi_khong_lech():
    d = _log_gia(dung_tuong_giua_chung=True)
    a, b = phat_lai(d, 1e-4), phat_lai(d, 1e-4, dong_bo=True)
    assert b.attrs["n_dong_bo"] == 1 and b.attrs["lech_dong_bo_max"] < 1e-12
    assert (a["sqrtP_engine"] / b["sqrtP_engine"] - 1).abs().max() < 1e-12


def test_rut_khong_thay_nap_duoc_dem():
    d = _log_gia()
    them = dict(kind="burn", block=1000, log_index=0, tick_lower=5, tick_upper=6, L=7.0, a0=0.0, a1=0.0, sqrtP=0.0, tick=float("nan"), L_log=0.0)
    kq = phat_lai(pd.concat([d, pd.DataFrame([them])], ignore_index=True), 1e-4)
    assert kq.attrs["L_rut_khong_thay_nap"] == 7.0

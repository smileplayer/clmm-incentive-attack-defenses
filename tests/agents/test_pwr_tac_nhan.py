"""PWR ở phía tác nhân: farmer tính thưởng trên khối lượng được ghi e, nạn nhân informed biết luật (Theorem 2),
thưởng trả theo e, phép phản thực bán thẳng giữ e và tuổi lot thật."""
import math

import pandas as pd
import pytest

from agents.farmer import Farmer, thuong_tuyen_tinh
from agents.victim import VictimToanTri
from defenses.pwr import PWR
from engine import Pool, sqrt_price_at_tick
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

L_BG = 1_000_000.0
FEE = 0.0001


def be(k: float | None, t_tuong: int = 200, chu: str = "attacker:0") -> tuple[Pool, int | None]:
    pool = Pool(FEE, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    pool.t = 0
    pool.mint("bg:1", -5000, 5000, L_BG)
    pool.t = t_tuong
    if k is None:
        return pool, None
    pid, _, _ = pool.mint(chu, pool.tick, pool.tick + 1, k / (1 - k) * L_BG)
    return pool, pid



@pytest.mark.parametrize("k, sigma, vao", [(0.8, 0.0004, False), (0.5, 0.0004, True), (0.9, 0.002, True)])
def test_informed_theo_theorem2(k, sigma, vao):
    pool, _ = be(k)
    v = VictimToanTri("victim:0", V=72000.0, c_V=1e-9, pwr=PWR(), sigma_bien=sigma)
    assert v.uoc_V(pool.t, pool) == (72000.0 if vao else 0.0)


def test_informed_bo_qua_lot_cua_chinh_minh():
    pool, pid = be(0.9, chu="victim:0")
    v = VictimToanTri("victim:0", V=72000.0, c_V=1e-9, pwr=PWR(), sigma_bien=0.0004)
    v.vi_the.append(pid)
    assert v.uoc_V(pool.t, pool) == 72000.0


def test_informed_khong_pwr_giu_V():
    pool, _ = be(0.8)
    assert VictimToanTri("victim:0", V=5.0, c_V=1e-9).uoc_V(pool.t, pool) == 5.0



def test_farmer_loi_ich_tinh_tren_e():
    k, sigma = 0.8, 0.0016
    pool, _ = be(k)
    fa = Farmer("farmer:0", thuong_tuyen_tinh(sigma, 1e9), Q=1e9, pwr=PWR())
    p_e = pool.sqrt_price ** 2
    v = 10.0
    r = pool.quote_swap(zero_for_one=False, amount_in=v)
    ky_vong = sigma * v * (1 - k) - (v - p_e * r.amount_out)
    assert fa.loi_ich(pool, p_e, v) == pytest.approx(ky_vong, rel=1e-9)


def test_farmer_dao_ham_nhan_ty_le_bien():
    k, sigma = 0.8, 0.0016
    pool, _ = be(k)
    fa = Farmer("farmer:0", thuong_tuyen_tinh(sigma, 1e9), Q=1e9, pwr=PWR())
    p_e = pool.sqrt_price ** 2
    v = 10.0
    r = pool.quote_swap(zero_for_one=False, amount_in=v)
    ky_vong = sigma * (1 - k) - 1 + p_e * (1 - FEE) / r.sqrt_price_after ** 2
    assert fa.dao_ham(pool, p_e, v) == pytest.approx(ky_vong, rel=1e-5, abs=1e-12)



def test_tran_ap_len_khoi_luong_giao_dich_khong_phai_phan_duoc_ghi():
    """Trần Q của chương trình đếm khối lượng giao dịch: nửa tick là lot trẻ-hẹp thì farmer giao dịch tối đa Q và được ghi Q/2,
    kể cả khi không có nhịp mỗi giờ chặn trước."""
    Q = 10.0
    pool, _ = be(0.5)
    fa = Farmer("farmer:0", thuong_tuyen_tinh(0.01, Q), Q=Q, window=24, pwr=PWR())
    cho = type("ThiTruong", (), {"external_price": staticmethod(lambda t: pool.sqrt_price ** 2)})()
    for t in range(216, 226):
        pool.t = t
        fa.act(t, pool, cho)
    assert fa.v_cua_so == pytest.approx(Q, rel=1e-6) and fa.e_cua_so == pytest.approx(Q / 2, rel=1e-6)


def test_tro_cap_bang_sigma_nhan_e_co_tran():
    cfg = cau_hinh_bien_the({"id": "PWR_E", "k": 0.64, "sigma": 0.04, "L_A": 300000}, "f001")
    df = run_frame(dict(cfg, defense={"name": "pwr", "H": 168, "w_min": 10}, victim_type="adaptive"), seed=0)
    m = df.attrs["meta"]
    W, sig, Q = m["subsidy_window"], m["sigma"], m["Q_eff"]
    ky_vong = 0.0
    for owner, ds in m["pwr_ghi"].items():
        cs = pd.DataFrame(ds, columns=["t", "seq", "e"])
        if len(cs):
            ky_vong += sum(sig * min(e, Q) for e in cs.groupby(cs.t // W).e.sum())
    v_ghi = sum(e for ds in m["pwr_ghi"].values() for _, _, e in ds)
    v_that = float(df[(df.kind == "swap") & (df.role == "farmer")].amount1.clip(lower=0).sum())
    assert v_ghi < 0.999 * v_that
    tra = float(df[(df.kind == "subsidy") & (df.role == "farmer")].amount1.sum()) + m["subsidy_pending"]
    assert tra == pytest.approx(ky_vong, rel=1e-9)



def test_e_truoc_moc_cung_cua_so():
    from scenarios.quet_gd2 import _e_truoc_moc
    ghi = {"farmer:0": [(140, 3, 1.0), (168, 2, 2.0), (168, 9, 4.0), (170, 1, 8.0)], "farmer:1": [(168, 1, 16.0)]}
    assert _e_truoc_moc(ghi, "farmer:0", 24, 168, (168, 5)) == 2.0
    assert _e_truoc_moc(ghi, "farmer:1", 24, 170, (168, 5)) == 16.0
    assert _e_truoc_moc(ghi, "farmer:2", 24, 168, (168, 5)) == 0.0


def test_dung_lai_vi_the_giu_thoi_diem_mint():
    from scenarios.quet_gd2 import _dung_lai_vi_the
    mb = pd.DataFrame([
        dict(kind="mint", t=0, owner="bg:1", position_id=1, tick_lower=-100, tick_upper=100, liquidity=1e6),
        dict(kind="mint", t=150, owner="lp:0", position_id=2, tick_lower=0, tick_upper=1, liquidity=5e5),
        dict(kind="burn", t=160, owner="lp:0", position_id=2, tick_lower=0, tick_upper=1, liquidity=1e5),
    ])
    pool = Pool(FEE, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    ma = _dung_lai_vi_the(pool, mb)
    st = {p: pool._positions[q] for p, q in ma.items()}
    assert st[1].t_mint == 0 and st[2].t_mint == 150
    assert st[2].pos.liquidity == pytest.approx(4e5)


def test_phan_thuc_pwr_lot_gia_trung_khong_phong_thu_voi_thuong_log():
    from scenarios.quet_gd2 import phat_lai_ban_thang
    cfg = cau_hinh_bien_the({"id": "PWR_LOG", "k": 0.64, "subsidy_form": "log"}, "f001")
    df = run_frame(dict(cfg, defense={"name": "pwr", "H": 24, "w_min": 10}, victim_type="adaptive"), seed=0)
    assert any(e > 0 for ds in df.attrs["meta"]["pwr_ghi"].values() for t, _, e in ds
               if t // 24 == df.attrs["meta"]["t_rut"] // 24)
    a = phat_lai_ban_thang(df)
    df2 = df.copy()
    df2.attrs["meta"] = dict(df.attrs["meta"], defense=None, pwr_ghi=None)
    b = phat_lai_ban_thang(df2)
    assert a is not None and a.keys() == b.keys()
    for k in a:
        assert a[k] == pytest.approx(b[k], rel=1e-12, abs=1e-12), k

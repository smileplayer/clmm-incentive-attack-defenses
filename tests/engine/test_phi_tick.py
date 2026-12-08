"""Phí theo tick, cho obsRet* (TDSC Def. "observed fee retention": phí trả trong tick của tường trên cửa sổ nạn nhân
đọc). Engine cộng phí của từng đoạn swap vào tick của đoạn đó, quy về token1 (phí token0 nhân giá 1,0001^tick)."""
import pytest

from engine import Pool, sqrt_price_at_tick

FEE = 0.0001


def be() -> Pool:
    p = Pool(FEE, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    p.t = 0
    p.mint("bg:1", -100, 100, 1e9)
    return p


def test_mua_trong_mot_tick_phi_vao_dung_tick():
    p = be()
    r = p.swap("x", zero_for_one=False, amount_in=10.0)
    assert p.phi_tick == {0: pytest.approx(r.fee)}


def test_ban_qua_nhieu_tick_quy_ve_token1():
    # đoạn swap nằm giữa hai tick khởi tạo; khởi tạo từng tick để có nhiều đoạn (tường một tick luôn có biên khởi tạo)
    p = be()
    for j in range(6):
        p.mint("lp:mong", -j - 1, -j, 1.0)
    r = p.swap("x", zero_for_one=True, amount_in=2e5)
    assert len(r.doan) >= 3
    for tick, v, _ in r.doan:
        assert p.phi_tick[tick] == pytest.approx(v * FEE * 1.0001 ** tick)
    assert sum(p.phi_tick.values()) == pytest.approx(r.fee, rel=1e-3)  # giá quanh 1


def test_quote_khong_cong_phi():
    p = be()
    p.quote_swap(False, amount_in=10.0)
    assert p.phi_tick == {}

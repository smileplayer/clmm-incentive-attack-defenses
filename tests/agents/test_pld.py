"""PLD (bài TDSC Sec. 4.3, supp S3): ba đặc trưng tại mỗi Mint, cho mỗi tick lệnh mint phủ, tính sau mint.
- r: thanh khoản các lot trẻ hơn H (mọi độ rộng, mọi địa chỉ) chia thanh khoản lot già hơn; tường chia sẻ k cho k/(1−k).
- q: thanh khoản tick sau mint chia median, trên N = 201 tick quanh nó, của thanh khoản cũ hơn H_D = 720 h; bể trẻ hơn
  H_D dùng thanh khoản mint trong 24 h đầu; trong 24 h đầu chỉ có nhánh tồn kho.
- ι: token0 của cụm tài trợ (số dư + token0 trong vị thế của cụm) chia X(d) của Lemma 7, d = 30%.
Báo động nếu r ≥ m, hoặc q ≥ D, hoặc (r ≥ 1 và ι ≥ 1). Đối chiếu code/model.py (min_pad của C19, crash_inventory)."""
import importlib.util
import math
import os
from pathlib import Path

import numpy as np
import pytest

from defenses.pld import PLD
from engine import Pool, sqrt_price_at_tick

FEE = 0.0001
L_BG = 1_000_000.0
Z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25

_MODEL = Path(os.environ.get("TDSC_MODEL", Path(__file__).resolve().parents[3] / "tdsc_overleaf" / "code" / "model.py"))


def _model():
    if not _MODEL.exists():
        pytest.skip(f"không thấy code/model.py của bài TDSC ở {_MODEL} (đặt TDSC_MODEL)")
    spec = importlib.util.spec_from_file_location("tdsc_model", _MODEL)
    md = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(md)
    return md


def be_cu(t_nay: int = 1000) -> Pool:
    """Bể có nền rộng mint lúc t = 0 (đã cũ hơn H và H_D lúc t_nay)."""
    pool = Pool(FEE, Z0)
    pool.t = 0
    pool.mint("bg:1", -5000, 5000, L_BG)
    pool.t = t_nay
    return pool



@pytest.mark.parametrize("k", [0.5, 0.75, 0.9, 0.99])
def test_r_cua_tuong_tuoi_bang_k_chia_1_tru_k(k):
    pool = be_cu()
    pool.mint("attacker:0", 0, 1, k / (1 - k) * L_BG)
    assert PLD().r(pool, 0) == pytest.approx(k / (1 - k), rel=1e-12)


def test_r_khong_giam_khi_chia_tuong_nhieu_lot_nhieu_dia_chi():
    k = 0.9
    pool = be_cu(t_nay=900)
    for i in range(20):
        pool.t = 900 + 5 * i
        pool.mint(f"a{i}", 0, 1, k / (1 - k) * L_BG / 20)
    assert PLD().r(pool, 0) == pytest.approx(k / (1 - k), rel=1e-12)


def test_r_lot_gia_hon_H_tinh_vao_mau():
    pool = be_cu(t_nay=500)
    pool.mint("lp:0", 0, 1, 2 * L_BG)
    pool.t = 668
    pool.mint("attacker:0", 0, 1, 3 * L_BG)
    assert PLD().r(pool, 0) == pytest.approx(3 / 3, rel=1e-12)


def test_r_vo_cung_khi_khong_co_lot_gia():
    pool = Pool(FEE, Z0)
    pool.t = 0
    pool.mint("bg:1", -5000, 5000, L_BG)
    pool.t = 100
    assert PLD().r(pool, 0) == math.inf



@pytest.mark.parametrize("k", [0.5, 0.9, 0.99, 0.999])
def test_q_tren_nen_deu_bang_1_chia_1_tru_k(k):
    pool = be_cu()
    pool.mint("attacker:0", 0, 1, k / (1 - k) * L_BG)
    assert PLD().q(pool, 0) == pytest.approx(1 / (1 - k), rel=1e-12)


def test_q_chi_tinh_thanh_khoan_cu_hon_HD():
    k = 0.99
    pool = be_cu(t_nay=300)
    pool.mint("pad:tre", -100, 101, 5 * L_BG)
    pool.t = 1000
    pool.mint("attacker:0", 0, 1, k / (1 - k) * L_BG)
    L = pool.liquidity_at(0)
    assert PLD().q(pool, 0) == pytest.approx(L / L_BG, rel=1e-12)

    pool2 = be_cu(t_nay=200)
    pool2.mint("pad:gia", -100, 101, 5 * L_BG)
    pool2.t = 1000
    pool2.mint("attacker:0", 0, 1, k / (1 - k) * L_BG)
    assert PLD().q(pool2, 0) == pytest.approx(pool2.liquidity_at(0) / (6 * L_BG), rel=1e-12)


def test_q_lot_tuoi_dung_HD_tinh_la_cu():
    pool = be_cu(t_nay=280)
    pool.mint("pad", -100, 101, 5 * L_BG)
    pool.t = 1000
    pool.mint("attacker:0", 0, 1, 99 * L_BG)
    assert PLD().q(pool, 0) == pytest.approx(pool.liquidity_at(0) / (6 * L_BG), rel=1e-12)


def test_q_be_tre_dung_thanh_khoan_24h_dau():
    pool = Pool(FEE, Z0)
    pool.t = 0
    pool.mint("bg:1", -5000, 5000, L_BG)
    pool.t = 10
    pool.mint("bg:2", -5000, 5000, 3 * L_BG)
    pool.t = 24
    pool.mint("bg:3", -5000, 5000, 7 * L_BG)
    pool.t = 100
    pool.mint("attacker:0", 0, 1, 99 * L_BG)
    assert PLD().q(pool, 0) == pytest.approx(pool.liquidity_at(0) / (4 * L_BG), rel=1e-12)


def test_q_median_tren_N_tick_quanh_tick():
    pool = be_cu(t_nay=0)
    for j in range(-100, 101):
        if j != 0 and abs(j) % 7:
            pool.mint(f"lp:{j}", j, j + 1, (abs(j) % 7) * L_BG)
    pool.t = 1000
    pool.mint("attacker:0", 0, 1, 50 * L_BG)
    sau = [L_BG + (abs(j) % 7) * L_BG for j in range(-100, 101) if j != 0] + [L_BG]
    assert PLD().q(pool, 0) == pytest.approx(pool.liquidity_at(0) / np.median(sau), rel=1e-12)



def test_X_mot_khoang_khop_crash_inventory():
    md = _model()
    pool = be_cu()
    X = PLD().X(pool)
    assert X == pytest.approx(md.crash_inventory(L_BG, Z0, Z0 * math.sqrt(0.7), FEE), rel=1e-9)


def test_X_nhieu_khoang_khop_piecewise_va_engine():
    md = _model()
    pool = be_cu()
    pool.mint("lp:0", -1500, -200, 4 * L_BG)
    z_end = Z0 * math.sqrt(0.7)
    a, b = sqrt_price_at_tick(-200), sqrt_price_at_tick(-1500)
    doan = [(L_BG, Z0, a), (5 * L_BG, a, b), (L_BG, b, z_end)]
    X = PLD().X(pool)
    assert X == pytest.approx(md.crash_inventory_piecewise(doan, FEE), rel=1e-9)
    pool.swap("x", zero_for_one=True, amount_in=X)
    assert pool.sqrt_price == pytest.approx(z_end, rel=1e-9)


def test_X_bo_thanh_khoan_cua_cum_khop_be_da_rut():
    import copy
    pool = be_cu()
    pool.mint("lp:0", -1500, -200, 4 * L_BG)
    pool.mint("attacker:0", -1, 1, 50 * L_BG)
    pool.mint("attacker:0", -800, -600, 3 * L_BG)
    pld = PLD()
    rut = copy.deepcopy(pool)
    for st in list(rut._positions.values()):
        if st.pos.owner == "attacker:0":
            rut.burn(st.pos.id)
    assert pld.X(pool, bo_chu={"attacker:0"}) == pytest.approx(pld.X(rut), rel=1e-9)
    assert pld.X(pool, bo_chu={"attacker:0"}) < pld.X(pool)
    assert pld.X(pool, bo_chu={"ai:khac"}) == pytest.approx(pld.X(pool), rel=1e-12)


def _ton_kho_giua(pld, pool):
    X_co, X_bo = pld.X(pool), pld.X(pool, bo_chu={"attacker:0"})
    tk = 0.5 * (X_co + X_bo)
    assert X_bo < tk < X_co
    return tk


def test_danh_gia_mint_tinh_iota_khong_gom_thanh_khoan_cua_cum():
    pld = PLD()
    pool = be_cu()
    pool.mint("attacker:0", 0, 1, 2 * L_BG)
    tk = _ton_kho_giua(pld, pool)
    assert pld.iota(pool, tk, bo_chu={"attacker:0"}) > 1.0 > pld.iota(pool, tk)
    assert pld.danh_gia_mint(pool, 0, 1, tk, cum={"attacker:0"}) == [0]


def test_pwrd_sau_mint_bo_thanh_khoan_cua_chinh_minter():
    from defenses.pwrd import PWRD
    pld = PLD()
    pool = be_cu()
    pid, _, _ = pool.mint("attacker:0", 0, 1, 2 * L_BG)
    tk = _ton_kho_giua(pld, pool)
    a0 = pool.position_amounts(pid)[0]
    d = PWRD(pld, ton_kho=lambda o: tk - a0 if o == "attacker:0" else 0.0)
    d.sau_mint(pool, pid, "attacker:0", 0, 1)
    assert [j for _, j, *_ in d.bao_dong] == [0]


def test_token0_cum_gom_so_du_va_vi_the():
    pool = be_cu()
    pid, _, _ = pool.mint("attacker:0", 5, 6, 3 * L_BG)
    pool.mint("lp:khac", 5, 6, L_BG)
    a0 = pool.position_amounts(pid)[0]
    assert a0 > 0
    pld = PLD()
    assert pld.token0_cum(pool, {"attacker:0", "attacker:1"}, 1234.0) == pytest.approx(1234.0 + a0, rel=1e-12)
    assert pld.iota(pool, 1234.0 + a0) == pytest.approx((1234.0 + a0) / pld.X(pool), rel=1e-12)



@pytest.mark.parametrize("r, q, iota, tuoi, bao", [
    (3.0, 0.0, 0.0, 1000, True),
    (2.99, 99.9, 0.99, 1000, False),
    (2.99, 100.0, 0.0, 1000, True),
    (1.0, 0.0, 1.0, 1000, True),
    (0.99, 0.0, 50.0, 1000, False),
    (1.0, 0.0, 0.99, 1000, False),
    (math.inf, math.inf, 0.0, 23, False),
    (math.inf, math.inf, 1.0, 23, True),
    (math.inf, 0.0, 0.0, 24, True),
])
def test_luat_bao_dong(r, q, iota, tuoi, bao):
    assert PLD().bao_dong(r, q, iota, tuoi) is bao


def test_danh_gia_mint_tra_tick_bi_gan_co():
    pld = PLD()
    pool = be_cu()
    pool.mint("lp:rong", -300, 300, 0.5 * L_BG)
    assert pld.danh_gia_mint(pool, -300, 300, 0.0) == []
    pool.mint("attacker:0", 0, 2, 9 * L_BG)
    assert pld.danh_gia_mint(pool, 0, 2, 0.0) == [0, 1]



@pytest.mark.parametrize("seed", range(12))
def test_min_pad_C19(seed):
    md = _model()
    rng = np.random.default_rng(seed)
    N, D = 201, 100.0
    other = list(L_BG * rng.lognormal(0.0, 1.0, N - 1))
    kk = float(rng.uniform(0.9, 0.999))
    Lbg = float(np.median(other)) * float(rng.uniform(0.5, 2.0))
    L = Lbg / (1 - kk)
    thr = L / D
    P = md.min_pad(other, L, D)
    ticks = [j for j in range(-100, 101) if j != 0]
    chon = sorted(range(N - 1), key=lambda j: max(0.0, thr - other[j]))[: (N + 1) // 2 - 1]

    def dung(pad: dict[int, float]) -> list[int]:
        pool = Pool(FEE, Z0)
        pool.t = 0
        for j, d in zip(ticks, other):
            pool.mint(f"lp:{j}", j, j + 1, d)
        pool.mint("bg:0", 0, 1, Lbg)
        pool.mint("attacker:0", 0, 1, 0.9 * (L - Lbg))
        for i, x in pad.items():
            if x > 0:
                pool.mint("attacker:pad", ticks[i], ticks[i] + 1, x)
        pool.t = 1000
        pool.mint("attacker:0", 0, 1, 0.1 * (L - Lbg))
        return PLD(N=N, D=D).danh_gia_mint(pool, 0, 1, 0.0)

    du = {i: max(0.0, thr - other[i]) + 1e-6 * thr for i in chon}
    assert dung(du) == []
    thieu, con = {}, 0.98 * P
    for i in chon:
        x = min(max(0.0, thr - other[i]), con)
        thieu[i], con = x, con - x
    assert P == 0 or dung(thieu) == [0]

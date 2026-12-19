"""PoolInt: cùng API với engine.pool.Pool nhưng giá, tick, thanh khoản, lượng swap và phí tính bằng số nguyên Q64.96
(toán của engine.pool_q96 = Uniswap v3 core). Token: 1 đơn vị số thực = 10^18 đơn vị gốc (wei).

(a) chạy lại bộ test engine hiện có với PoolInt thay Pool (bản sao module, không đụng module gốc);
(b) cạnh tường thanh khoản: PoolInt trùng PoolQ96 từng wei, số thực lệch;
(c) fee_weight: tổng phí trả cho LP = tổng phí bể thu (chỉ hụt bụi làm tròn xuống, vài wei);
(d) PoolInt tái lập các swap thật đến từng wei (cùng đáp án test_pool_q96.py).
"""
from __future__ import annotations

import importlib.util
import random
from pathlib import Path

import pytest

from engine import Pool, sqrt_price_at_tick, tao_pool
from engine.pool_int import PoolInt
from engine.pool_q96 import PoolQ96, get_sqrt_ratio_at_tick

DAY = Path(__file__).parent
S = PoolInt.SCALE

MODULE_CU = ["test_pool_basic", "test_swap", "test_fee_weight", "test_phat_rut_som", "test_cross_check",
             "test_phi_tick", "test_sau_mint", "test_fee_weight_gd3", "test_log_phat_lai"]

KHONG_AP_DUNG: dict[str, str] = {
    "test_swap::test_tuong_ngay_duoi_gia_kich_hoat_khi_ban":
        "đáp án tính lại từ sqrt_price_after số thực: Δ√P ≈ 5e-7 nên làm tròn √P (1e-16) thành sai số 2e-10 > 1e-12"
        " của chính công thức đối chiếu — đúng hiện tượng tường khuếch đại sai số số thực",
}


def _ban_sao(ten: str):
    spec = importlib.util.spec_from_file_location(f"_int_{ten}", DAY / f"{ten}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.Pool = PoolInt
    return mod


def _ca_cu():
    for ten in MODULE_CU:
        mod = _ban_sao(ten)
        for ham, fn in vars(mod).items():
            if not (ham.startswith("test_") and callable(fn)) or getattr(fn, "__module__", "") != mod.__name__:
                continue
            nhan = f"{ten}::{ham}"
            marks = [pytest.mark.xfail(reason=KHONG_AP_DUNG[nhan], strict=True)] if nhan in KHONG_AP_DUNG else []
            pm = [m for m in getattr(fn, "pytestmark", []) if m.name == "parametrize"]
            bo = [{}]
            for m in pm:
                ten_ts = [x.strip() for x in m.args[0].split(",")] if isinstance(m.args[0], str) else list(m.args[0])
                bo = [dict(b, **dict(zip(ten_ts, gt if len(ten_ts) > 1 else (gt,)))) for b in bo for gt in m.args[1]]
            for k, kw in enumerate(bo):
                yield pytest.param(fn, kw, id=f"{nhan}[{k}]" if pm else nhan, marks=marks)


@pytest.mark.parametrize("fn, kw", list(_ca_cu()))
def test_bo_test_cu_voi_pool_int(fn, kw):
    fn(**kw)


@pytest.mark.parametrize("seed", range(4))
@pytest.mark.parametrize("fw", [None, lambda w: min(1.0, (w / 40) ** 1.5)])
def test_hai_engine_trung_nhau_xa_tuong(seed, fw):
    rng = random.Random(seed)
    a, b = Pool(0.003, 1.0, fee_weight=fw), PoolInt(0.003, 1.0, fee_weight=fw)
    ids = []
    for k in range(25):
        lo = rng.randint(-400, 300)
        hi, L = lo + rng.randint(1, 150), rng.uniform(1e4, 1e6)
        ids.append((a.mint(f"victim:{k}", lo, hi, L), b.mint(f"victim:{k}", lo, hi, L)))
    for (pa, *ma), (pb, *mb) in ids:
        assert mb == pytest.approx(ma, rel=1e-9)
    for _ in range(300):
        down = rng.random() < 0.5
        if rng.random() < 0.3:
            lim = sqrt_price_at_tick(rng.randint(-450, 450)) * rng.uniform(1, 1.0001)
            ra, rb = a.swap("arb:0", down, sqrt_price_limit=lim), b.swap("arb:0", down, sqrt_price_limit=lim)
        else:
            v = rng.uniform(1, 3000)
            ra, rb = a.swap("bg:0", down, amount_in=v), b.swap("bg:0", down, amount_in=v)
        assert rb.tick_after == ra.tick_after and b.tick == a.tick
        assert b.sqrt_price == pytest.approx(a.sqrt_price, rel=1e-12)
        assert b.liquidity == pytest.approx(a.liquidity, rel=1e-9)
        for x in ("amount_in", "amount_out", "fee"):
            assert getattr(rb, x) == pytest.approx(getattr(ra, x), rel=1e-9, abs=1e-12)
        assert [d[0] for d in rb.doan] == [d[0] for d in ra.doan]
    for (pa, *_), (pb, *_) in ids:
        assert b.fees_owed(pb) == pytest.approx(a.fees_owed(pa), rel=1e-8, abs=1e-12)
        assert b.position_amounts(pb) == pytest.approx(a.position_amounts(pa), rel=1e-9, abs=1e-12)
        assert b.burn(pb) == pytest.approx(a.burn(pa), rel=1e-9, abs=1e-12)
        assert b.collect(pb) == pytest.approx(a.collect(pa), rel=1e-8, abs=1e-12)
    assert b.liquidity == 0 and b._ticks == {}


def test_doi_tuong_tac_nhan_doc_duoc():
    """Các thuộc tính tác nhân/biện pháp đọc thẳng (pld, pwr, evasion, run.py) có mặt và cùng kiểu số thực."""
    p = PoolInt(0.0025, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    pid, *_ = p.mint("attacker:0", -1, 0, 5e9)
    p.mint("bg:1", -100, 100, 1e6)
    st = p._positions[pid]
    assert isinstance(st.pos.liquidity, float) and st.pos.liquidity == 5e9 and st.t_mint == 0
    st.t_mint = -3
    assert p._positions[pid].t_mint == -3
    assert p._ticks[-1].liquidity_net == pytest.approx(5e9) and p._ticks[100].liquidity_net == pytest.approx(-1e6)
    assert p._next_initialized(True, p.tick) == 0 and p._next_initialized(False, p.tick) == 100
    assert p._active_sums(p.tick) == pytest.approx((1e6, 1e6))
    assert p._state(pid).pos.owner == "attacker:0"
    assert isinstance(p.sqrt_price, float) and isinstance(p.liquidity, float)
    assert isinstance(p.liquidity_weighted, float)


def test_rut_het_bang_so_thuc_khong_de_bui():
    p = PoolInt(0.003, 1.0)
    pid, *_ = p.mint("victim:0", -10, 10, 123456.789012345678)
    p.burn(pid, p._positions[pid].pos.liquidity)
    assert p.positions() == [] and p._ticks == {} and p.liquidity == 0


L1, L2 = 19045173488255170940548889901, 108642248323335155997372501


def _ba_be(z: int):
    q = PoolQ96(100, z)
    q.modify(-7100, -6900, L2)
    q.modify(-6989, -6900, L1 - L2)
    i = PoolInt.tu_q96(100, z)
    i.mint_int("bg:1", -7100, -6900, L2)
    i.mint_int("attacker:0", -6989, -6900, L1 - L2)
    f = Pool(0.0001, z / 2 ** 96)
    f.mint("bg:1", -7100, -6900, L2 / S)
    f.mint("attacker:0", -6989, -6900, (L1 - L2) / S)
    return q, i, f


def test_tuong_so_nguyen_trung_q96_so_thuc_lech():
    rng = random.Random(3)
    q, i, f = _ba_be(55862872688502088623383703421)
    lech_f = 0.0
    for k in range(400):
        down = q.tick >= -6989 if rng.random() < 0.8 else rng.random() < 0.5
        v = rng.randint(10 ** 20, 3 * 10 ** 22)
        a0, a1 = q.swap(down, v)
        vao, ra, phi = i.swap_int("x", down, v)
        assert (vao, -ra) == ((a0, a1) if down else (a1, a0))
        assert (i.sqrt_price_x96, i.tick, i.liquidity_int) == (q.sqrt_price_x96, q.tick, q.liquidity)
        rf = f.swap("x", down, amount_in=v / S)
        lech_f = max(lech_f, abs(rf.amount_out * S / ra - 1), abs(f.sqrt_price * 2 ** 96 / q.sqrt_price_x96 - 1))
    assert lech_f > 1e-9


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("phat", [None, 30])
def test_fee_weight_bao_toan_tong_phi_den_wei(seed, phat):
    rng = random.Random(seed)
    p = PoolInt(0.003, 1.0, fee_weight=lambda w: min(1.0, (w / 40) ** 1.5), phat_rut_som=phat)
    pids, phi_vao, so_buoc = [], [0, 0], 0
    for k in range(25):
        lo = rng.randint(-300, 250)
        pids.append(p.mint(f"victim:{k}", lo, lo + rng.randint(1, 120), rng.uniform(1e4, 1e6))[0])
    for t in range(300):
        p.t = t // 10
        down = rng.random() < 0.5
        if rng.random() < 0.3:
            vao, ra, phi = p.swap_int("arb:0", down, None, get_sqrt_ratio_at_tick(rng.randint(-350, 350)) + 17)
        else:
            vao, ra, phi = p.swap_int("bg:0", down, rng.randint(10 ** 18, 3 * 10 ** 21))
        phi_vao[0 if down else 1] += phi
        so_buoc += 1
    da_tra = [0, 0]
    for pid in pids:
        p.burn(pid)
    p.t = 10 ** 6
    for pid in pids:
        f0, f1 = p.collect_int(pid)
        da_tra[0] += f0
        da_tra[1] += f1
    mat = p.donate_mat_int
    for k in (0, 1):
        thieu = phi_vao[k] - da_tra[k]
        assert 0 <= thieu - mat[k] <= 4 * (so_buoc + 2 * len(pids))
        assert da_tra[k] / S == pytest.approx(phi_vao[k] / S, rel=1e-12) or phat is not None


def test_fee_weight_ty_le_chia_dung():
    p = PoolInt(0.003, 1.0, fee_weight=lambda w: min(1.0, w / 100))
    a, *_ = p.mint("attacker:0", -1, 1, 4e6)
    b, *_ = p.mint("victim:0", -50, 50, 1e6)
    vao, ra, phi = p.swap_int("farmer:0", False, 50 * S)
    fa, fb = p.fees_owed_int(a)[1], p.fees_owed_int(b)[1]
    assert 0 <= phi - (fa + fb) <= 2
    assert fa / fb == pytest.approx(8e4 / 1e6, rel=1e-12)


def _be_hai_tang(z: int) -> PoolInt:
    p = PoolInt.tu_q96(100, z)
    p.mint_int("bg", -7100, -6900, L2)
    p.mint_int("tuong", -6989, -6900, L1 - L2)
    return p


def test_ban_vuot_tuong_khop_tung_wei():
    p = _be_hai_tang(55862872688502088623383703421)
    assert p.tick == -6989
    vao, ra, _ = p.swap_int("x", True, 21554190613780198843848)
    assert (vao, -ra) == (21554190613780198843848, -10714557260724133302467)
    assert p.sqrt_price_x96 == 55861792336725778465946439650
    assert p.tick == -6990 and p.liquidity_int == L2


def test_ban_trong_tick_khop_tung_wei():
    p = _be_hai_tang(55861792336725778465946439650)
    vao, ra, _ = p.swap_int("x", True, 2081847550819831738414)
    assert (vao, -ra) == (2081847550819831738414, -1034832809732792343998)
    assert p.sqrt_price_x96 == 55861037677251311456399120162


@pytest.mark.parametrize("z0, a0, a1, z1", [
    (55867025990692109800035245220, -275723478512808689303, 137109997214885686787, 55867026409426760934008073317),
    (55867027885396632267678853575, -1014594574483642162840, 504531105808934095964, 55867029426237277505508960031),
])
def test_mua_trong_tick_khop_tung_wei(z0, a0, a1, z1):
    p = PoolInt.tu_q96(100, z0)
    p.mint_int("bg", -7100, -6900, 25939785052280997892165266139)
    assert p.tick == -6988
    vao, ra, _ = p.swap_int("x", False, a1)
    assert (vao, -ra) == (a1, a0)
    assert p.sqrt_price_x96 == z1


def test_hoi_gia_khong_doi_trang_thai_va_log():
    p = _be_hai_tang(55862872688502088623383703421)
    truoc = (p.sqrt_price_x96, p.tick, p.liquidity_int, len(p.log), p.fee_growth_global0)
    q = p.quote_swap(True, amount_in=21554.190613780198843848)
    assert (p.sqrt_price_x96, p.tick, p.liquidity_int, len(p.log), p.fee_growth_global0) == truoc
    assert q.tick_after == -6990


def test_tao_pool_chon_engine():
    assert type(tao_pool("float", 0.003, 1.0)) is Pool
    assert type(tao_pool({"engine": "float"}, 0.003, 1.0)) is Pool
    assert type(tao_pool({}, 0.003, 1.0)) is PoolInt
    assert type(tao_pool({"engine": "int"}, 0.003, 1.0, phat_rut_som=5)) is PoolInt
    assert tao_pool("int", 0.003, 1.0).phat_rut_som is None
    nhanh = tao_pool({"engine": "int_nhanh"}, 0.003, 1.0)
    assert type(nhanh) is PoolInt and nhanh.theo_word is False
    with pytest.raises(ValueError):
        tao_pool("decimal", 0.003, 1.0)


def test_phi_khong_nguyen_pip_bao_loi():
    with pytest.raises(ValueError):
        PoolInt(0.0030000005, 1.0)


def test_run_chon_engine_qua_cfg(monkeypatch):
    """scenarios.run: cfg["engine"] = "int" → PoolInt; thiếu khóa → Pool như cũ; kết quả hai engine gần nhau."""
    import engine
    from scenarios.run import nap_config, run_frame
    tao = []

    class Dem(PoolInt):
        def __init__(self, *a, **kw):
            tao.append(1)
            super().__init__(*a, **kw)

    monkeypatch.setitem(engine.ENGINE, "int", Dem)
    cfg = nap_config("co_so")
    cfg.update(steps=120, t_m=24, wall_schedule=[[24, 0.6], [36, 0.4]], t_0=96, victim_delay=12, bg_band=0.2)
    f = run_frame(dict(cfg, engine="float"), 0)
    assert tao == []
    i = run_frame(dict(cfg, engine="int"), 0)
    assert tao == [1]
    assert abs(len(i) - len(f)) <= 0.02 * len(f)
    for c in ("amount0", "amount1", "fee0", "fee1"):
        assert i[c].abs().sum() == pytest.approx(f[c].abs().sum(), rel=1e-6)


def test_che_do_nhanh_khong_theo_word():
    """theo_word=False: bước thẳng tới tick khởi tạo kế (bỏ điểm dừng ở biên word 256 tick). Chỉ khác làm tròn cỡ wei
    ở các điểm tách bước; nhanh hơn nhiều khi swap đi qua dải rộng chỉ có thanh khoản toàn dải."""
    rng = random.Random(11)
    a, b = PoolInt(0.003, 1.0), PoolInt(0.003, 1.0)
    b.theo_word = False
    assert a.theo_word is True
    for p in (a, b):
        p.mint("bg:1", -887272, 887272, 50.0)
        p.mint("victim:0", -3000, 2000, 1e6)
    for _ in range(100):
        down, v = rng.random() < 0.5, rng.uniform(1, 5e5)
        ra, rb = a.swap("x", down, amount_in=v), b.swap("x", down, amount_in=v)
        assert rb.tick_after == ra.tick_after
        assert abs(b.sqrt_price_x96 - a.sqrt_price_x96) <= 1e-15 * a.sqrt_price_x96
        assert rb.amount_out == pytest.approx(ra.amount_out, rel=1e-15, abs=1e-15)
    r = b.swap("x", True, sqrt_price_limit=1e-12)
    assert r.tick_after < -500000 and b.liquidity == pytest.approx(50.0)


def test_che_do_nhanh_van_khop_wei_trong_mot_word():
    p = _be_hai_tang(55862872688502088623383703421)
    p.theo_word = False
    vao, ra, _ = p.swap_int("x", True, 21554190613780198843848)
    assert (vao, -ra) == (21554190613780198843848, -10714557260724133302467)
    assert p.sqrt_price_x96 == 55861792336725778465946439650

"""Bản nhanh của PWR / PWR+D phải trùng từng bit với bản gốc.

Bản gốc chép nguyên văn vào đây (PWRGoc, he_so_goc, bi_gan_co_goc) làm chuẩn. Các trạng thái bể sinh ngẫu nhiên có
mint/burn một phần giữa chừng, lot đổi tuổi qua mốc H, nhiều lot cùng tick, delta khác 1, w_min khác nhau; so sánh bằng
`==` trên số thực (không dùng approx).
"""
import json
import math
import random
from pathlib import Path

import numpy as np
import pytest

from defenses.pld import PLD
from defenses.pwr import PWR
from defenses.pwrd import PWRD
from engine import Pool, PoolInt, sqrt_price_at_tick

FEE = 0.0001
Z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25


class PWRGoc:
    """Chép nguyên văn defenses/pwr.py trước khi tối ưu."""

    def __init__(self, H=168, w_min=10, delta=1.0):
        self.H, self.w_min, self.delta = float(H), int(w_min), float(delta)

    def lot_tre_hep(self, pool, bo_owner=None):
        t = pool.t
        ds = []
        for st in pool._positions.values():
            p = st.pos
            if (p.liquidity > 0 and t - st.t_mint < self.H and p.tick_upper - p.tick_lower < self.w_min
                    and p.owner != bo_owner):
                ds.append((p.tick_lower, p.tick_upper, p.liquidity))
        return ds

    @staticmethod
    def _Y(lots, tick):
        return sum(l for lo, hi, l in lots if lo <= tick < hi)

    def y_cua(self, pool, res):
        if not res.doan:
            return 0.0
        lots = self.lot_tre_hep(pool)
        if not lots:
            return 0.0
        y = 0.0
        for tick, v_i, L_i in res.doan:
            if L_i > 0:
                y += v_i * min(1.0, self._Y(lots, tick) / L_i)
        return y

    def y_cua_chu(self, pool, res, chu):
        if not res.doan:
            return 0.0
        lots = self.lot_tre_hep(pool)
        t = pool.t
        cua_chu = [(st.pos.tick_lower, st.pos.tick_upper, st.pos.liquidity) for st in pool._positions.values()
                   if st.pos.owner == chu and st.pos.liquidity > 0 and t - st.t_mint < self.H
                   and st.pos.tick_upper - st.pos.tick_lower < self.w_min]
        y = 0.0
        for tick, v_i, L_i in res.doan:
            Y = self._Y(lots, tick)
            if L_i > 0 and Y > 0:
                y += v_i * min(1.0, Y / L_i) * self._Y(cua_chu, tick) / Y
        return y

    def y_cua_tien_to(self, pool, res, tien_to):
        if not res.doan:
            return 0.0
        lots = self.lot_tre_hep(pool)
        t = pool.t
        cua = [(st.pos.tick_lower, st.pos.tick_upper, st.pos.liquidity) for st in pool._positions.values()
               if st.pos.owner.startswith(tien_to) and st.pos.liquidity > 0 and t - st.t_mint < self.H
               and st.pos.tick_upper - st.pos.tick_lower < self.w_min]
        if not cua:
            return 0.0
        y = 0.0
        for tick, v_i, L_i in res.doan:
            Y = self._Y(lots, tick)
            if L_i > 0 and Y > 0:
                y += v_i * min(1.0, Y / L_i) * self._Y(cua, tick) / Y
        return y

    def pi_cua(self, pool, res):
        return self.y_cua(pool, res) / res.amount_in if res.amount_in > 0 else 0.0

    def du_dieu_kien(self, pool, res):
        return max(0.0, res.amount_in - self.delta * self.y_cua(pool, res))

    def ty_le_bien(self, pool, res):
        if not res.doan:
            return 1.0
        tick, _, L_i = res.doan[-1]
        if L_i <= 0:
            return 1.0
        return 1.0 - self.delta * min(1.0, self._Y(self.lot_tre_hep(pool), tick) / L_i)

    def Y_victim(self, pool, tick, bo_owner):
        return sum(l for lo, hi, l in self.lot_tre_hep(pool, bo_owner=bo_owner) if lo <= tick < hi)


def bi_gan_co_goc(d, pool, tick):
    return any(pid in pool._positions and pool._positions[pid].pos.liquidity > 0
               and (d.han_co is None or pool.t - t < d.han_co) for pid, t in d.co.get(tick, {}).items())


def he_so_goc(d, pool, tick_lower, tick_upper):
    return d.he_so if any(tick_lower <= j < tick_upper and bi_gan_co_goc(d, pool, j) for j in d.co) else 1.0


CHU = ["bg:1", "lp:2", "attacker:0", "attacker:1", "theo:3", "theo:4", "farmer:0", "victim:0"]
RONG = [1, 1, 1, 2, 3, 9, 10, 11, 25, 60]
THAM_SO = [(168, 10, 1.0), (5, 3, 0.37), (0, 10, 1.0), (24, 1, 0.5), (40, 12, 0.8), (168.0, 10, 0.0)]


def be_ngau_nhien(loai, rng):
    pool = (Pool if loai == "float" else PoolInt)(FEE, Z0)
    pool.t = 0
    pool.mint("bg:1", -3000, 3000, 2e6)
    pool.mint("bg:1", -400, 400, 1e6)
    pool.t = 300
    return pool


def buoc_ngau_nhien(pool, rng, pid_con):
    loai = rng.choice(["mint", "mint", "mint", "burn", "burn_mot_phan", "t", "t", "swap", "mint_cung_tick"])
    if loai.startswith("mint"):
        w = rng.choice(RONG)
        lo = pool.tick + rng.randint(-15, 15)
        if loai == "mint_cung_tick":
            lo, w = pool.tick, 1
        pid, _, _ = pool.mint(rng.choice(CHU), lo, lo + w, rng.choice([1e4, 3e5, 2e6, 7e7]))
        pid_con.append(pid)
    elif loai == "burn" and pid_con:
        pool.burn(pid_con.pop(rng.randrange(len(pid_con))))
    elif loai == "burn_mot_phan" and pid_con:
        pid = rng.choice(pid_con)
        st = pool._positions[pid]
        if st.pos.liquidity > 0:
            pool.burn(pid, st.pos.liquidity * rng.choice([0.25, 0.5, 0.9]))
    elif loai == "t":
        pool.t += rng.choice([0, 0, 1, 3, 5, 39, 40, 41, 167, 168, 169, 400])
    elif loai == "swap":
        pool.swap("x", rng.random() < 0.5, amount_in=rng.choice([0.5, 5.0, 300.0, 4e4]))


def cac_swap(pool, rng):
    ds = []
    for xuong in (False, True):
        for v in (0.0, 1e-3, 0.7, 40.0, 5e3, 3e5):
            ds.append(pool.quote_swap(zero_for_one=xuong, amount_in=v))
    return ds


def so_sanh_pwr(moi, goc, pool, rng):
    assert moi.lot_tre_hep(pool) == goc.lot_tre_hep(pool)
    for bo in ("victim:0", "attacker:0", "khong_ai"):
        assert moi.lot_tre_hep(pool, bo_owner=bo) == goc.lot_tre_hep(pool, bo_owner=bo)
    for res in cac_swap(pool, rng):
        for lan in range(2):
            assert moi.y_cua(pool, res) == goc.y_cua(pool, res)
            assert moi.pi_cua(pool, res) == goc.pi_cua(pool, res)
            assert moi.du_dieu_kien(pool, res) == goc.du_dieu_kien(pool, res)
            assert moi.ty_le_bien(pool, res) == goc.ty_le_bien(pool, res)
            for chu in ("attacker:0", "attacker:1", "attacker:", "farmer:0", "farmer", "lp:2", "bg:", "khong_ai"):
                assert moi.y_cua_chu(pool, res, chu) == goc.y_cua_chu(pool, res, chu)
            for tt in ("theo:", "attacker:", "a", "khong_ai"):
                assert moi.y_cua_tien_to(pool, res, tt) == goc.y_cua_tien_to(pool, res, tt)
    for tick in range(pool.tick - 20, pool.tick + 21, 4):
        Y = moi.lot_tre_hep(pool, bo_owner="victim:0")
        assert sum(l for lo, hi, l in Y if lo <= tick < hi) == goc.Y_victim(pool, tick, "victim:0")


@pytest.mark.parametrize("loai", ["float", "int"])
@pytest.mark.parametrize("tham_so", THAM_SO)
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_pwr_nhanh_trung_bit_tren_trang_thai_ngau_nhien(loai, tham_so, seed):
    rng = random.Random(1000 * seed + 7)
    pool = be_ngau_nhien(loai, rng)
    moi, goc = PWR(*tham_so), PWRGoc(*tham_so)
    pid_con = []
    for _ in range(45):
        buoc_ngau_nhien(pool, rng, pid_con)
        so_sanh_pwr(moi, goc, pool, rng)


@pytest.mark.parametrize("loai", ["float", "int"])
def test_lot_doi_tuoi_qua_moc_H_giua_chung(loai):
    pool = be_ngau_nhien(loai, None)
    moi, goc = PWR(H=168, w_min=10, delta=1.0), PWRGoc(H=168, w_min=10, delta=1.0)
    pool.t = 1000
    pool.mint("attacker:0", pool.tick, pool.tick + 1, 5e6)
    pool.t = 1100
    pool.mint("attacker:0", pool.tick, pool.tick + 2, 3e6)
    for t in (1100, 1167, 1168, 1169, 1267, 1268, 1269, 1100, 1168):
        pool.t = t
        so_sanh_pwr(moi, goc, pool, None)
    pool.t = 1167
    assert len(moi.lot_tre_hep(pool)) == 2
    pool.t = 1168
    assert len(moi.lot_tre_hep(pool)) == 1
    pool.t = 1268
    assert moi.lot_tre_hep(pool) == []


@pytest.mark.parametrize("loai", ["float", "int"])
def test_mint_burn_giua_cac_vong_con_khong_dung_bo_nho_dem_cu(loai):
    pool = be_ngau_nhien(loai, None)
    moi, goc = PWR(), PWRGoc()
    pool.t = 500
    res = pool.quote_swap(zero_for_one=False, amount_in=50.0)
    truoc = moi.y_cua(pool, res)
    pid, _, _ = pool.mint("attacker:0", pool.tick, pool.tick + 1, 9e7)
    res = pool.quote_swap(zero_for_one=False, amount_in=50.0)
    assert moi.y_cua(pool, res) == goc.y_cua(pool, res) > truoc
    pool.burn(pid, pool._positions[pid].pos.liquidity / 2)
    res = pool.quote_swap(zero_for_one=False, amount_in=50.0)
    assert moi.y_cua(pool, res) == goc.y_cua(pool, res)
    pool.burn(pid)
    res = pool.quote_swap(zero_for_one=False, amount_in=50.0)
    assert moi.y_cua(pool, res) == goc.y_cua(pool, res) == 0.0


def test_doi_H_va_w_min_tren_cung_doi_tuong_khong_dung_bo_nho_dem_cu():
    pool = be_ngau_nhien("int", None)
    pool.t = 1000
    pool.mint("attacker:0", pool.tick, pool.tick + 8, 9e7)
    pool.t = 1050
    moi, goc = PWR(H=168, w_min=10), PWRGoc(H=168, w_min=10)
    res = pool.quote_swap(zero_for_one=False, amount_in=50.0)
    assert moi.y_cua(pool, res) == goc.y_cua(pool, res) > 0
    moi.H = goc.H = 20.0
    assert moi.y_cua(pool, res) == goc.y_cua(pool, res) == 0.0
    moi.H = goc.H = 168.0
    moi.w_min = goc.w_min = 5
    assert moi.y_cua(pool, res) == goc.y_cua(pool, res) == 0.0


@pytest.mark.parametrize("loai", ["float", "int"])
def test_Y_cong_dung_thu_tu_va_phep_cong_cua_sum(loai):
    pool = be_ngau_nhien(loai, None)
    pool.t = 1000
    pool.mint("attacker:0", pool.tick, pool.tick + 1, 1e16)
    for _ in range(8):
        pool.mint("attacker:1", pool.tick, pool.tick + 1, 1.0)
    moi, goc = PWR(), PWRGoc()
    res = pool.quote_swap(zero_for_one=False, amount_in=50.0)
    assert moi.y_cua(pool, res) == goc.y_cua(pool, res)
    assert moi.y_cua_chu(pool, res, "attacker:1") == goc.y_cua_chu(pool, res, "attacker:1")
    assert moi.ty_le_bien(pool, res) == goc.ty_le_bien(pool, res)


def test_hai_be_khac_nhau_khong_dung_chung_bo_nho_dem():
    a, b = be_ngau_nhien("int", None), be_ngau_nhien("int", None)
    moi, goc = PWR(), PWRGoc()
    a.mint("attacker:0", a.tick, a.tick + 1, 9e7)
    ra = a.quote_swap(zero_for_one=False, amount_in=50.0)
    rb = b.quote_swap(zero_for_one=False, amount_in=50.0)
    assert moi.y_cua(a, ra) == goc.y_cua(a, ra) > 0
    assert moi.y_cua(b, rb) == goc.y_cua(b, rb) == 0.0
    assert moi.y_cua(a, ra) == goc.y_cua(a, ra)


def test_pool_deepcopy_khong_dung_bo_nho_dem_cua_goc():
    import copy
    pool = be_ngau_nhien("int", None)
    pool.mint("attacker:0", pool.tick, pool.tick + 1, 9e7)
    moi, goc = PWR(), PWRGoc()
    res = pool.quote_swap(zero_for_one=False, amount_in=50.0)
    assert moi.y_cua(pool, res) > 0
    bao = copy.deepcopy(pool)
    for st in list(bao._positions.values()):
        if st.pos.owner == "attacker:0":
            bao.burn(st.pos.id)
    res2 = bao.quote_swap(zero_for_one=False, amount_in=50.0)
    assert moi.y_cua(bao, res2) == goc.y_cua(bao, res2) == 0.0


def _lot_goc(pool):
    return [st for st in pool._positions.values() if st.pos.liquidity > 0]


def _phu_goc(st, tick):
    return st.pos.tick_lower <= tick < st.pos.tick_upper


def r_goc(pld, pool, tick):
    tre = gia = 0.0
    for st in _lot_goc(pool):
        if _phu_goc(st, tick):
            if pool.t - st.t_mint < pld.H:
                tre += st.pos.liquidity
            else:
                gia += st.pos.liquidity
    if gia > 0:
        return tre / gia
    return math.inf if tre > 0 else 0.0


def q_goc(pld, pool, tick):
    lots = _lot_goc(pool)
    tuoi = pool.t - min(st.t_mint for st in pool._positions.values())
    if tuoi >= pld.H_D:
        cu = [st for st in lots if pool.t - st.t_mint >= pld.H_D]
    else:
        t_tao = min(st.t_mint for st in pool._positions.values())
        cu = [st for st in lots if st.t_mint < t_tao + pld.gio_dau]
    nua = pld.N // 2
    ticks = np.arange(tick - nua, tick + nua + 1)
    sau = np.zeros(len(ticks))
    for st in cu:
        sau += st.pos.liquidity * ((st.pos.tick_lower <= ticks) & (ticks < st.pos.tick_upper))
    trung_vi = float(np.median(sau))
    L = sum(st.pos.liquidity for st in lots if _phu_goc(st, tick))
    if trung_vi > 0:
        return L / trung_vi
    return math.inf if L > 0 else 0.0


def danh_gia_mint_goc(pld, pool, tick_lower, tick_upper, token0, cum=None):
    tuoi = pld.tuoi_be(pool)
    io = pld.iota(pool, token0, cum) if token0 > 0 else 0.0
    return [j for j in range(tick_lower, tick_upper)
            if pld.bao_dong(r_goc(pld, pool, j), q_goc(pld, pool, j), io, tuoi)]


PLD_THAM_SO = [dict(), dict(H=5, m=1.5, D=3.0, H_D=100, N=21, d=0.2, gio_dau=10), dict(H=40, m=0.5, D=1e9, H_D=400, N=1),
               dict(H=168, m=1e9, D=2.0, H_D=60, N=51, gio_dau=24)]


@pytest.mark.parametrize("loai", ["float", "int"])
@pytest.mark.parametrize("tham_so", PLD_THAM_SO)
@pytest.mark.parametrize("tre", [False, True])
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_pld_danh_gia_mint_nhanh_trung_bit(loai, tham_so, tre, seed):
    rng = random.Random(31 * seed + 5 + 1000 * tre)
    pool = be_ngau_nhien(loai, rng)
    if tre:
        pool.t = 0
    pld = PLD(**tham_so)
    pid_con = []
    for _ in range(14):
        for _ in range(rng.randint(1, 4)):
            if tre:
                pool.t = rng.randint(0, 60)
            buoc_ngau_nhien(pool, rng, pid_con)
        lo = pool.tick + rng.randint(-60, 20)
        hi = lo + rng.choice([0, 1, 2, 7, 33, 150])
        for token0, cum in ((0.0, None), (1e12, {"attacker:0"}), (3e3, {"attacker:0", "theo:3"}), (1e12, None)):
            assert pld.danh_gia_mint(pool, lo, hi, token0, cum) == danh_gia_mint_goc(pld, pool, lo, hi, token0, cum)


@pytest.mark.parametrize("loai", ["float", "int"])
@pytest.mark.parametrize("tham_so", PLD_THAM_SO)
@pytest.mark.parametrize("seed", [0, 1])
def test_pld_q_theo_doan_trung_bit_tung_tick(loai, tham_so, seed):
    rng = random.Random(9 * seed + 2)
    pool = be_ngau_nhien(loai, rng)
    pld = PLD(**tham_so)
    pid_con = []
    for _ in range(10):
        for _ in range(rng.randint(1, 4)):
            buoc_ngau_nhien(pool, rng, pid_con)
        lo = pool.tick - 30
        hi = lo + 80
        doan = []
        for j in range(lo, hi):
            L = sum(st.pos.liquidity for st in _lot_goc(pool) if _phu_goc(st, j))
            doan.append((j, j + 1, 0.0, L))
        co_q = pld._q_theo_doan(pool, doan, lo, hi)
        for j in range(lo, hi):
            assert co_q[j][0] == q_goc(pld, pool, j)


@pytest.mark.parametrize("loai", ["float", "int"])
def test_pld_danh_gia_mint_tuoi_be_qua_cac_moc(loai):
    pool = be_ngau_nhien(loai, None)
    pld = PLD(H=5, m=1.5, D=3.0, H_D=100, N=21, gio_dau=10)
    pool.mint("attacker:0", pool.tick - 3, pool.tick + 3, 4e6)
    pool.mint("lp:2", pool.tick, pool.tick + 1, 8e6)
    for t in (300, 305, 309, 310, 311, 399, 400, 401, 800):
        pool.t = t
        assert (pld.danh_gia_mint(pool, pool.tick - 8, pool.tick + 8, 1e12, {"attacker:0"})
                == danh_gia_mint_goc(pld, pool, pool.tick - 8, pool.tick + 8, 1e12, {"attacker:0"}))


@pytest.mark.parametrize("loai", ["float", "int"])
def test_pld_nhanh_q_chi_tinh_tu_tuoi_be_bang_gio_dau(loai):
    pld = PLD(H=5, m=1e9, D=2.0, H_D=1000, N=21, gio_dau=24)
    ket = []
    for t in (23, 24, 25):
        p2 = (Pool if loai == "float" else PoolInt)(FEE, Z0)
        p2.t = 0
        p2.mint("bg:1", -3000, 3000, 2e6)
        p2.t = t
        p2.mint("lp:2", p2.tick, p2.tick + 1, 5e7)
        moi = pld.danh_gia_mint(p2, p2.tick - 2, p2.tick + 3, 0.0, None)
        assert moi == danh_gia_mint_goc(pld, p2, p2.tick - 2, p2.tick + 3, 0.0, None)
        ket.append(len(moi))
    assert ket == [0, 1, 1]


def be_pwrd(loai, han_co, ton_kho=None):
    pool = be_ngau_nhien(loai, None)
    d = PWRD(PLD(), ton_kho=ton_kho or (lambda o: 5e9 if o.startswith("attacker") else 0.0), han_co=han_co, san_co=0)
    pool.sau_mint = lambda pid, o, lo, hi: d.sau_mint(pool, pid, o, lo, hi)
    return pool, d


@pytest.mark.parametrize("loai", ["float", "int"])
@pytest.mark.parametrize("han_co", [None, 24, 5])
@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_pwrd_nhanh_trung_bit_he_so_va_co(loai, han_co, seed):
    rng = random.Random(77 * seed + 1)
    pool, d = be_pwrd(loai, han_co)
    pid_con = []
    for _ in range(40):
        buoc_ngau_nhien(pool, rng, pid_con)
        for tick in range(pool.tick - 20, pool.tick + 21):
            assert d.bi_gan_co(pool, tick) == bi_gan_co_goc(d, pool, tick)
        for _ in range(8):
            lo = pool.tick + rng.randint(-25, 25)
            hi = lo + rng.choice([1, 2, 5, 12, 40])
            assert d.he_so_cong_bo(pool, lo, hi) == he_so_goc(d, pool, lo, hi)


@pytest.mark.parametrize("han_co", [None, 24])
def test_pwrd_co_het_han_va_tuong_rut_giua_chung(han_co):
    pool, d = be_pwrd("int", han_co)
    pool.t = 1000
    pid, _, _ = pool.mint("attacker:0", 0, 1, 9e7)
    ket = []
    for t in (1000, 1010, 1023, 1024, 1025, 1500):
        pool.t = t
        ket.append((d.he_so_cong_bo(pool, 0, 1), he_so_goc(d, pool, 0, 1)))
    assert all(a == b for a, b in ket)
    pool.burn(pid, pool._positions[pid].pos.liquidity / 2)
    assert d.he_so_cong_bo(pool, 0, 1) == he_so_goc(d, pool, 0, 1)
    pool.burn(pid)
    assert d.he_so_cong_bo(pool, 0, 1) == he_so_goc(d, pool, 0, 1)


def test_chay_nhe_meta_khong_sao_chep_pwr_ghi_va_giu_so_lieu():
    import copy

    import scenarios.quet_gd2 as g
    from scenarios.batch import cau_hinh_bien_the
    from scenarios.quet_vu_that import chay_nhe_meta
    cfg = dict(cau_hinh_bien_the({"id": "NHE", "k": 0.6, "sigma": 0.04, "L_A": 300000}, "f001"),
               defense={"name": "pwrd", "H": 168, "w_min": 10, "delta": 1.0}, victim_type="adaptive")
    with chay_nhe_meta():
        df = g.run_frame(cfg, 0)
    m = df.attrs["meta"]
    assert m["pwr_ghi"] and any(m["pwr_ghi"].values())
    loc = df[df.kind == "swap"]
    assert loc.attrs["meta"]["pwr_ghi"] is m["pwr_ghi"]
    assert copy.deepcopy(m["pwr_ghi"]) is m["pwr_ghi"]
    assert loc.attrs["meta"]["pld_bao_dong"] is m["pld_bao_dong"]


VANG = Path(__file__).with_name("pwr_vang.json")


def _chuan(r):
    return json.loads(json.dumps({k: (None if isinstance(x, float) and math.isnan(x) else x) for k, x in r.items()},
                                  default=repr))


def _nguon(nguon):
    from types import SimpleNamespace

    import scenarios.quet_vu_that as v
    if nguon.startswith("TH"):
        tong_hop = {"TH1": dict(k=0.5, sap_400=-0.3, gio_tuong=30.0, farm_24h=0.002, min_=True, nen=(5e-4, 5e-4)),
                    "TH2": dict(k=0.8, sap_400=-0.5, gio_tuong=50.0, farm_24h=0.004, min_=False, nen=(5e-4, 5e-4)),
                    "TH3": dict(k=0.3, sap_400=-0.2, gio_tuong=26.0, farm_24h=0.0015, min_=True, nen=(2e-4, 8e-4))}[nguon]
        xa, kia = tong_hop.pop("nen")
        min_ = tong_hop.pop("min_")
        r = SimpleNamespace(vu_id="VU_" + nguon, **tong_hop)
        nen = dict(mep=[0, 10, 100, 887272], nen_xa=[xa, xa, 1e-5], nen_kia=[kia, kia, 1e-5])
        c = v.cau_hinh_vu(r, nen, min_=min_)
        c["ghi_chu"] = ""
        return c, {}
    loai, i = nguon.split("_")
    vu = v.danh_sach_vu(0.99, loai == "phut", tham_so="swap")[int(i)]
    return vu, {"dong_sau_sap": v.dong_cua_vu(vu["id"])}


def _chay_vang(khoa):
    import scenarios.quet_gd2 as g
    import scenarios.quet_vu_that as v
    nguon = khoa.rsplit("_", 2)[0]
    _, bp, vt = khoa.rsplit("_", 2)
    vu, them = _nguon(nguon)
    cfg = {"engine": "int_nhanh", **v.DAT_THEO_LU, **v.CFG_PWR, **them}
    bang = {**v.BP_VU_PWR, "pwrd1d": dict(v.BP_VU_PWR["pwrd1d"], san_co=0)}
    with v.chay_nhe_meta():
        return g.dong_ket_qua(vu, bp, vt, 0, None, bang, "f001", cfg_them=cfg, cot_them=None)


VANG_KHOA = sorted(json.loads(VANG.read_text(encoding="utf-8")))


@pytest.mark.parametrize("khoa", VANG_KHOA)
def test_dong_ket_qua_trung_bit_voi_repo_goc(khoa):
    """Các ca PWR cho lệch tương đối 1e-10: từ 24/12 trần Q đếm khối lượng giao dịch thay vì phần được ghi, nên nhịp cuối cửa sổ
    làm tròn khác ở chữ số cuối. Ca không có PWR vẫn phải trùng từng bit."""
    vang = json.loads(VANG.read_text(encoding="utf-8"))[khoa]
    moi = _chuan(_chay_vang(khoa))
    if "_pwr" not in khoa:
        assert moi == vang
        return
    assert moi.keys() == vang.keys()
    lech = {c: (moi[c], x) for c, x in vang.items() if moi[c] != x and not (
        isinstance(x, float) and isinstance(moi[c], float) and math.isclose(moi[c], x, rel_tol=1e-10, abs_tol=1e-12))}
    assert not lech

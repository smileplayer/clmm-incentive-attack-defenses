"""LPBot (bot tạo lập thị trường giữ dưới một giờ) và khóa cấu hình `lp_bot` của scenarios/run.py.

Bot đặt thanh khoản hẹp quanh giá ngay trước vòng farmer và rút ngay trước khi kẻ tấn công hành động, nên nạn nhân thấy nó
khi tính Lemma 4, còn dòng `step` cuối giờ thì không. Tắt bot (vắng mặt, None, L = 0) thì log không đổi một dòng nào.
"""
import importlib
import math

import pandas as pd
import pytest

from agents.base import tick_chua_gia
from engine import Pool, sqrt_price_at_tick
from scenarios.batch import cau_hinh_bien_the, to_hop_rq1
from scenarios.run import run_frame

Z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
VU = {v["id"]: v for v in to_hop_rq1()}
BT = "f001_sau045_that"
META_MOI = ("lp_bot_kq", "pwr_giu_bot", "pld_bao_dong_bot")
PWR = {"name": "pwr", "H": 168, "w_min": 10, "delta": 1.0}
PWRD = {"name": "pwrd", "H": 168, "w_min": 10, "delta": 1.0}


def lp():
    return importlib.import_module("agents.lp_bot")


def cau(r=None, w=4, **them) -> dict:
    """Kịch bản L27_00; r khác None thì bật bot với L = r·L_A."""
    c = dict(cau_hinh_bien_the(VU["L27_00"], BT), victim_type="adaptive", arb_truoc_nn=True, bg_tuoi_dau=720)
    if r is not None:
        c["lp_bot"] = {"L": r * c["L_A"], "w": w}
    c.update(them)
    return c


@pytest.fixture(scope="module")
def chay():
    nho = {}

    def f(cfg, seed=0):
        ma = (repr(sorted(cfg.items())), seed)
        if ma not in nho:
            nho[ma] = run_frame(cfg, seed)
        return nho[ma]
    return f


def be() -> Pool:
    p = Pool(0.0001, Z0)
    p.mint("bg:1", -200, 200, 1e6)
    return p


def vi_the_bot(p):
    return p.positions("lpbot:0")


def test_ten_chu():
    m = lp()
    assert m.CHU_BOT == "lpbot:0" and m.LPBot.owner == "lpbot:0"
    assert m.LPBot(1e6, 4).owner == "lpbot:0"


@pytest.mark.parametrize("L,w", [(0.0, 4), (-1.0, 4), (math.inf, 4), (math.nan, 4), (1e6, 0), (1e6, -1), (1e6, 1.5),
                                 (1e6, True), (1e6, "4")])
def test_tham_so_sai(L, w):
    m = lp()
    with pytest.raises(ValueError):
        m.LPBot(L, w)


@pytest.mark.parametrize("w", [1, 4, 20])
def test_khoang_dat_chua_tick_gia_va_rong_dung_w(w):
    p = be()
    b = lp().LPBot(5e5, w)
    b.dat(p)
    (v,) = vi_the_bot(p)
    assert v.liquidity == pytest.approx(5e5)
    assert v.tick_upper - v.tick_lower == w
    assert v.tick_lower <= tick_chua_gia(p) < v.tick_upper
    assert b.n_dat == 1


def test_dat_hai_lan_chi_con_mot_vi_the_o_quanh_gia_moi():
    p = be()
    b = lp().LPBot(5e5, 4)
    b.dat(p)
    cu = vi_the_bot(p)[0]
    p.swap("farmer:0", zero_for_one=False, amount_in=5000.0)
    assert not cu.tick_lower <= tick_chua_gia(p) < cu.tick_upper
    b.dat(p)
    (v,) = vi_the_bot(p)
    assert v.tick_lower <= tick_chua_gia(p) < v.tick_upper
    assert v.liquidity == pytest.approx(5e5)
    assert b.n_dat == 2
    assert b.tom_tat() == {"L": 5e5, "w": 4, "n_dat": 2}


def test_rut_burn_het_va_thu_phi():
    p = be()
    b = lp().LPBot(5e5, 20)
    b.dat(p)
    pid = vi_the_bot(p)[0].id
    p.swap("farmer:0", zero_for_one=False, amount_in=100.0)
    b.rut(p)
    assert vi_the_bot(p) == []
    assert p.fees_owed(pid) == pytest.approx((0.0, 0.0), abs=1e-9)
    cua_bot = [r for r in p.log.rows if r["owner"] == "lpbot:0"]
    assert sum(r["fee1"] for r in cua_bot if r["kind"] == "collect") > 0


def test_rut_khi_khong_co_gi():
    p = be()
    b = lp().LPBot(5e5, 4)
    n = len(p.log.rows)
    b.rut(p)
    assert len(p.log.rows) == n
    b.dat(p)
    b.rut(p)
    n = len(p.log.rows)
    b.rut(p)
    assert len(p.log.rows) == n and b.n_dat == 1


def test_tao_bot():
    m = lp()
    assert m.tao_bot(None) is None
    assert m.tao_bot({"L": 0, "w": 4}) is None
    assert m.tao_bot({"L": 0.0, "w": 4}) is None
    b = m.tao_bot({"L": 1e6, "w": 4})
    assert isinstance(b, m.LPBot) and b.tom_tat() == {"L": 1e6, "w": 4, "n_dat": 0}


@pytest.mark.parametrize("cfg_bot", [{"L": 1e6}, {"w": 4}, {}, {"L": 1e6, "w": 4, "x": 1}, {"L": -1.0, "w": 4},
                                     {"L": 1e6, "w": 0}])
def test_tao_bot_sai(cfg_bot):
    m = lp()
    with pytest.raises(ValueError):
        m.tao_bot(cfg_bot)


@pytest.mark.parametrize("cfg_bot", [{"L": 1e6}, {"L": -1.0, "w": 4}])
def test_run_cau_hinh_bot_sai(cfg_bot):
    lp()
    with pytest.raises(ValueError):
        run_frame(cau(lp_bot=cfg_bot), 0)


@pytest.mark.parametrize("phong_thu", [None, PWR], ids=["khong", "pwr"])
def test_tat_bot_log_trung_tung_dong(chay, phong_thu):
    lp()
    them = {} if phong_thu is None else {"defense": phong_thu}
    a = chay(cau(**them))
    for tat in (None, {"L": 0, "w": 4}):
        b = chay(cau(lp_bot=tat, **them))
        pd.testing.assert_frame_equal(a, b)
        assert not set(META_MOI) & set(b.attrs["meta"])
    assert not set(META_MOI) & set(a.attrs["meta"])
    assert not (a.owner == "lpbot:0").any()


@pytest.mark.parametrize("victim", ["adaptive", "omniscient"])
@pytest.mark.parametrize("khong_att", [False, True])
def test_moi_gio_dat_truoc_farmer_rut_truoc_ke_tan_cong(chay, victim, khong_att):
    lp()
    cfg = cau(0.1, victim_type=victim, khong_ke_tan_cong=khong_att)
    df = chay(cfg).reset_index(drop=True)
    b = df[df.owner == "lpbot:0"]
    mint, burn = b[b.kind == "mint"], b[b.kind == "burn"]
    so_mint = mint.groupby("t").size()
    assert so_mint.index.tolist() == list(range(cfg["steps"])) and set(so_mint) <= {1, 2}
    assert burn.groupby("t").size().equals(so_mint)
    assert b[b.kind.isin(["mint", "burn"])].kind.tolist() == ["mint", "burn"] * len(mint)
    assert (mint.liquidity / cfg["lp_bot"]["L"]).tolist() == pytest.approx([1.0] * len(mint))
    assert (burn.liquidity / cfg["lp_bot"]["L"]).tolist() == pytest.approx([1.0] * len(burn))
    assert set((mint.tick_upper - mint.tick_lower).astype(int)) == {4}
    seq_mint, seq_burn = mint.groupby("t").seq.min().to_dict(), burn.groupby("t").seq.max().to_dict()
    for t in so_mint[so_mint == 2].index:
        dau, sau = mint[mint.t == t].seq
        assert ((df.role == "arb") & (df.kind == "swap") & (df.t == t) & (df.seq > dau) & (df.seq < sau)).any()
    farmer = df[(df.role == "farmer") & (df.kind == "swap")].groupby("t").seq.min()
    assert len(farmer) > 0 and all(seq_mint[t] < s for t, s in farmer.items())
    nn = df[(df.role == "victim") & (df.kind == "mint")]
    assert len(nn) > 0
    assert all(seq_mint[t] < s < seq_burn[t] for t, s in zip(nn.t, nn.seq))
    att = df[df.role == "attacker"].groupby("t").seq.min()
    assert (len(att) == 0) == khong_att
    assert all(seq_burn[t] < s for t, s in att.items())
    m = chay(cfg).attrs["meta"]
    assert m["lp_bot_kq"] == {"L": cfg["lp_bot"]["L"], "w": 4, "n_dat": len(mint)}


def thanh_khoan_tu_log(df, i: int, tick: int, bo: str | None = None) -> float:
    """Thanh khoản phủ `tick` ngay trước dòng i của log, cộng từ các dòng mint và burn (bỏ chủ `bo`)."""
    x = df.iloc[:i]
    x = x[x.kind.isin(["mint", "burn"]) & (x.owner != (bo or ""))]
    x = x[(x.tick_lower <= tick) & (x.tick_upper > tick)]
    return float(x[x.kind == "mint"].liquidity.sum() - x[x.kind == "burn"].liquidity.sum())


def test_dong_step_khong_chua_L_cua_bot(chay):
    lp()
    df = chay(cau(1.0)).reset_index(drop=True)
    buoc = df.index[df.kind == "step"]
    for i in buoc[::7]:
        tick = int(df.tick_after[i])
        assert df.liquidity_active_after[i] == pytest.approx(thanh_khoan_tu_log(df, i, tick, bo="lpbot:0"), rel=1e-9)
        assert thanh_khoan_tu_log(df, i, tick) == pytest.approx(thanh_khoan_tu_log(df, i, tick, bo="lpbot:0"), rel=1e-9)
    assert (df.owner == "lpbot:0").any()


def test_nan_nhan_toan_tri_tinh_ca_L_cua_bot(chay):
    lp()
    cfg = cau(0.1, victim_type="omniscient")
    df = chay(cfg).reset_index(drop=True)
    i = df.index[(df.role == "victim") & (df.kind == "mint")][0]
    tick = int(df.tick_lower[i])
    L_khac = thanh_khoan_tu_log(df, i, tick)
    L_bot = cfg["lp_bot"]["L"]
    assert L_khac - thanh_khoan_tu_log(df, i, tick, bo="lpbot:0") == pytest.approx(L_bot, rel=1e-6)
    f, V, c = cfg["fee"], cfg["n_farmers"] * cfg["Q"], cfg["c_V"]
    assert df.liquidity[i] == pytest.approx(math.sqrt(f * V * L_khac / c) - L_khac, rel=1e-6)
    L = cfg["L_A"] + L_bot
    mong = max(0.0, math.sqrt(f * V * L / c) - L)
    assert mong > 0 and df.liquidity[i] == pytest.approx(mong, rel=2e-2)


def test_nan_nhan_khong_nap_khi_bot_qua_day(chay):
    """k = 0,64: L_V > 0 chỉ khi r < 1/k − 1 = 0,5625."""
    lp()
    df = chay(cau(1.0, victim_type="omniscient"))
    nn = df[(df.role == "victim") & (df.kind == "mint")]
    assert nn[nn.t < df.attrs["meta"]["t_rut"]].liquidity.sum() < 0.01 * cau()["L_A"]


def mua_truoc_tuong(df) -> float:
    t_m = df.attrs["meta"]["t_m"]
    x = df[(df.role == "farmer") & (df.kind == "swap") & (df.t >= 24) & (df.t < t_m)]
    return float(x.amount1.clip(lower=0).sum()) / (t_m - 24)


def test_farmer_mua_nhieu_hon_truoc_tuong_khi_co_bot(chay):
    lp()
    assert mua_truoc_tuong(chay(cau(0.1))) > 1.2 * mua_truoc_tuong(chay(cau()))


def test_bot_cung_wall_an_theo_bao_loi():
    lp()
    theo = {"n": 3, "ty_le_L": 0.1, "tre_vao": 5, "giu": 20}
    with pytest.raises(ValueError):
        run_frame(cau(0.1, wall_an_theo=theo), 0)


def test_bot_cung_san_ngoai_bao_loi():
    lp()
    with pytest.raises(ValueError):
        run_frame(cau(0.1, arb_truoc_nn=False, san_ngoai={"do_sau": 1e9}), 0)


def test_bot_tat_thi_wall_an_theo_van_chay(chay):
    lp()
    theo = {"n": 3, "ty_le_L": 0.1, "tre_vao": 5, "giu": 20}
    df = chay(cau(wall_an_theo=theo, lp_bot={"L": 0, "w": 4}))
    assert "wall_an_theo_kq" in df.attrs["meta"]


def giu_tong(m) -> float:
    return m["pwr_giu_lai"]["tong"]


def test_meta_khong_pwr(chay):
    lp()
    m = chay(cau(0.1)).attrs["meta"]
    assert m["pwr_giu_bot"] is None and m["pld_bao_dong_bot"] is None


@pytest.mark.parametrize("them", [{"defense": PWR}, {"pwr_bong": True}], ids=["pwr", "pwr_bong"])
def test_pwr_giu_phan_do_lot_cua_bot(chay, them):
    lp()
    m = chay(cau(0.1, **them)).attrs["meta"]
    assert 0 < m["pwr_giu_bot"] <= giu_tong(m) * (1 + 1e-9)
    assert m["pld_bao_dong_bot"] is None


def test_pwrd_dem_bao_dong_cua_bot(chay):
    lp()
    m = chay(cau(1.0, defense=PWRD)).attrs["meta"]
    n = sum(1 for _, _, chu, _ in m["pld_bao_dong"] if chu == "lpbot:0")
    assert n > 0 and m["pld_bao_dong_bot"] == n
    assert 0 < m["pwr_giu_bot"] <= giu_tong(m) * (1 + 1e-9)


def test_tran_dong_tinh_ca_thanh_khoan_cua_bot(chay):
    """Oracle của trần động lấy mẫu L đang hoạt động trong giờ, lúc bot đang đặt. Bot = L_A: tường đủ cỡ mới gấp 2 lần nền
    nên không báo; không có bot thì báo ngay ở lần nạp đầu."""
    lp()
    dyn = {"name": "dyncap", "ty_le": 0.25, "m": 3.0, "N": 24, "H": 24}
    khong_bot = chay(cau(defense=dyn)).attrs["meta"]
    bot01 = chay(cau(0.1, defense=dyn)).attrs["meta"]
    bot1 = chay(cau(1.0, defense=dyn)).attrs["meta"]
    assert khong_bot["dyncap_t_bao_dau"] == 48 and bot01["dyncap_t_bao_dau"] == 48
    assert bot1["dyncap_t_bao_dau"] is None and bot1["dyncap_so_buoc"] == 0

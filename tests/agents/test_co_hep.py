"""Cờ mới của PWR+D: phần thanh khoản hẹp của ví khác tại tick LP sắp nạp ≥ 75% thì cảnh báo, tính tức thời, không xét tuổi."""
import pytest

from agents.do_rong import von_tren_L
from agents.evasion import cau_hinh_ne_ghep
from defenses.co_hep import CoHep, DemHoi
from engine import Pool, sqrt_price_at_tick
from scenarios import quet_gd2 as q
from scenarios import quet_tn_that as tn
from scenarios.run import run_frame

FEE, Z0, BT = 0.0001, sqrt_price_at_tick(0) * 1.0001 ** 0.25, "f001_sau045_that_s5"
CO = {"arb_truoc_nn": True, "farmer_hai_chieu": True, "gia_ngoai_luc_xa": True}
MOI = q.BIEN_PHAP_CO_HEP


def be(*lot) -> Pool:
    pool = Pool(FEE, Z0)
    for chu, lo, hi, L in lot:
        pool.mint(chu, lo, hi, float(L))
    return pool


def co(pool, W=10, lo=0, hi=1, chu="victim:0") -> bool:
    return CoHep(W).he_so_cong_bo(pool, lo, hi, chu) == 4.0


# --- luật cờ ---
@pytest.mark.parametrize("tuong,bat", [(300, True), (290, False)])
def test_vi_du_cua_dac_ta(tuong, bat):
    assert co(be(("lp:rong", -500, 500, 100), ("attacker:0", 0, 1, tuong))) is bat


def test_khong_xet_tuoi():
    pool = be(("lp:rong", -500, 500, 100), ("attacker:0", 0, 1, 300))
    pool.t = 5000
    assert co(pool)


def test_bo_lot_cua_chinh_vi_nhung_tinh_vi_khac():
    pool = be(("lp:rong", -500, 500, 100), ("victim:0", 0, 1, 900))
    assert not co(pool, chu="victim:0")
    assert co(pool, chu="victim:1")


def test_tick_khong_co_ai_khac_thi_tat():
    assert not co(be(("victim:0", 0, 1, 900)))


@pytest.mark.parametrize("W", [10, 30, 100, 300])
def test_nguong_do_rong(W):
    assert co(be(("a", 0, W - 1, 1)), W) and not co(be(("a", 0, W, 1)), W)


def test_rut_tuong_xong_thi_tat_ngay():
    pool = be(("lp:rong", -500, 500, 100))
    pid = pool.mint("attacker:0", 0, 1, 300.0)[0]
    assert co(pool)
    pool.burn(pid)
    assert not co(pool)


def test_khoang_khong_chua_gia_thi_xet_mep_gan_gia():
    pool = be(("a", 5, 6, 1), ("b", 5, 500, 1000), ("c", 9, 10, 9000), ("d", -4, -3, 1), ("e", -500, -3, 1000), ("f", -8, -7, 9000))
    assert not co(pool, lo=5, hi=10) and co(pool, lo=9, hi=10)
    assert not co(pool, lo=-8, hi=-3) and co(pool, lo=-8, hi=-7)


@pytest.mark.parametrize("W", [10, 300])
def test_nen_luon_rong(W):
    assert not co(be(("bg:3", 0, 1, 1000)), W)
    assert not co(be(("bg:3", 0, 1, 1000), ("attacker:0", 0, 1, 2999)), W)
    assert co(be(("bg:3", 0, 1, 1000), ("attacker:0", 0, 1, 3000)), W)


def test_tu_defense():
    d = {"name": "pwr", "co_hep": {"W": 30, "theta": 0.6, "he_so": 2}}
    c = CoHep.tu_defense(d)
    assert (c.W, c.theta, c.he_so) == (30, 0.6, 2.0)
    assert CoHep.tu_defense(None) is None and CoHep.tu_defense({"name": "pwr"}) is None
    for sai in ({"name": "cap", "co_hep": {"W": 10}}, {"name": "pwr", "co_hep": {"w": 10}}, {"name": "pwr", "co_hep": {"W": 1}},
                {"name": "pwr", "co_hep": {"W": 10, "theta": 0}}, {"name": "pwr", "co_hep": {"W": 10}, "canh_bao": 4.0}):
        with pytest.raises(ValueError):
            CoHep.tu_defense(sai)


def test_bo_dem():
    pool = be(("lp:rong", -500, 500, 100), ("attacker:0", 0, 1, 300))
    d = DemHoi(thay_san=False)
    d.ghi(pool, 0, 1, "victim:0", 1.0)
    d.ghi(pool, 0, 1, "victim:0", 4.0)
    assert (d.hoi, d.thay, d.ngam) == (2, 1, 2)
    d = DemHoi(thay_san=True)
    d.ghi(pool, 0, 1, "victim:0", 1.0)
    assert (d.hoi, d.thay) == (1, 1)


# --- gắn vào lượt mô phỏng ---
VU = {v[0]["id"]: v for v in q.danh_sach_viec("F_pwr", 1, bien_the=BT) if v[1] == "pwr" and v[2] == "adaptive" and v[0]["_m_LA"] == 0.25}
BANG = {**q.BIEN_PHAP_TDSC, **MOI}


def luot(sid, bp, m=0.25, seed=5, **cfg) -> dict:
    vu, *_, ex = VU[sid]
    return q.dong_ket_qua(dict(vu, _m_LA=m), bp, "adaptive", seed, None, BANG, BT, {**ex["cfg"], **CO, **cfg}, ex["cot"])


def delta(r):
    return r["dc_excess"] + r["dc_farm_pnl"]


BA = ["L27_01", "L27_14", "LOG_2"]


@pytest.mark.parametrize("sid", BA)
def test_tuong_mot_tick_thi_trung_pwrd_cu_va_canh_bao_luon_hien(sid):
    cu, moi, luon = (luot(sid, b, **({} if b == "pwrd" else {"dem_hoi": True})) for b in ("pwrd", "pwrc10", "pwr_luon"))
    assert moi["n_hoi"] == moi["n_thay"] == moi["n_ngam"] > 0
    assert luon["n_hoi"] == luon["n_thay"] == luon["n_ngam"] > 0
    assert delta(moi) == pytest.approx(delta(cu), abs=1e-6) and delta(luon) == pytest.approx(delta(cu), abs=1e-6)


@pytest.mark.parametrize("sid", BA)
def test_khong_co_tuong_thi_khong_thay_co(sid):
    r = luot(sid, "pwrc300", dem_hoi=True, khong_ke_tan_cong=True)
    assert r["n_hoi"] > 0 and r["n_thay"] == r["n_ngam"] == 0


def test_bo_dem_khong_doi_ket_qua_va_dem_ca_khi_khong_co_co():
    a, b = luot("L27_01", "pwr"), luot("L27_01", "pwr", dem_hoi=True)
    assert b["n_hoi"] > 0 and b["n_thay"] == 0 and b["n_ngam"] == b["n_hoi"]
    assert not {"n_hoi", "n_thay", "n_ngam"} & set(a)
    assert {k: repr(v) for k, v in a.items()} == {k: repr(b[k]) for k in a}


def test_vi_khong_nghe_thi_khong_thay_co():
    r = luot("L27_01", "pwrc10", dem_hoi=True, nghe_canh_bao={"p": 0.0})
    assert r["n_hoi"] == r["n_thay"] == 0
    assert delta(r) == pytest.approx(delta(luot("L27_01", "pwr")), abs=1e-6)


# --- tường độn ---
def cfg_goc(m=0.25, **them):
    vu, *_, ex = VU["L27_01"]
    c = q.cau_hinh_bien_the({k: v for k, v in vu.items() if k != "_m_LA"}, BT)
    c.update(ex["cfg"], **CO, defense=BANG["pwr"], victim_type="adaptive", attacker_farm_share=0.0, **them)
    c["L_A"] *= m
    return c


def test_chi_co_don_van_doi_cau_hinh_va_sai_thi_bao():
    goc = cfg_goc()
    c = cau_hinh_ne_ghep(goc, don=30)
    assert c["ne"]["don"] == 30 and c["wall_schedule"] == [[int(t), float(r)] for t, r in goc["wall_schedule"]]
    assert "ne" not in cau_hinh_ne_ghep(goc)
    for sai in (dict(don=1), dict(don=30, w=10), dict(don=30, bac_thang=2)):
        with pytest.raises(ValueError):
            cau_hinh_ne_ghep(goc, **sai)


@pytest.mark.parametrize("W", [10, 300])
def test_don_74_26_dung_von_va_tinh_ca_phan_don_vao_tuong(W):
    df = run_frame(cau_hinh_ne_ghep(cfg_goc(), don=W, tuoi=192), 5)
    m, L_A = df.attrs["meta"], cfg_goc()["L_A"]
    nap = df[(df.kind == "mint") & (df.owner == "attacker:0")]
    rong = nap.tick_upper - nap.tick_lower
    assert set(rong) == {1, W} and nap.tick_lower.nunique() == 1
    assert nap[rong == 1].liquidity.sum() == pytest.approx(0.74 * L_A, rel=1e-6)
    assert nap[rong == W].liquidity.sum() == pytest.approx(0.26 * L_A, rel=1e-6)
    C1, CW = (von_tren_L(Z0, 0, w) for w in (1, W))
    assert m["attacker_von_tuong"] == pytest.approx(L_A * (0.74 * C1 + 0.26 * CW), rel=0.01)
    lo = int(nap.tick_lower.iloc[0])
    assert tuple(m["wall_range"]) == (lo, lo + W)
    from metrics.phases import phases, wall_liquidity
    truoc_nn = wall_liquidity(df, W, wall=m["wall_range"], wt=m["wall_tick"])
    assert truoc_nn[truoc_nn.t < 200].L_wall.max() == pytest.approx(L_A, rel=1e-6)
    assert phases(df)["t_0_burn"] == m["t_rut"]


def test_don_cung_von_voi_tuong_mot_tick():
    W, C1, CW = 30, von_tren_L(Z0, 0, 1), von_tren_L(Z0, 0, 30)
    m = C1 / (0.74 * C1 + 0.26 * CW)
    assert 1 / m == pytest.approx(8.534, abs=0.001)
    mot, don = luot("L27_01", "khong", m=1.0), luot("L27_01", "khong", m=m, _ne_ghep={"don": W, "tuoi": 192})
    assert don["von_tuong"] == pytest.approx(mot["von_tuong"], rel=0.01)


# --- lưới ---
def test_bien_phap_moi_khong_lot_vao_luoi_cu():
    assert set(MOI) == {"pwrc10", "pwrc30", "pwrc100", "pwrc300", "pwr_luon"}
    assert MOI["pwrc30"] == dict(q.BIEN_PHAP_TDSC["pwr"], co_hep={"W": 30, "theta": 0.75, "he_so": 4.0})
    assert MOI["pwr_luon"] == dict(q.BIEN_PHAP_TDSC["pwr"], canh_bao=4.0)
    assert not set(MOI) & {v[1] for v in q.danh_sach_viec("F_pwr", 1, bien_the=BT)}
    assert not set(MOI) & set(tn.BP_MAC_DINH) and "pwrd1000" not in tn.BP_MAC_DINH and {"pwrc10", "pwr_luon"} <= set(tn.BP)


def test_luoi_sat_that_nhan_danh_sach_seed():
    k = tn.KIEU_MAC_DINH[0] if hasattr(tn, "KIEU_MAC_DINH") else "that_v2_2chieu_gx"
    assert {v[4] for v in tn.danh_sach_viec([k], ["pwrc10"], [0.25], [2])} == {2}
    assert {v[4] for v in tn.danh_sach_viec([k], ["pwrc10"], [0.25], 2)} == {0, 1}


def test_ngoai_nen_chi_co_lot_rong_duoi_10_tick():
    vu = tn.kich_ban()[0]
    r = tn.mot_luot(vu, "that_v2_2chieu_gx", 0.25, "pwr_luon", 2, BT, 1.0)
    assert r["n_hoi"] == r["n_thay"] > 0
    assert rong_nhat(run_frame(cfg_goc(), 5)) < 10


KIEU_B2 = [f"that_v2_2chieu_gx{a}{n}{d}" for a in ("", "_e1") for n in ("", "_nentren", "_nenduoi") for d in ("", "_nuoi400")]


def rong_nhat(df) -> int:
    nap = df[(df.kind == "mint") & ~df.owner.str.startswith("bg:")]
    return int((nap.tick_upper - nap.tick_lower).max())


@pytest.mark.parametrize("kieu", KIEU_B2)
def test_luoi_sat_that_cung_chi_co_lot_rong_duoi_10_tick(kieu):
    vu = tn.kich_ban()[KIEU_B2.index(kieu)]
    _, df = tn.luot_kem_doi_chung(dict(vu, _m_LA=0.25), "pwrc10", "adaptive", 2, bang=tn.BANG, bien_the=BT,
                                  cfg_them={**tn.cfg_kieu(vu, kieu, BT), tn.COT_C_V_GOP: 1.0, "dem_hoi": True},
                                  cot_them={"kieu_tn": kieu, tn.COT_C_V_GOP: 1.0, tn.COT_ARB_TRUOC: 1})
    m = df.attrs["meta"]
    assert rong_nhat(df) < 10 and m["n_hoi"] == m["n_thay"] == m["n_ngam"]

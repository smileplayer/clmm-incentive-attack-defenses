"""Phần A của ba phần E3 còn thiếu: chi phí vốn thêm c_K (Prop. evasion (b), Prop. visible (c)), ghép nhiều kiểu né
(`cau_hinh_ne_ghep`), và lưới `quet_gd2 --ne` theo Table 3 với cỡ tường kẻ tấn công tự chọn (`--co_tuong`)."""
import csv
import math
from collections import Counter
from pathlib import Path

import pytest

from agents.evasion import KAPPA_H, AttackerNe, cau_hinh_ne, cau_hinh_ne_ghep, ke_hoach_bac_thang
from engine import Pool, amounts_for_liquidity, sqrt_price_at_tick
from scenarios import quet_gd2
from scenarios.batch import cau_hinh_bien_the
from scenarios.quet_gd2 import BIEN_PHAP_TDSC, LOAI_VICTIM, danh_sach_viec, dong_ket_qua
from scenarios.run import run_frame

PWRD = BIEN_PHAP_TDSC["pwrd"]
MOT_LAN = [[48, 1.0]]


def goc(**k):
    return dict(cau_hinh_bien_the({"id": "NE", "k": 0.8}, "f001"), victim_type="adaptive", bg_tuoi_dau=720, **k)


@pytest.fixture(scope="module")
def chay():
    """Mỗi (cấu hình, biện pháp) chỉ mô phỏng một lần trong cả file."""
    nho = {}

    def _chay(cfg, defense=None):
        ma = repr((sorted(cfg.items(), key=lambda kv: kv[0]), defense))
        if ma not in nho:
            nho[ma] = run_frame(dict(cfg, defense=defense), seed=0)
        return nho[ma]
    return _chay


def mint_tan_cong(df):
    return df[(df.kind == "mint") & (df.owner == "attacker:0")]


def tuong_va_dem(df):
    m = mint_tan_cong(df)
    rong = m.tick_upper - m.tick_lower
    return m[rong <= 50], m[rong > 50]


def von(m):
    return float((m.amount1 + m.amount0 * m.sqrt_price_after ** 2).sum())


def test_ghep_mac_dinh_la_ban_sao_khong_co_ne():
    c0 = goc()
    c = cau_hinh_ne_ghep(c0)
    assert c == c0 and c is not c0 and "ne" not in c
    c["wall_schedule"][0][1] = 0.1
    assert c0["wall_schedule"][0][1] == 0.6
    assert "ne" not in cau_hinh_ne_ghep(c0, buoc=12)


def test_ghep_tuoi_giu_lich_dung_hai_lan():
    c0 = goc()
    c = cau_hinh_ne_ghep(c0, tuoi=72)
    assert (c["t_m"], c["t_0"], c["steps"]) == (c0["t_m"] + 72, c0["t_0"] + 72, c0["steps"] + 72)
    assert c["wall_schedule"] == [[48, 0.6], [72, 0.4]]
    assert c["ne"]["t_m"] == c["t_m"]


def test_ghep_tuoi_phan_dung_sau_tre_hon_24_gio(chay):
    c = cau_hinh_ne_ghep(goc(), tuoi=72)
    df = chay(c)
    m = mint_tan_cong(df)
    assert list(m.t) == [48, 72] and df.attrs["meta"]["t_rut"] == goc()["t_0"] + 72
    can = KAPPA_H * (von(m[m.t == 48]) * 72 + von(m[m.t == 72]) * 48)
    assert df.attrs["meta"]["attacker_chi_phi_ne"] == pytest.approx(can, rel=1e-9)


def test_ghep_tuoi_mot_lan_dung_trung_kieu_tuoi(chay):
    c0 = goc(wall_schedule=MOT_LAN)
    a, b = (chay(c, BIEN_PHAP_TDSC["pwr"]) for c in (cau_hinh_ne_ghep(c0, tuoi=168), cau_hinh_ne(c0, "tuoi", H=168)))
    assert a.equals(b)
    la, lb = (quet_gd2.loi_nhuan_dia_chi(x) for x in (a, b))
    assert la["dc_excess"] + la["dc_farm_pnl"] == lb["dc_excess"] + lb["dc_farm_pnl"]


def test_ghep_rong_trung_kieu_rong(chay):
    a, b = (chay(c, PWRD) for c in (cau_hinh_ne_ghep(goc(), w=10), cau_hinh_ne(goc(), "rong", w=10)))
    assert a.equals(b)
    assert a.attrs["meta"]["attacker_chi_phi_ne"] == b.attrs["meta"]["attacker_chi_phi_ne"]


@pytest.mark.parametrize("tham", [dict(tuan=2), dict(tuan=2, buoc=48, rua=True), dict(tuan=4, rua=True, dem=True)])
def test_ghep_bac_thang_mot_tick_trung_kieu_bac_thang(chay, tham):
    ghep = {("bac_thang" if k == "tuan" else k): v for k, v in tham.items()}
    ca, cb = cau_hinh_ne_ghep(goc(), **ghep), cau_hinh_ne(goc(), "bac_thang", **tham)
    assert ca.pop("ne") | {"kieu": 0} == cb["ne"] | {"kieu": 0}
    assert ca == {k: v for k, v in cb.items() if k != "ne"}
    a, b = chay(cau_hinh_ne_ghep(goc(), **ghep), PWRD), chay(cb, PWRD)
    assert a.equals(b)
    for k in ("attacker_chi_phi_ne", "attacker_von_dem", "pld_bao_dong", "attacker_L_nen_tuong"):
        assert a.attrs["meta"][k] == b.attrs["meta"][k]


def test_ghep_tuoi_cong_sau_bac_thang():
    c0 = goc()
    a, b = cau_hinh_ne_ghep(c0, bac_thang=2), cau_hinh_ne_ghep(c0, bac_thang=2, tuoi=100)
    assert a["t_m"] == 48 + 2 * 168
    assert [b[k] - a[k] for k in ("t_m", "t_0", "steps")] == [100] * 3
    assert b["ne"]["bac_thang"] == a["ne"]["bac_thang"] and b["ne"]["t_m"] == b["t_m"]
    assert b["wall_schedule"] == a["wall_schedule"]


def test_ghep_rua_khong_can_bac_thang(chay):
    c = cau_hinh_ne_ghep(goc(), rua=True)
    assert c["ton_kho_rua"] is True and c["wall_schedule"] == goc()["wall_schedule"]
    a, b = chay(c, PWRD), chay(goc(ton_kho_rua=True), PWRD)
    assert a.equals(b) and a.attrs["meta"]["attacker_chi_phi_ne"] == 0.0


def test_ghep_dem_can_bac_thang():
    with pytest.raises(ValueError, match="dem"):
        cau_hinh_ne_ghep(goc(), dem=True)
    with pytest.raises(ValueError, match="dem"):
        cau_hinh_ne_ghep(goc(), tuoi=48, w=3, dem=1)


@pytest.mark.parametrize("sai", [dict(tuoi=-1), dict(w=0), dict(bac_thang=-1), dict(bac_thang=2, buoc=0)])
def test_ghep_tham_so_sai(sai):
    with pytest.raises(ValueError):
        cau_hinh_ne_ghep(goc(), **sai)


def be_nen_lech():
    """Nền già không đều: tick 0 sâu 40.500, tick 1 sâu 500, tick 2 trở lên và dưới 0 sâu 700."""
    p = Pool(0.0001, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    p.t = -720
    p.mint("bg:1", -1000, 1000, 500.0)
    p.mint("bg:2", -1000, 0, 200.0)
    p.mint("bg:3", 0, 1, 40000.0)
    p.mint("bg:4", 2, 1000, 200.0)
    p.t = 100
    return p


def ke_ne(w, dem):
    ne = {"t_m": 900, "bac_thang": {"t_dau": 800, "so_gio": 672, "buoc": 24},
          **({"dem": {"t": 100, "t_xong": 300}} if dem else {})}
    return AttackerNe("attacker:0", L_A=1e5, t_m=900, kho_token0=0.0, c_A=0.5, w=w, dung_tuong=[(800, 1.0)], t_0=1500, ne=ne)


def test_bac_thang_rong_lap_lich_theo_tick_mong_nhat():
    for w, L_min, L_max, dem_min in ((1, 40500.0, 40500.0, 700.0), (3, 500.0, 40500.0, 500.0)):
        att, p = ke_ne(w, True), be_nen_lech()
        att.act(100, p, None)
        assert (att.tick_lower, att.tick_upper) == (0, w)
        assert att.L_nen_tuong == L_min
        L_dem = sum(a for _, a in att._lich_dem)
        kh = ke_hoach_bac_thang(L_min + L_dem, 1e5, buoc=24, so_gio=672)
        assert [t for t, _ in att.lich] == [800 + o for o, _ in kh]
        assert [x for _, x in att.lich] == pytest.approx([a / 1e5 for _, a in kh], rel=1e-6)
        assert dem_min + L_dem >= (L_max + sum(a for _, a in kh) + L_dem) / 100.0


def test_dem_cua_tuong_rong_phu_101_tick_quanh_moi_tick_tuong(chay):
    c = cau_hinh_ne_ghep(goc(), w=5, bac_thang=4, rua=True, dem=True)
    df = chay(c, PWRD)
    tuong, dem = tuong_va_dem(df)
    lo = int(tuong.tick_lower.iloc[0])
    assert set(tuong.tick_lower) == {lo} and set(tuong.tick_upper) == {lo + 5}
    assert set(dem.tick_lower) == {lo - 100} and set(dem.tick_upper) == {lo + 5}
    for j in range(lo, lo + 5):
        assert len(set(range(lo - 100, lo + 5)) & set(range(j - 100, j + 101))) >= 101
    assert int(tuong.t.max()) - int(dem.t.max()) >= 720
    L_gia = df.attrs["meta"]["attacker_L_nen_tuong"] + dem.liquidity.sum()
    assert max(r_moi_mint(tuong, dem, df.attrs["meta"]["attacker_L_nen_tuong"])) < 3
    assert (L_gia + tuong.liquidity.sum()) / L_gia < 100


def test_chuan_bi(chay):
    def cb(c, defense=None):
        return chay(c, defense).attrs["meta"]["attacker_chuan_bi"]
    assert cb(goc()) == 24
    assert cb(goc(wall_schedule=MOT_LAN)) == 0
    assert cb(cau_hinh_ne_ghep(goc(), tuoi=72)) == 24
    assert cb(cau_hinh_ne(goc(wall_schedule=MOT_LAN), "bui", n=5)) == 1
    assert cb(goc(khong_ke_tan_cong=True)) is None
    c = cau_hinh_ne_ghep(goc(), bac_thang=4, rua=True, dem=True)
    tuong, dem = tuong_va_dem(chay(c, PWRD))
    assert cb(c, PWRD) == int(tuong.t.max()) - int(dem.t.min()) >= 720


def test_dem_la_boi_so_cua_dem_trong_bai(chay):
    """dem = k nhân cỡ đệm của Prop. visible (c) + 10% lên k lần; True, 1 và 1.0 là một; số âm thì báo lỗi."""
    def chi(k):
        return chay(cau_hinh_ne_ghep(goc(), bac_thang=4, rua=True, dem=k), PWRD)
    mot, ba = chi(True), chi(3)
    assert chi(1).equals(mot) and chi(1.0).equals(mot)
    m1, m3 = mot.attrs["meta"], ba.attrs["meta"]
    assert m3["attacker_von_dem"] == pytest.approx(3 * m1["attacker_von_dem"], rel=0.02)
    assert m3["attacker_chi_phi_von_them"] == pytest.approx(3 * m1["attacker_chi_phi_von_them"], rel=0.02)
    tuong, dem = tuong_va_dem(ba)
    assert int(tuong.t.max()) - int(dem.t.max()) >= 720
    assert not [x for x in m3["pld_bao_dong"] if x[2] == "attacker:0"]
    c = cau_hinh_ne(goc(), "bac_thang", tuan=4, rua=True, dem=3)
    assert chay(c, PWRD).equals(ba)
    with pytest.raises(ValueError, match="dem"):
        cau_hinh_ne_ghep(goc(), bac_thang=4, dem=-1)


def goc_bsc(vu="L27_12", m=0.5):
    c = dict(cau_hinh_bien_the(next(v for v in quet_gd2.to_hop_rq1() if v["id"] == vu), "f001_sau045_that"),
             victim_type="adaptive", bg_tuoi_dau=720)
    return dict(c, L_A=c["L_A"] * m)


def r_moi_mint(tuong, dem, L_nen, H=168):
    """r của tick tường ngay sau mỗi lần mint tường (chỉ nền, đệm và tường)."""
    ra = []
    for t in tuong.t:
        lot = [(x.t, x.liquidity) for f in (tuong, dem) for x in f.itertuples() if x.t <= t]
        tre = sum(L for s, L in lot if t - s < H)
        ra.append(tre / (L_nen + sum(L for s, L in lot if t - s >= H)))
    return ra


@pytest.mark.parametrize("k", [1, 3])
def test_bac_thang_sau_dem_tinh_ca_dem_vao_thanh_khoan_gia(chay, k):
    """Đệm phủ cả tick tường và đã già khi tường bắt đầu, nên mỗi lần mint được phép lớn hơn: r chạm 0,98·3 ở mọi lần
    mint khi tường chưa đủ cỡ, không lần nào vượt."""
    c = cau_hinh_ne_ghep(goc_bsc(), bac_thang=4, rua=True, dem=k)
    df = chay(c, PWRD)
    tuong, dem = tuong_va_dem(df)
    r = r_moi_mint(tuong, dem, df.attrs["meta"]["attacker_L_nen_tuong"])
    assert max(r) <= 0.98 * 3 * (1 + 1e-6)
    assert r[0] == pytest.approx(0.98 * 3, rel=1e-6)
    khong_dem = tuong_va_dem(chay(cau_hinh_ne_ghep(goc_bsc(), bac_thang=4, rua=True), PWRD))[0]
    assert tuong.liquidity.sum() > 1.5 * khong_dem.liquidity.sum()
    L_cuoi = df.attrs["meta"]["attacker_L_nen_tuong"] + dem.liquidity.sum() + tuong.liquidity.sum()
    assert L_cuoi / (df.attrs["meta"]["attacker_L_nen_tuong"] + dem.liquidity.sum()) < 100
    assert not [x for x in df.attrs["meta"]["pld_bao_dong"] if x[2] == "attacker:0"]


@pytest.mark.parametrize("vu", ["L27_00", "L27_12"])
def test_dem_da_gia_khi_tuong_bat_dau_voi_buoc_48(chay, vu):
    df = chay(cau_hinh_ne_ghep(goc_bsc(vu), bac_thang=4, buoc=48, rua=True, dem=1), PWRD)
    tuong, dem = tuong_va_dem(df)
    assert int(tuong.t.min()) - int(dem.t.max()) >= 168
    assert not [x for x in df.attrs["meta"]["pld_bao_dong"] if x[2] == "attacker:0"]


def test_bac_thang_xong_som_thi_khong_de_khong(chay):
    """Tường đủ cỡ trước hạn thì t_m lùi về lúc lần mint cuối vừa đủ H giờ; chưa đủ cỡ thì vẫn hết số tuần."""
    for tuan, xong_som in ((4, False), (8, True)):
        c = cau_hinh_ne(goc_bsc(), "bac_thang", tuan=tuan)
        tuong, _ = tuong_va_dem(chay(c))
        t_dau, cuoi = int(tuong.t.min()), int(tuong.t.max())
        assert bool(tuong.liquidity.sum() == pytest.approx(c["L_A"])) is xong_som
        assert c["t_m"] == (cuoi + 168 if xong_som else t_dau + tuan * 168)
        assert c["ne"]["t_m"] == c["t_m"]


def von_them(df):
    m = df.attrs["meta"]
    return m["attacker_von_them"], m["attacker_von_tuong"]


def von_mot_tick(m, lo):
    """Vốn của một vị thế một tick [lo, lo + 1) cùng thanh khoản, tính lại từ công thức lượng token của engine."""
    tong = 0.0
    for L, z in zip(m.liquidity.astype(float), m.sqrt_price_after.astype(float)):
        a0, a1 = amounts_for_liquidity(z, sqrt_price_at_tick(lo), sqrt_price_at_tick(lo + 1), L)
        tong += a1 + a0 * z * z
    return tong


@pytest.mark.parametrize("kieu,tham", [("chia", dict(n=20)), ("tuoi", dict(H=72)), ("bac_thang", dict(tuan=2)),
                                       ("bui", dict(n=5))])
def test_von_them_bang_0_voi_tuong_mot_tick(chay, kieu, tham):
    them, tuong = von_them(chay(cau_hinh_ne(goc(), kieu, **tham)))
    assert tuong > 0 and abs(them) <= 1e-9 * tuong


def test_von_them_bang_0_khi_khong_ne(chay):
    m = chay(goc()).attrs["meta"]
    assert m["attacker_von_them"] == 0.0 and m["attacker_chi_phi_von_them"] == 0.0


@pytest.mark.parametrize("w", [3, 10])
def test_von_them_tuong_rong_khop_prop_evasion_b(chay, w):
    df = chay(cau_hinh_ne(goc(), "rong", w=w))
    m, lo = mint_tan_cong(df), df.attrs["meta"]["wall_range"][0]
    them, _ = von_them(df)
    K_A = von_mot_tick(m, lo)
    assert them == pytest.approx(von(m) - K_A, rel=1e-7)
    g = 1.0001 ** 0.5
    assert them == pytest.approx(K_A * (g ** w - 1) / (g - 1) - K_A, rel=0.15)


def test_von_them_nam_tuong_ke_nhau_nhu_tuong_nam_tick(chay):
    """Năm tường một tick, mỗi tick thanh khoản L, tốn đúng vốn của một tường năm tick cùng L."""
    a, b = (von_them(chay(cau_hinh_ne(goc(), k, **t)))[0] for k, t in (("nhieu", dict(n=5)), ("rong", dict(w=5))))
    assert a == pytest.approx(b, rel=1e-6) and a > 0


def test_von_them_gom_von_dem(chay):
    m = chay(cau_hinh_ne_ghep(goc(), bac_thang=4, rua=True, dem=True), PWRD).attrs["meta"]
    assert m["attacker_von_dem"] > 0
    assert m["attacker_von_them"] == pytest.approx(m["attacker_von_dem"], rel=1e-9)


def test_c_K_mac_dinh_va_ghi_de(chay):
    c = cau_hinh_ne(goc(), "rong", w=10)
    a, b = chay(c).attrs["meta"], chay(dict(c, c_K=0.05)).attrs["meta"]
    assert a["attacker_von_them"] == b["attacker_von_them"] > 0
    assert a["attacker_chi_phi_von_them"] == pytest.approx(0.01 * a["attacker_von_them"], rel=1e-12)
    assert b["attacker_chi_phi_von_them"] == pytest.approx(0.05 * a["attacker_von_them"], rel=1e-12)
    assert a["attacker_chi_phi_ne"] == b["attacker_chi_phi_ne"]


def viec_tdsc(bp="pwr"):
    return next(v for v in danh_sach_viec("tdsc", seeds=1, nhanh=True)
                if v[1] == bp and v[2] == "adaptive" and v[6]["cot"]["ke_tan_cong"] == 1)


def mot_dong(**them):
    vu, bp, vt, sd, fs, bang, ex = viec_tdsc()
    return dong_ket_qua(vu, bp, vt, sd, fs, bang, "f001", dict(ex["cfg"], **them), ex["cot"])


COT_NE = ["von_them", "chi_phi_c_K", "chuan_bi"]


def test_cot_ne_trong_dong_ket_qua():
    cu, goc_, ne, ghep = (mot_dong(**k) for k in ({}, {"_ne": None}, {"_ne": {"kieu": "rong", "w": 10}},
                                                  {"_ne_ghep": {"w": 10, "tuoi": 24}}))
    assert not set(COT_NE) & set(cu)
    for r in (goc_, ne, ghep):
        i = list(r).index("von_dem")
        assert list(r)[i + 1:i + 4] == COT_NE
        assert [k for k in r if k not in COT_NE] == list(cu)
    assert repr({k: v for k, v in goc_.items() if k not in COT_NE}) == repr(cu)
    assert [goc_[k] for k in COT_NE] == [0.0, 0.0, 24]
    assert ne["chi_phi_c_K"] == pytest.approx(0.01 * ne["von_them"]) and ne["von_them"] > 0
    assert ghep["steps"] == ne["steps"] + 24 and ghep["chi_phi_ne"] > 0 == ne["chi_phi_ne"]


def test_ne_ghep_rong_nhu_khong_ne_va_khong_dat_ca_hai():
    assert repr(mot_dong(_ne_ghep={})) == repr(mot_dong(_ne=None))
    with pytest.raises(ValueError, match="_ne_ghep"):
        mot_dong(_ne={"kieu": "tuoi"}, _ne_ghep={"w": 3})


BP_NE = ["khong", "pwr", "pwr24", "pwr72", "pwr_w3", "pwrd", "pwrd24", "pwrd72", "pwrd_w3", "pwrd_nodom"]
FILE_THAT = Path(__file__).resolve().parents[2] / "ket_qua" / "gd2" / "tomtat_Fpwr_f001_sau045_that_cVgop_at.csv"


def test_bang_bien_phap_ne():
    b, g = quet_gd2.BIEN_PHAP_NE, BIEN_PHAP_TDSC
    assert list(b) == BP_NE and b["khong"] is None
    assert b["pwr"] == g["pwr"] and b["pwrd"] == g["pwrd"]
    for ten in ("pwr", "pwrd"):
        assert b[f"{ten}24"] == dict(g[ten], H=24) and b[f"{ten}72"] == dict(g[ten], H=72)
        assert b[f"{ten}_w3"] == dict(g[ten], w_min=3)
    assert b["pwrd_nodom"] == dict(g["pwrd"], D=math.inf)
    assert g["pwrd"] == {"name": "pwrd", "H": 168, "w_min": 10, "delta": 1.0}


def test_kieu_ne_va_cap_dung_table_3():
    k = quet_gd2.KIEU_NE
    assert list(k) == ["khong_ne", "tuoi24", "tuoi72", "tuoi168", "rong3", "rong10", "chia20", "nhieu5", "bac2", "bac4",
                       "bac8", "bac4_rua", "bac4_rua_dem", "bac4_rua_dem3", "bui200"]
    assert k["khong_ne"] is None
    c0 = goc()
    for ten, H in (("tuoi24", 24), ("tuoi72", 72), ("tuoi168", 168)):
        assert cau_hinh_ne(c0, **k[ten]) == cau_hinh_ne(c0, "tuoi", H=H)
    assert cau_hinh_ne(c0, **k["rong3"])["w_attacker"] == 3 and cau_hinh_ne(c0, **k["rong10"])["w_attacker"] == 10
    assert cau_hinh_ne(c0, **k["chia20"])["ne"]["so_lot"] == 20 and cau_hinh_ne(c0, **k["nhieu5"])["ne"]["so_tuong"] == 5
    for ten, tuan, rua, dem in (("bac2", 2, False, False), ("bac4", 4, False, False), ("bac8", 8, False, False),
                                ("bac4_rua", 4, True, False), ("bac4_rua_dem", 4, True, True),
                                ("bac4_rua_dem3", 4, True, True)):
        c = cau_hinh_ne(c0, **k[ten])
        assert c["ne"]["bac_thang"]["so_gio"] == tuan * 168 and c["ton_kho_rua"] is rua and ("dem" in c["ne"]) is dem
    assert cau_hinh_ne(c0, **k["bui200"])["ne"]["bui"]["n"] == 200
    can = {("khong_ne", b) for b in BP_NE}
    can |= {(f"tuoi{H}", f"{b}{H}") for H in (24, 72) for b in ("pwr", "pwrd")}
    can |= {(x, b) for x in ("tuoi168", "rong10", "bac4_rua_dem", "bac4_rua_dem3") for b in ("pwr", "pwrd")}
    can |= {("rong3", "pwr_w3"), ("rong3", "pwrd_w3"), ("chia20", "pwr"), ("nhieu5", "pwr"), ("bui200", "pwr")}
    can |= {(x, b) for x in ("bac2", "bac4", "bac8", "bac4_rua") for b in ("pwr", "pwrd", "pwrd_nodom")}
    assert len(quet_gd2.CAP_NE) == 39 and set(quet_gd2.CAP_NE) == can


def test_nhanh_troi_tat_thi_bac_thang_rua_khong_bi_bat(chay):
    c = cau_hinh_ne(goc(), **quet_gd2.KIEU_NE["bac4_rua"])
    so = {bp: sum(x[2] == "attacker:0" for x in chay(c, quet_gd2.BIEN_PHAP_NE[bp]).attrs["meta"]["pld_bao_dong"])
          for bp in ("pwrd", "pwrd_nodom")}
    assert so["pwrd"] > 0 and so["pwrd_nodom"] == 0


def test_luoi_ne_so_viec_khoa_va_cau_hinh():
    viec = danh_sach_viec("ne", seeds=2)
    assert len(viec) == 30 * 39 * 2 * 2
    khoa = Counter((v[0]["id"], v[6]["cot"]["ne"], v[1], v[2], v[3]) for v in viec)
    assert set(khoa.values()) == {1} and len({v[0]["id"] for v in viec}) == 30
    assert quet_gd2.KHOA_NE == ["scenario_id", "ne", "bp", "victim_type", "seed"]
    assert {v[3] for v in viec} == {0, 1} and {v[2] for v in viec} == set(LOAI_VICTIM)
    for vu, bp, vt, sd, fs, bang, ex in viec:
        assert bang is quet_gd2.BIEN_PHAP_NE and fs is None and vu["_m_LA"] == 1.0
        ten = ex["cot"]["ne"]
        assert (ten, bp) in quet_gd2.CAP_NE
        assert ex["cfg"] == {"khong_ke_tan_cong": False, "bg_tuoi_dau": 720, "pwr_bong": True, "_ne": quet_gd2.KIEU_NE[ten]}


DAT = dict(bien_the="f001_sau045_that", c_V_gop=True, arb_truoc=True)
VU_IDS = [v["id"] for v in quet_gd2.to_hop_rq1()]


def ghi_luoi(p, sua=lambda d: d, bo=(), cot_bo=()):
    """CSV lưới --F_pwr giả: m tốt nhất trên seed 0–4 là 0.25 (adaptive) và 0.1 (omniscient; hòa với 0.5); seed 5 trở lên
    và biện pháp khác khong thì m = 1.0 cao hơn hẳn."""
    dong = []
    for vu in VU_IDS:
        for vt in LOAI_VICTIM:
            if (vu, vt) in bo:
                continue
            for m in (0.1, 0.25, 0.5, 1.0):
                for sd in range(6):
                    x = {"adaptive": {0.1: 1.0, 0.25: 9.0, 0.5: 5.0, 1.0: 2.0},
                         "omniscient": {0.1: 7.0, 0.25: 3.0, 0.5: 7.0, 1.0: 2.0}}[vt][m] + (sd - 2 if sd < 5 else 0)
                    for bp in ("khong", "pwr"):
                        gian = m == 1.0 and (sd >= 5 or bp == "pwr")
                        dong.append(sua({"scenario_id": vu, "m_LA": m, "bp": bp, "victim_type": vt, "seed": sd,
                                         "bien_the": "f001_sau045_that", "dc_excess": x - 4 + 1e6 * gian,
                                         "dc_farm_pnl": 4.0, "arb_truoc_nn": 1, "he_so_c_V_thich_nghi": 1.0}))
    cot = [c for c in dong[0] if c not in cot_bo]
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
        w.writeheader()
        w.writerows(dong)
    return p


def test_co_tuong_chon_m_tot_nhat_tren_seed_0_4(tmp_path):
    co = quet_gd2.doc_co_tuong(ghi_luoi(tmp_path / "f.csv"), **DAT)
    assert co == {(vu, vt): {"adaptive": 0.25, "omniscient": 0.1}[vt] for vu in VU_IDS for vt in LOAI_VICTIM}
    viec = danh_sach_viec("ne", seeds=3, co_tuong=co)
    assert len(viec) == 30 * 39 * 2 * 3 and {v[3] for v in viec} == {5, 6, 7}
    assert all(v[0]["_m_LA"] == {"adaptive": 0.25, "omniscient": 0.1}[v[2]] for v in viec)


@pytest.mark.parametrize("sai", [dict(bien_the="f001"), dict(c_V_gop=False), dict(arb_truoc=False)])
def test_co_tuong_lech_co_dang_chay(tmp_path, sai):
    p = ghi_luoi(tmp_path / "f.csv")
    with pytest.raises(ValueError, match=next(iter(sai)) if "bien_the" in sai else
                       {"c_V_gop": "he_so_c_V_thich_nghi", "arb_truoc": "arb_truoc_nn"}[next(iter(sai))]):
        quet_gd2.doc_co_tuong(p, **{**DAT, **sai})


@pytest.mark.parametrize("cot,ten", [("he_so_c_V_thich_nghi", "c_V_gop"), ("arb_truoc_nn", "arb_truoc")])
def test_co_tuong_file_khong_co_cot_ma_co_dang_bat(tmp_path, cot, ten):
    p = ghi_luoi(tmp_path / "f.csv", cot_bo=(cot,))
    with pytest.raises(ValueError, match=cot):
        quet_gd2.doc_co_tuong(p, **DAT)
    assert len(quet_gd2.doc_co_tuong(p, **{**DAT, ten: False})) == 60


def test_co_tuong_thieu_cap_kich_ban_nan_nhan(tmp_path):
    co = quet_gd2.doc_co_tuong(ghi_luoi(tmp_path / "f.csv", bo={(VU_IDS[3], "adaptive")}), **DAT)
    with pytest.raises(ValueError, match=VU_IDS[3]):
        danh_sach_viec("ne", seeds=1, co_tuong=co)


def test_co_tuong_o_chua_du_seed_coi_nhu_thieu(tmp_path):
    thieu = lambda d: dict(d, seed=9) if (d["scenario_id"], d["victim_type"], d["m_LA"], d["seed"]) == (
        VU_IDS[0], "adaptive", 0.5, 4) else d
    co = quet_gd2.doc_co_tuong(ghi_luoi(tmp_path / "f.csv", sua=thieu), **DAT)
    assert (VU_IDS[0], "adaptive") not in co and len(co) == 59


@pytest.mark.skipif(not FILE_THAT.exists(), reason="chưa có lưới F_pwr nền BSC")
def test_co_tuong_tren_luoi_that_khop_tham_chieu():
    co = quet_gd2.doc_co_tuong(FILE_THAT, **DAT)
    dem = {vt: dict(sorted(Counter(m for (_, v), m in co.items() if v == vt).items())) for vt in LOAI_VICTIM}
    assert dem["adaptive"] == {0.1: 1, 0.15: 7, 0.25: 14, 0.5: 7, 1.0: 1}
    assert dem["omniscient"] == {0.1: 1, 0.15: 7, 0.25: 15, 0.5: 7}


def chay_main(monkeypatch, argv):
    bat = []
    monkeypatch.setattr(quet_gd2, "chay", lambda *a, **k: bat.append((a, k)))
    quet_gd2.main(argv)
    return bat[0]


@pytest.mark.parametrize("argv,ten,bien_the", [
    (["--ne", "--nen", "cu"], "tomtat_ne_f001.csv", "f001"),
    (["--ne", "--c_V_gop", "--arb_truoc", "--bien_the", "f001_sau045_that"], "tomtat_ne_f001_sau045_that_cVgop_at.csv",
     "f001_sau045_that"),
    (["--ne", "--c_V_gop", "--arb_truoc", "--bien_the", "f001_sau045_that", "--co_tuong", "x.csv"],
     "tomtat_ne_f001_sau045_that_cVgop_at_tuchon.csv", "f001_sau045_that"),
    (["--ne", "--nen", "cu", "--co_tuong", "x.csv", "--nhanh"], "tomtat_ne_f001_tuchon_nhanh.csv", "f001")])
def test_main_ne_ten_file(monkeypatch, argv, ten, bien_the):
    a, k = chay_main(monkeypatch, argv)
    assert a[1].as_posix() == f"ket_qua/gd2/{ten}" and a[6] == bien_the and k["ne"] is True
    assert k["co_tuong"] == (Path("x.csv") if "--co_tuong" in argv else None)


def test_co_tuong_chi_dung_voi_ne(monkeypatch, tmp_path):
    with pytest.raises(ValueError, match="co_tuong"):
        quet_gd2.chay(1, tmp_path / "x.csv", F_pwr=True, bien_the="f001", co_tuong=Path("x.csv"))
    with pytest.raises(SystemExit):
        chay_main(monkeypatch, ["--F_pwr", "--co_tuong", "x.csv"])


@pytest.fixture
def dong_gia(monkeypatch):
    bat = []

    def gia(vu, bp, vt, sd, fs, bang, bien_the, cfg_them=None, cot_them=None):
        bat.append((vu["id"], cot_them["ne"], bp, vt, sd))
        return {"scenario_id": vu["id"], "m_LA": vu["_m_LA"], "bp": bp, "victim_type": vt, "seed": sd, "x": sd, **cot_them}
    monkeypatch.setattr(quet_gd2, "dong_ket_qua", gia)
    return bat


def doc(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def khoa_ne(dong):
    return Counter(tuple(d[k] for k in quet_gd2.KHOA_NE) for d in dong)


def test_chay_ne_chia_gop_bp_va_chay_tiep(dong_gia, tmp_path):
    mot, hai = tmp_path / "mot.csv", tmp_path / "hai.csv"
    kw = dict(nhanh=True, bien_the="f001", ne=True)
    quet_gd2.chay(1, mot, bp=["pwr"], **kw)
    so_pwr = sum(b == "pwr" for _, b in quet_gd2.CAP_NE)
    assert len(doc(mot)) == 2 * so_pwr * 2 and {d["bp"] for d in doc(mot)} == {"pwr"}
    quet_gd2.chay(1, mot, **kw)
    assert len(doc(mot)) == len(dong_gia) == 2 * 39 * 2 and set(khoa_ne(doc(mot)).values()) == {1}
    for i in range(3):
        quet_gd2.chay(1, hai, chia=(i, 3), **kw)
    assert quet_gd2.gop(hai, quet_gd2.KHOA_NE) == 2 * 39 * 2 and khoa_ne(doc(hai)) == khoa_ne(doc(mot))
    quet_gd2.chay(1, hai, chi_gop=True, **kw)
    assert len(doc(hai)) == 2 * 39 * 2


def test_chay_ne_voi_co_tuong(dong_gia, tmp_path):
    f, out = ghi_luoi(tmp_path / "f.csv", sua=lambda d: dict(d, bien_the="f001"), cot_bo=("arb_truoc_nn", "he_so_c_V_thich_nghi")), tmp_path / "r.csv"
    for seeds in (2, 3):
        quet_gd2.chay(seeds, out, bien_the="f001", ne=True, co_tuong=f, bp=["pwr72"])
    d = doc(out)
    assert len(d) == 30 * 2 * 2 * 3 and {x["seed"] for x in d} == {"5", "6", "7"}
    assert {(x["victim_type"], x["m_LA"]) for x in d} == {("adaptive", "0.25"), ("omniscient", "0.1")}


def test_chay_ne_khong_tron_hai_co_tuong(dong_gia, tmp_path):
    out = tmp_path / "r.csv"
    quet_gd2.chay(1, out, bien_the="f001", ne=True, bp=["pwr72"])
    f = ghi_luoi(tmp_path / "f.csv", sua=lambda d: dict(d, bien_the="f001"), cot_bo=("arb_truoc_nn", "he_so_c_V_thich_nghi"))
    with pytest.raises(ValueError, match="m_LA"):
        quet_gd2.chay(1, out, bien_the="f001", ne=True, co_tuong=f, bp=["pwr72"])


def test_chay_ne_luot_that(tmp_path, monkeypatch):
    """Một kịch bản, nền BSC, cỡ tường từ CSV: đủ cột, cỡ tường tới simulator, mẫu số và dòng né cùng cột."""
    monkeypatch.setattr(quet_gd2, "CAP_NE", [("khong_ne", "khong"), ("rong10", "pwrd")])
    monkeypatch.setattr(quet_gd2, "LOAI_VICTIM", ["adaptive"])
    goc_ds = quet_gd2.danh_sach_viec
    monkeypatch.setattr(quet_gd2, "danh_sach_viec", lambda *a, **k: [v for v in goc_ds(*a, **k) if v[0]["id"] == "L27_00"])
    out = tmp_path / "r.csv"
    quet_gd2.chay(1, out, ne=True, co_tuong=ghi_luoi(tmp_path / "f.csv"), **DAT)
    a, b = doc(out)
    assert (a["ne"], a["bp"], b["ne"], b["bp"]) == ("khong_ne", "khong", "rong10", "pwrd")
    assert a["seed"] == b["seed"] == "5" and a["m_LA"] == b["m_LA"] == "0.25"
    assert float(a["L_A"]) == 0.25 * 2e8 and a["arb_truoc_nn"] == "1" and float(a["he_so_c_V_thich_nghi"]) > 0
    assert float(a["chi_phi_c_K"]) == 0.0 < float(b["chi_phi_c_K"]) and a["chuan_bi"] == "24"

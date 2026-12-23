"""PWR+D (TDSC Sec. 4.3, Prop. visible (d)): PWR cộng công bố warn40 cho LP mint vào tick bị PLD gắn cờ.
Đức chốt 07/12: cờ giữ chừng nào lot gây báo động còn thanh khoản trong tick (đến khi tường rút), không chỉ một ngày.
Nạn nhân có khoảng giá chứa tick bị gắn cờ thấy chi phí cảm nhận c_V × 4."""
import pytest

from agents.victim import VictimToanTri, l_v_sao
from defenses.pld import PLD
from defenses.pwr import PWR
from defenses.pwrd import PWRD
from defenses.thuong import ten_bien_phap
from engine import Pool, sqrt_price_at_tick
from scenarios.batch import cau_hinh_bien_the
from scenarios.quet_gd2 import BIEN_PHAP_TDSC
from scenarios.run import run_frame

FEE = 0.0001
L_BG = 1_000_000.0
Z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25


def be_co_hook(ton_kho=None, han_co=None, san_co=24) -> tuple[Pool, PWRD]:
    pool = Pool(FEE, Z0)
    pool.t = 0
    pool.mint("bg:1", -5000, 5000, L_BG)
    pool.t = 1000
    d = PWRD(PLD(), ton_kho=ton_kho, han_co=han_co, san_co=san_co)
    pool.sau_mint = lambda pid, o, lo, hi: d.sau_mint(pool, pid, o, lo, hi)
    return pool, d


def test_ten_va_tu_defense():
    assert ten_bien_phap({"name": "pwrd"}) == "pwrd"
    assert isinstance(PWRD.tu_defense({"name": "pwrd"}), PWRD)
    assert PWRD.tu_defense({"name": "pwr"}) is None and PWRD.tu_defense(None) is None
    assert isinstance(PWR.tu_defense({"name": "pwrd", "H": 72}), PWR)
    assert BIEN_PHAP_TDSC["pwrd"] == dict(BIEN_PHAP_TDSC["pwr"], name="pwrd")


def test_tuong_bi_gan_co_den_khi_rut():
    pool, d = be_co_hook()
    pool.mint("lp:rong", -300, 300, 0.5 * L_BG)
    assert d.he_so_cong_bo(pool, -300, 300) == 1.0
    pid, _, _ = pool.mint("attacker:0", 0, 1, 99 * L_BG)
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    assert d.he_so_cong_bo(pool, -5, 5) == 4.0
    assert d.he_so_cong_bo(pool, 1, 2) == 1.0
    assert d.he_so_cong_bo(pool, -5, 0) == 1.0
    pool.t += 500
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    pool.burn(pid)
    assert d.he_so_cong_bo(pool, 0, 1) == 1.0
    assert d.bao_dong[0][:3] == (1000, 0, "attacker:0")


def test_nhanh_ton_kho_can_ton_kho_lien_ket():
    for so_du, co in ((1e12, True), (0.0, False)):
        pool, d = be_co_hook(ton_kho=lambda o: so_du if o == "attacker:0" else 0.0)
        pool.mint("attacker:0", 0, 1, 1.5 * L_BG)
        assert (d.he_so_cong_bo(pool, 0, 1) == 4.0) is co


def test_nan_nhan_thay_cong_bo_khi_khoang_bi_gan_co():
    pool, d = be_co_hook()
    pool.mint("attacker:0", pool.tick, pool.tick + 1, 99 * L_BG)
    V, c_V = 72000.0, 1e-9
    v = VictimToanTri("victim:0", V=V, c_V=c_V, cong_bo=d.he_so_cong_bo)
    v.act(pool.t, pool, None)
    L_khac = pool.liquidity - v.L_hien_tai(pool)
    assert v.L_hien_tai(pool) == pytest.approx(l_v_sao(FEE, V, L_khac, 4 * c_V), rel=1e-9)


def test_pwrd_chay_tren_kich_ban_va_ran_nan_nhan():
    cfg = dict(cau_hinh_bien_the({"id": "PWRD", "k": 0.8}, "f001"), victim_type="adaptive", bg_tuoi_dau=720)
    a = run_frame(dict(cfg, defense=BIEN_PHAP_TDSC["pwr"]), seed=0)
    b = run_frame(dict(cfg, defense=BIEN_PHAP_TDSC["pwrd"]), seed=0)
    m = b.attrs["meta"]
    assert any(t == m["t_m"] and o == "attacker:0" for t, _, o, *_ in m["pld_bao_dong"])
    assert a.attrs["meta"]["pld_bao_dong"] is None

    def L_nn(df):
        v = df[(df.role == "victim") & df.kind.isin(["mint", "burn"])]
        return float(v[v.kind == "mint"].liquidity.sum())
    assert L_nn(a) > 0
    assert L_nn(b) < L_nn(a)



def test_tu_defense_doc_han_co():
    assert PWRD.tu_defense({"name": "pwrd"}).han_co is None
    assert PWRD.tu_defense({"name": "pwrd", "han_co": 24}).han_co == 24
    assert BIEN_PHAP_TDSC["pwrd1d"] == dict(BIEN_PHAP_TDSC["pwrd"], han_co=24)
    assert isinstance(PWR.tu_defense(BIEN_PHAP_TDSC["pwrd1d"]), PWR)
    assert ten_bien_phap(BIEN_PHAP_TDSC["pwrd1d"]) == "pwrd"


def test_co_mot_ngay_het_sau_24_gio_va_gia_han_khi_bao_dong_moi():
    pool, d = be_co_hook(han_co=24)
    pid, _, _ = pool.mint("attacker:0", 0, 1, 99 * L_BG)
    pool.t = 1023
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    pool.t = 1024
    assert d.he_so_cong_bo(pool, 0, 1) == 1.0
    pool.mint("attacker:0", 0, 1, 50 * L_BG)
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    pool.t = 1047
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    pool.t = 1048
    assert d.he_so_cong_bo(pool, 0, 1) == 1.0
    assert [b[0] for b in d.bao_dong] == [1000, 1024]


def test_co_mot_ngay_van_tat_khi_tuong_rut_som():
    pool, d = be_co_hook(han_co=24, san_co=0)
    pid, _, _ = pool.mint("attacker:0", 0, 1, 99 * L_BG)
    pool.t = 1005
    pool.burn(pid)
    assert d.he_so_cong_bo(pool, 0, 1) == 1.0


def test_luot_that_pwrd1d_chay_va_bao_dong():
    from scenarios.quet_gd2 import danh_sach_viec, dong_ket_qua
    vu, bp, vt, sd, fs, bang, ex = next(v for v in danh_sach_viec("tdsc", seeds=1, nhanh=True)
                                        if v[1] == "pwrd1d" and v[2] == "adaptive" and v[6]["cot"]["ke_tan_cong"] == 1)
    r = dong_ket_qua(vu, bp, vt, sd, fs, bang, "f001", ex["cfg"], ex["cot"])
    assert r["bp"] == "pwrd1d" and r["pld_att"] >= 1


def bao_dong_roi_rut(sau: int, **kw) -> tuple[Pool, PWRD]:
    pool, d = be_co_hook(**kw)
    pid, _, _ = pool.mint("attacker:0", 0, 1, 99 * L_BG)
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    pool.t = 1000 + sau
    pool.burn(pid)
    return pool, d


def test_rut_sau_mot_gio_co_van_hien_du_san_24_gio():
    pool, d = bao_dong_roi_rut(1)
    for t, he in ((1001, 4.0), (1023, 4.0), (1024, 1.0), (1500, 1.0)):
        pool.t = t
        assert d.he_so_cong_bo(pool, 0, 1) == he, t
        assert d.bi_gan_co(pool, 0) is (he == 4.0), t


def test_lot_chua_rut_co_van_hien_sau_san():
    pool, d = be_co_hook()
    pool.mint("attacker:0", 0, 1, 99 * L_BG)
    for t in (1023, 1024, 1100):
        pool.t = t
        assert d.he_so_cong_bo(pool, 0, 1) == 4.0, t


def test_san_co_bang_0_tat_ngay_khi_rut():
    pool, d = bao_dong_roi_rut(1, san_co=0)
    assert d.he_so_cong_bo(pool, 0, 1) == 1.0


@pytest.mark.parametrize("rut", [False, True])
def test_han_co_24_va_san_24_hien_dung_24_gio(rut):
    pool, d = be_co_hook(han_co=24)
    pid, _, _ = pool.mint("attacker:0", 0, 1, 99 * L_BG)
    if rut:
        pool.t = 1001
        pool.burn(pid)
    pool.t = 1023
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    pool.t = 1024
    assert d.he_so_cong_bo(pool, 0, 1) == 1.0


def test_tu_defense_doc_san_co():
    assert PWRD.tu_defense({"name": "pwrd"}).san_co == 24
    assert PWRD.tu_defense({"name": "pwrd", "san_co": 0}).san_co == 0
    assert PWRD.tu_defense(BIEN_PHAP_TDSC["pwrd1d"]).san_co == 24


def loi_tang_them_ne_L27_12(victim_delay: int, san_co: float | None) -> float:
    """L27_12, pwrd, kẻ né bậc thang 4 tuần có rửa token và tường đệm, nạn nhân thích nghi, c_V gộp, arb_truoc_nn."""
    from scenarios.quet_gd2 import COT_C_V_GOP, danh_sach_viec, dong_ket_qua, ti_so_kich_ban
    vu = next(v[0] for v in danh_sach_viec("tdsc", seeds=1) if v[0]["id"] == "L27_12")
    cfg = {"khong_ke_tan_cong": False, "bg_tuoi_dau": 720, "pwr_bong": True, "arb_truoc_nn": True}
    cfg[COT_C_V_GOP] = ti_so_kich_ban(vu, "f001", cfg)
    cfg.update(_ne={"kieu": "bac_thang", "tuan": 4, "rua": True, "dem": True}, victim_delay=victim_delay)
    bp = BIEN_PHAP_TDSC["pwrd"] if san_co is None else dict(BIEN_PHAP_TDSC["pwrd"], san_co=san_co)
    r = dong_ket_qua(vu, "pwrd", "adaptive", 0, None, {"pwrd": bp}, "f001", cfg)
    return r["dc_excess"] + r["dc_farm_pnl"]


def test_loi_cua_ke_ne_khong_phu_thuoc_gio_nan_nhan_vao():
    a, b = (loi_tang_them_ne_L27_12(g, None) for g in (30, 31))
    assert abs(a - b) <= 0.05 * max(abs(a), abs(b))


def test_san_co_bang_0_loi_phu_thuoc_gio_nan_nhan_vao():
    a, b = (loi_tang_them_ne_L27_12(g, 0) for g in (30, 31))
    assert a > 500
    assert b == pytest.approx(0, abs=5)


def be_cho(cho=1) -> tuple[Pool, PWRD]:
    pool = Pool(FEE, Z0)
    pool.t = 0
    pool.mint("bg:1", -5000, 5000, L_BG)
    pool.t = 1000
    d = PWRD.tu_defense({"name": "pwrd", "cho": cho})
    pool.sau_mint = lambda pid, o, lo, hi: d.sau_mint(pool, pid, o, lo, hi)
    return pool, d


def test_cho_mac_dinh_la_0_giu_luat_cu():
    assert PWRD.tu_defense({"name": "pwrd"}).cho == 0
    pool, d = be_cho(0)
    pool.mint("attacker:0", 0, 1, 99 * L_BG)
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    d.xet_cho(pool)
    assert len(d.bao_dong) == 1


def test_cho_1_gio_chi_xet_lot_da_dung_du_lau():
    """Lot chỉ được xét khi đã đứng `cho` giờ. Bot rút trong giờ không bao giờ bị xét; tường bị gắn cờ chậm 1 giờ."""
    pool, d = be_cho()
    bot, _, _ = pool.mint("lpbot:0", 0, 4, 99 * L_BG)
    d.xet_cho(pool)
    assert d.he_so_cong_bo(pool, 0, 1) == 1.0
    pool.burn(bot)
    tuong, _, _ = pool.mint("attacker:0", 0, 1, 99 * L_BG)
    pool.t += 1
    d.xet_cho(pool)
    assert d.bao_dong == [(1001, 0, "attacker:0", tuong)]
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0 and d.he_so_cong_bo(pool, 2, 3) == 1.0
    pool.t += 1
    d.xet_cho(pool)
    assert len(d.bao_dong) == 1


def test_cho_1_gio_khong_tinh_thanh_khoan_chua_du_lau():
    """Bot dày đang đứng lúc xét không được cộng vào phần trẻ của một lệnh nạp nhỏ."""
    pool, d = be_cho()
    pool.mint("lp:nho", 0, 1, 0.5 * L_BG)
    pool.t += 1
    pool.mint("lpbot:0", 0, 4, 99 * L_BG)
    d.xet_cho(pool)
    assert d.bao_dong == []


@pytest.mark.parametrize("cho", [-1, 0.5, True])
def test_cho_sai(cho):
    with pytest.raises(ValueError):
        PWRD.tu_defense({"name": "pwrd", "cho": cho})


def test_run_pwrd_cho1_khong_bao_nham_bot_van_bat_tuong():
    from scenarios.batch import FILE_TO_HOP
    import json
    vu = next(v for v in json.loads(FILE_TO_HOP.read_text(encoding="utf-8")) if v["id"] == "L27_00")
    c = dict(cau_hinh_bien_the(vu, "f001_sau045_that"), victim_type="adaptive", arb_truoc_nn=True, bg_tuoi_dau=720)
    c["lp_bot"] = {"L": 0.1 * c["L_A"], "w": 4}
    c["defense"] = dict(BIEN_PHAP_TDSC["pwrd"], cho=1)
    m = run_frame(c, 0).attrs["meta"]
    assert m["pld_bao_dong_bot"] == 0
    assert min(t for t, _, o, _ in m["pld_bao_dong"] if o == "attacker:0") == c["t_m"] + 1
    assert not [x for x in m["pld_bao_dong"] if x[0] < c["t_m"]]


def test_meta_danh_sach_dai_khong_bi_chep_lai():
    """pandas chép sâu attrs ở mỗi lần cắt cột; danh sách báo động dài thì mỗi lượt chậm hơn mười lần."""
    from copy import deepcopy
    from scenarios.batch import FILE_TO_HOP
    import json
    vu = json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))[0]
    c = dict(cau_hinh_bien_the(vu, "f001"), defense=BIEN_PHAP_TDSC["pwrd"], bg_tuoi_dau=720)
    m = run_frame(c, 0).attrs["meta"]
    assert isinstance(m["pld_bao_dong"], list) and deepcopy(m["pld_bao_dong"]) is m["pld_bao_dong"]
    ghi = next(iter(m["pwr_ghi"].values()))
    assert isinstance(ghi, list) and deepcopy(ghi) is ghi
    assert json.loads(json.dumps(m["pld_bao_dong"])) == [list(x) for x in m["pld_bao_dong"]]

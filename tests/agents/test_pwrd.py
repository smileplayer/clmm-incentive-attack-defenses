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


def be_co_hook(ton_kho=None, han_co=None) -> tuple[Pool, PWRD]:
    pool = Pool(FEE, Z0)
    pool.t = 0
    pool.mint("bg:1", -5000, 5000, L_BG)
    pool.t = 1000
    d = PWRD(PLD(), ton_kho=ton_kho, han_co=han_co)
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
    pool.mint("lp:rong", -300, 300, 0.5 * L_BG)          # r = 0,5 < 1, q nhỏ: không gắn cờ
    assert d.he_so_cong_bo(pool, -300, 300) == 1.0
    pid, _, _ = pool.mint("attacker:0", 0, 1, 99 * L_BG)  # k = 0,99: r = 99 ≥ 3
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    assert d.he_so_cong_bo(pool, -5, 5) == 4.0            # khoảng chứa tick bị gắn cờ
    assert d.he_so_cong_bo(pool, 1, 2) == 1.0
    assert d.he_so_cong_bo(pool, -5, 0) == 1.0            # [−5, 0) không chứa tick 0
    pool.t += 500                                          # quá 1 ngày, tường vẫn đứng: cờ còn
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    pool.burn(pid)
    assert d.he_so_cong_bo(pool, 0, 1) == 1.0
    assert d.bao_dong[0][:3] == (1000, 0, "attacker:0")


def test_nhanh_ton_kho_can_ton_kho_lien_ket():
    # tường k = 0,6: r = 1,5 (≥ 1, < 3), q = 2,5 < 100 → chỉ nhánh tồn kho báo động, khi cụm có đủ token0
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
    assert L_nn(a) > 0                     # dưới PWR nạn nhân fee-chasing vẫn vào
    assert L_nn(b) < L_nn(a)               # công bố làm họ vào ít hơn


# --- lựa chọn "một ngày" (Sec. 7.5 và guide ghi cờ hiện một ngày; Đức 08/12: chạy cả hai rồi quyết sau) ---

def test_tu_defense_doc_han_co():
    assert PWRD.tu_defense({"name": "pwrd"}).han_co is None          # mặc định: đến khi tường rút
    assert PWRD.tu_defense({"name": "pwrd", "han_co": 24}).han_co == 24
    assert BIEN_PHAP_TDSC["pwrd1d"] == dict(BIEN_PHAP_TDSC["pwrd"], han_co=24)
    assert isinstance(PWR.tu_defense(BIEN_PHAP_TDSC["pwrd1d"]), PWR)  # phần PWR như pwrd
    assert ten_bien_phap(BIEN_PHAP_TDSC["pwrd1d"]) == "pwrd"


def test_co_mot_ngay_het_sau_24_gio_va_gia_han_khi_bao_dong_moi():
    pool, d = be_co_hook(han_co=24)
    pid, _, _ = pool.mint("attacker:0", 0, 1, 99 * L_BG)   # báo động lúc 1000
    pool.t = 1023
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    pool.t = 1024                                           # đủ 24 giờ: hết cờ dù tường còn
    assert d.he_so_cong_bo(pool, 0, 1) == 1.0
    pool.mint("attacker:0", 0, 1, 50 * L_BG)               # đợt tường thứ hai báo động lại: thêm 24 giờ
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    pool.t = 1047
    assert d.he_so_cong_bo(pool, 0, 1) == 4.0
    pool.t = 1048
    assert d.he_so_cong_bo(pool, 0, 1) == 1.0
    assert [b[0] for b in d.bao_dong] == [1000, 1024]


def test_co_mot_ngay_van_tat_khi_tuong_rut_som():
    pool, d = be_co_hook(han_co=24)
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

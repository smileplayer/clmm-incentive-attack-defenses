"""Kẻ né của bài TDSC (Sec. 6.2 (iii), experiment_guide E1 bước 4), dùng cho E3 của Hoàng:
ủ tường H giờ trước giờ 48 (chi phí giữ κ_h = 0,01%/giờ, model.aging_cost); nới w tick cùng thanh khoản mỗi tick;
chia 20 lot; 5 tường một tick kề nhau; rải 200 lot bụi trước tường; staircase một tick 2/4/8 tuần mà mỗi lần mint giữ
thanh khoản trẻ của tick dưới m lần thanh khoản già; staircase 4 tuần với tồn kho rửa; staircase 4 tuần rửa + đệm
100 tick mint 30 ngày trước lần mint cuối, cỡ = cận Prop. visible (c) + 10%."""
import importlib.util
import math
import os
from pathlib import Path

import pytest

from agents.evasion import KAPPA_H, cau_hinh_ne, ke_hoach_bac_thang
from defenses.pld import PLD
from scenarios.batch import cau_hinh_bien_the
from scenarios.quet_gd2 import BIEN_PHAP_TDSC
from scenarios.run import run, run_frame

_MODEL = Path(os.environ.get("TDSC_MODEL", Path(__file__).resolve().parents[3] / "tdsc_overleaf" / "code" / "model.py"))


def _model():
    if not _MODEL.exists():
        pytest.skip(f"không thấy code/model.py của bài TDSC ở {_MODEL} (đặt TDSC_MODEL)")
    spec = importlib.util.spec_from_file_location("tdsc_model", _MODEL)
    md = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(md)
    return md


def goc(**k):
    return dict(cau_hinh_bien_the({"id": "NE", "k": 0.8}, "f001"), victim_type="adaptive", bg_tuoi_dau=720, **k)


def vt_tan_cong(df):
    m = df[(df.kind == "mint") & (df.owner == "attacker:0")]
    return list(zip(m.t, m.tick_lower, m.tick_upper, m.liquidity))



def test_bac_thang_moi_lan_mint_tre_duoi_m_lan_gia():
    m, H, le = 3.0, 168, 0.98
    kh = ke_hoach_bac_thang(L_cu=1.0, L_dich=200.0, m=m, H=H, buoc=24, so_gio=4 * 168, le=le)
    for i, (t, a) in enumerate(kh):
        tre = sum(x for tt, x in kh[:i + 1] if t - tt < H)
        gia = 1.0 + sum(x for tt, x in kh[:i] if t - tt >= H)
        assert tre <= le * m * gia * (1 + 1e-12)
    assert all(t < 4 * 168 for t, _ in kh)


def test_bac_thang_khop_model_greedy():
    model = _model()
    for k in (0.9, 0.99, 0.996):
        L_dich = k / (1 - k)
        kh = ke_hoach_bac_thang(L_cu=1.0, L_dich=L_dich, m=3.0, H=168, buoc=24, so_gio=10 * 168, le=1.0)
        assert sum(a for _, a in kh) == pytest.approx(L_dich)
        assert kh[-1][0] == pytest.approx(model.greedy_stair_build(k, 3.0, 168, step=24))


def test_bac_thang_het_gio_thi_dung_o_muc_toi_da():
    kh = ke_hoach_bac_thang(L_cu=1.0, L_dich=1e6, m=3.0, H=168, buoc=24, so_gio=2 * 168, le=1.0)
    assert sum(a for _, a in kh) == pytest.approx((1 + 3.0) ** 2 - 1)



def test_u_tuong_doi_moc_va_tinh_chi_phi_giu():
    model = _model()
    c0 = goc()
    c = cau_hinh_ne(c0, "tuoi", H=168)
    assert c["t_m"] == c0["t_m"] + 168 and c["t_0"] == c0["t_0"] + 168 and c["steps"] == c0["steps"] + 168
    assert c["wall_schedule"] == [[c0["t_m"], 1.0]]
    m = run_frame(dict(c, defense=BIEN_PHAP_TDSC["pwr"]), seed=0).attrs["meta"]
    assert m["attacker_chi_phi_ne"] == pytest.approx(model.aging_cost(KAPPA_H, m["attacker_von_tuong"], 168))


def test_u_tuong_lot_gia_khi_nan_nhan_vao():
    c = cau_hinh_ne(goc(), "tuoi", H=168)
    log = run(dict(c, defense=BIEN_PHAP_TDSC["pwr"]), seed=0)
    assert all(t <= c["t_m"] - 168 for t, *_ in vt_tan_cong(log.to_frame()))


def test_noi_rong_cung_thanh_khoan_moi_tick():
    c = cau_hinh_ne(goc(), "rong", w=10)
    for t, lo, hi, L in vt_tan_cong(run_frame(c, seed=0)):
        assert hi - lo == 10
    tong = sum(L for *_, L in vt_tan_cong(run_frame(c, seed=0)))
    assert tong == pytest.approx(goc()["L_A"])


def test_chia_20_lot():
    v = vt_tan_cong(run_frame(cau_hinh_ne(goc(), "chia", n=20), seed=0))
    assert len(v) == 20 * len(goc()["wall_schedule"])
    assert len({(lo, hi) for _, lo, hi, _ in v}) == 1
    assert sum(L for *_, L in v) == pytest.approx(goc()["L_A"])


def test_nam_tuong_mot_tick_ke_nhau():
    df = run_frame(cau_hinh_ne(goc(), "nhieu", n=5), seed=0)
    v = vt_tan_cong(df)
    assert {hi - lo for _, lo, hi, _ in v} == {1}
    lo0 = int(min(lo for _, lo, _, _ in v))
    assert {lo for _, lo, _, _ in v} == set(range(lo0, lo0 + 5))
    assert df.attrs["meta"]["wall_range"] == (lo0, lo0 + 5)


def test_rai_bui_truoc_tuong():
    c = cau_hinh_ne(goc(), "bui", n=200)
    v = vt_tan_cong(run_frame(c, seed=0))
    bui = [x for x in v if x[0] == c["t_m"] - 1]
    assert len(bui) == 200 and len({(lo, hi) for _, lo, hi, _ in v}) == 1
    assert sum(L for *_, L in bui) < 1e-3 * goc()["L_A"]


def _r_tai_moi_mint(c):
    log = run(c, seed=0)
    return [x for x in log.meta["pld_bao_dong"] if x[2] == "attacker:0"], log


def test_bac_thang_2_tuan_khong_vuot_r():
    c = cau_hinh_ne(goc(), "bac_thang", tuan=2, rua=True)
    assert c["ton_kho_rua"] is True
    bao, log = _r_tai_moi_mint(dict(c, defense=BIEN_PHAP_TDSC["pwrd"]))
    assert bao == []


def test_bac_thang_4_tuan_rua_khong_dem_bi_q_bat_co_dem_thi_khong():
    bao, _ = _r_tai_moi_mint(dict(cau_hinh_ne(goc(), "bac_thang", tuan=4, rua=True), defense=BIEN_PHAP_TDSC["pwrd"]))
    assert bao
    c = cau_hinh_ne(goc(), "bac_thang", tuan=4, rua=True, dem=True)
    bao, log = _r_tai_moi_mint(dict(c, defense=BIEN_PHAP_TDSC["pwrd"]))
    assert bao == []
    df = log.to_frame()
    dem = df[(df.kind == "mint") & (df.owner == "attacker:0") & ((df.tick_upper - df.tick_lower) > 50)]
    assert len(dem) >= 1
    t_cuoi = max(t for t, lo, hi, _ in vt_tan_cong(df) if hi - lo == 1)
    assert t_cuoi - int(dem.t.max()) >= 720
    assert log.meta["attacker_von_dem"] > 0


def _tuong_va_dem(df):
    m = df[(df.kind == "mint") & (df.owner == "attacker:0")]
    rong = m.tick_upper - m.tick_lower
    return m[rong == 1], m[rong > 50]


@pytest.mark.parametrize("tuan", [5, 6])
def test_bac_thang_dai_co_dem_van_la_bac_thang_va_khong_bao_dong(tuan):
    c = cau_hinh_ne(goc(), "bac_thang", tuan=tuan, rua=True, dem=True)
    bao, log = _r_tai_moi_mint(dict(c, defense=BIEN_PHAP_TDSC["pwrd"]))
    tuong, dem = _tuong_va_dem(log.to_frame())
    assert len(tuong) >= 4
    assert tuong.liquidity.max() < 0.9 * goc()["L_A"]
    assert len(dem) >= 1
    assert bao == []


def test_dem_gia_du_H_D_o_moi_lan_mint_vuot_D():
    c = cau_hinh_ne(goc(), "bac_thang", tuan=5, rua=True, dem=True)
    log = run(dict(c, defense=BIEN_PHAP_TDSC["pwrd"]), seed=0)
    tuong, dem = _tuong_va_dem(log.to_frame())
    L_nen = log.meta.get("attacker_L_nen_tuong")
    assert L_nen and L_nen > 0
    t_dem_cuoi = int(dem.t.max())
    cong = L_nen + tuong.liquidity.cumsum()
    for t, L in zip(tuong.t, cong):
        if L >= 0.9 * 100.0 * L_nen:
            assert t - t_dem_cuoi >= 720


def test_dem_nam_duoi_gia_cong_tick_tuong():
    c = cau_hinh_ne(goc(), "bac_thang", tuan=4, rua=True, dem=True)
    log = run(dict(c, defense=BIEN_PHAP_TDSC["pwrd"]), seed=0)
    tuong, dem = _tuong_va_dem(log.to_frame())
    lo = int(tuong.tick_lower.iloc[0])
    assert set(dem.tick_lower) == {lo - 100} and set(dem.tick_upper) == {lo + 1}


def test_dong_ket_qua_nhan_ne_cho_luoi_e3():
    from scenarios.quet_gd2 import danh_sach_viec, dong_ket_qua
    vu, bp, vt, sd, fs, bang, ex = next(v for v in danh_sach_viec("tdsc", seeds=1, nhanh=True)
                                        if v[1] == "pwr" and v[2] == "adaptive" and v[6]["cot"]["ke_tan_cong"] == 1)
    r0 = dong_ket_qua(vu, bp, vt, sd, fs, bang, "f001", ex["cfg"], ex["cot"])
    r = dong_ket_qua(vu, bp, vt, sd, fs, bang, "f001", dict(ex["cfg"], _ne={"kieu": "tuoi", "H": 168}), ex["cot"])
    assert r["steps"] == r0["steps"] + 168
    assert r["chi_phi_ne"] > 0 and r0["chi_phi_ne"] == 0 and r["von_dem"] == 0

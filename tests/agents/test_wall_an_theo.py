"""Wall provider ăn theo (LP không phải kẻ tấn công, vào cùng tick tường, rút trước khi giá xuyên).

Định nghĩa từ nhãn Lu et al.: wall_providers − attackers (mint và burn trong [t_m, t_b], L = 0 lúc t_oot).
Tham số mặc định = trung vị thực nghiệm ở ket_qua/that/wall_an_theo/phan_vi.csv (434 lượt ví-vụ, 23 vụ có attacker).
Tác nhân TẮT mặc định: thiếu khóa `wall_an_theo` thì log bit-identical với bản cũ.
"""
import inspect

import numpy as np
import pandas as pd
import pytest

from agents.base import ThiTruongCoDinh
from engine import Pool, sqrt_price_at_tick
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

Z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
THEO = {"n": 3, "ty_le_L": 0.1, "tre_vao": 5, "giu": 20}


def cfg(**them) -> dict:
    c = dict(cau_hinh_bien_the({"id": "NA", "k": 0.8}, "f001"), victim_type="adaptive")
    c["wall_schedule"] = [[48, 1.0]]
    c.update(them)
    return c


def _theo(df):
    return df[df.role == "theo"]


def test_tat_mac_dinh_log_khong_doi():
    a = run_frame(cfg(), seed=0)
    b = run_frame(cfg(wall_an_theo=None), seed=0)
    c = run_frame(cfg(wall_an_theo={"n": 0}), seed=0)
    assert _theo(a).empty
    pd.testing.assert_frame_equal(a, b)
    pd.testing.assert_frame_equal(a, c)
    assert "wall_an_theo_kq" not in a.attrs["meta"]


def test_mac_dinh_lay_tu_trung_vi_du_lieu():
    from agents.wall_an_theo import MAC_DINH
    pv = pd.read_csv("ket_qua/that/wall_an_theo/phan_vi.csv").set_index("dai_luong")
    vu = pd.read_csv("ket_qua/that/wall_an_theo/theo_vu.csv")
    assert MAC_DINH["n"] == int(vu[vu.n_attacker > 0].n_theo_truoc_toot.median())
    assert MAC_DINH["ty_le_L"] == pytest.approx(pv.loc["ty_L_att_luc_vao", "p50"], rel=0.02)
    assert MAC_DINH["tre_vao"] == round(pv.loc["vao_sau_att_h", "p50"])
    assert MAC_DINH["giu"] == round(pv.loc["giu_h", "p50"])


def test_khong_biet_truoc_t0_tb():
    from agents.wall_an_theo import WallAnTheo
    ten = set(inspect.signature(WallAnTheo.__init__).parameters)
    assert not ten & {"t_0", "t_b", "t_oot", "t_rut"}
    a = _theo(run_frame(cfg(wall_an_theo=THEO, t_0=168), seed=1))
    b = _theo(run_frame(cfg(wall_an_theo=THEO, t_0=200, steps=272), seed=1))
    cot = ["t", "kind", "owner", "tick_lower", "tick_upper", "liquidity"]
    pd.testing.assert_frame_equal(a[a.kind.isin(["mint", "burn"])][cot].reset_index(drop=True),
                                  b[b.kind.isin(["mint", "burn"])][cot].reset_index(drop=True))


def test_tuong_day_them_dung_ty_le():
    df = run_frame(cfg(wall_an_theo=THEO), seed=0)
    m = df.attrs["meta"]
    mt = _theo(df)[_theo(df).kind == "mint"]
    assert mt.owner.nunique() == 3 and len(mt) == 3
    lo, hi = m["wall_range"]
    assert (mt.tick_lower == lo).all() and (mt.tick_upper == hi).all()
    assert (mt.t == 49 + THEO["tre_vao"]).all()
    np.testing.assert_allclose(mt.liquidity.sum(), 3 * 0.1 * m["L_A_eff"], rtol=1e-9)


def test_rut_truoc_khi_bi_xuyen_kich_ban_chuan():
    df = run_frame(cfg(wall_an_theo=THEO), seed=0)
    m = df.attrs["meta"]
    bu = _theo(df)[_theo(df).kind == "burn"]
    assert len(bu) == 3
    assert (bu.t == 49 + THEO["tre_vao"] + THEO["giu"]).all()
    assert (bu.t < m["t_rut"]).all()
    kq = m["wall_an_theo_kq"]
    assert all(not r["bi_xuyen"] and r["ly_do_rut"] == "giu" for r in kq)


def test_giu_lau_thi_bi_xuyen_vi_xa_cung_buoc_rut():
    """Ăn theo chỉ thấy tường giảm ở bước sau; simulator rút tường và xả trong cùng bước t_0 nên LP giữ quá t_0 bị xuyên."""
    df = run_frame(cfg(wall_an_theo=dict(THEO, giu=1000)), seed=0)
    m = df.attrs["meta"]
    kq = m["wall_an_theo_kq"]
    assert all(r["bi_xuyen"] for r in kq)
    assert all(r["t_ra"] == m["t_rut"] + 1 and r["ly_do_rut"] == "tuong_giam" for r in kq)
    assert all(r["il"] < 0 for r in kq)


def test_rut_khi_tuong_giam_duoi_nguong():
    from agents.wall_an_theo import WallAnTheo
    p = Pool(0.0001, Z0)
    p.mint("bg:1", -100, 100, 1e5)
    tt = ThiTruongCoDinh(Z0 ** 2)
    a = WallAnTheo("theo:0", ty_le_L=0.1, tre_vao=1, giu=1000, nguong_rut=0.95)
    for t in range(3):
        p.t = t
        a.act(t, p, tt)
    p.t = 3
    tuong, _, _ = p.mint("attacker:0", 0, 1, 1e8)
    for t in range(4, 8):
        p.t = t
        a.act(t, p, tt)
    assert a.t_vao == 5 and a.pid is not None
    p.burn(tuong, 0.04e8)
    p.t = 8
    a.act(8, p, tt)
    assert a.t_ra is None
    p.burn(tuong, 0.02e8)
    p.t = 9
    a.act(9, p, tt)
    assert a.t_ra == 9 and a.ly_do_rut == "tuong_giam" and not a.bi_xuyen


def test_chia_phi_theo_ty_le_L_cung_tick():
    from agents.wall_an_theo import WallAnTheo
    p = Pool(0.0001, Z0)
    p.mint("bg:1", -100, 100, 1e5)
    tt = ThiTruongCoDinh(Z0 ** 2)
    a = WallAnTheo("theo:0", ty_le_L=0.25, tre_vao=0, giu=3)
    p.t = 0
    a.act(0, p, tt)
    tuong, _, _ = p.mint("attacker:0", 0, 1, 4e8)
    p.t = 1
    a.act(1, p, tt)
    assert a.L == pytest.approx(0.25 * 4e8, rel=1e-9)
    for i in range(6):
        p.swap("farmer:0", zero_for_one=(i % 2 == 1), amount_in=50.0 if i % 2 == 0 else 50.0 / Z0 ** 2)
    f_theo = p.fees_owed(a.pid)
    f_att = p.fees_owed(tuong)
    assert f_theo[1] / f_att[1] == pytest.approx(0.25, rel=1e-6)
    assert f_theo[0] / f_att[0] == pytest.approx(0.25, rel=1e-6)
    for t in range(2, 5):
        p.t = t
        a.act(t, p, tt)
    assert a.t_ra == 4
    P = p.sqrt_price ** 2
    assert a.phi == pytest.approx(f_theo[1] + f_theo[0] * P, rel=1e-9)


def test_phi_ghi_trong_meta_khop_log():
    df = run_frame(cfg(wall_an_theo=THEO), seed=2)
    kq = df.attrs["meta"]["wall_an_theo_kq"]
    co = _theo(df)[_theo(df).kind == "collect"]
    assert sum(r["phi"] for r in kq) > 0
    assert sum(r["phi1_raw"] for r in kq) == pytest.approx(co.fee1.sum(), rel=1e-9)


def _phi(bp: dict | None, seed=3, **them):
    df = run_frame(cfg(wall_an_theo=THEO, defense=bp, **them), seed=seed)
    return df, sum(r["phi"] for r in df.attrs["meta"]["wall_an_theo_kq"])


def test_phat_rut_som_cat_phi_ty_le_giu():
    from agents.wall_an_theo import WallAnTheo
    D = 40
    p = Pool(0.0001, Z0, phat_rut_som=D)
    p.mint("bg:1", -100, 100, 1e5)
    tt = ThiTruongCoDinh(Z0 ** 2)
    a = WallAnTheo("theo:0", ty_le_L=0.25, tre_vao=0, giu=10)
    p.t = 0
    a.act(0, p, tt)
    p.mint("attacker:0", 0, 1, 4e8)
    p.t = 1
    a.act(1, p, tt)
    for i in range(6):
        p.swap("farmer:0", zero_for_one=(i % 2 == 1), amount_in=50.0 if i % 2 == 0 else 50.0 / Z0 ** 2)
    f = p.fees_owed(a.pid)
    P = p.sqrt_price ** 2
    for t in range(2, 12):
        p.t = t
        a.act(t, p, tt)
    assert a.t_ra == 11
    assert a.phi == pytest.approx((f[1] + f[0] * P) * 10 / D, rel=1e-9)
    assert a.phat == pytest.approx((f[1] + f[0] * P) * (D - 10) / D, rel=1e-9)


def test_phat_trong_kich_ban_lam_giam_phi_an_theo():
    _, khong = _phi(None)
    df, phat = _phi({"name": "phat", "cua_so": 168})
    assert phat < khong
    assert sum(r["phat"] for r in df.attrs["meta"]["wall_an_theo_kq"]) > 0


def test_tran_thap_lam_giam_phi_an_theo():
    _, khong = _phi(None)
    _, cap = _phi({"name": "cap", "ty_le": 0.25})
    assert cap < khong


def test_tra_tre_khong_cham_phi_an_theo():
    """Trả trễ chỉ dời thưởng của người mua; farmer f001 vẫn mua tới trần nên phí của ăn theo gần như không đổi,
    và ăn theo không nhận khoản thưởng nào để bị thu hồi."""
    _, khong = _phi(None)
    df, tre = _phi({"name": "delay", "D": 168, "don_vi": "token0", "chiet_khau": 0.995})
    assert tre == pytest.approx(khong, rel=1e-6)
    assert not (df[df.kind == "subsidy"].owner.str.startswith("theo:")).any()


def test_pwr_bong_gan_khoi_luong_cho_lot_an_theo():
    """PWR không phân biệt chủ: lot ăn theo trẻ-hẹp nên khối lượng khớp vào nó cũng bị tính là không đủ điều kiện
    (đo bằng PWR bóng, không áp dụng)."""
    a = run_frame(cfg(pwr_bong=True), seed=3).attrs["meta"]["pwr_giu_lai"]
    b = run_frame(cfg(pwr_bong=True, wall_an_theo=THEO), seed=3).attrs["meta"]
    assert b["pwr_giu_theo"] > 0
    assert b["pwr_giu_lai"]["tong"] - b["pwr_giu_lai"]["tuong"] > a["tong"] - a["tuong"]
    assert b["pwr_giu_lai"]["tong"] - b["pwr_giu_lai"]["tuong"] >= b["pwr_giu_theo"] * (1 - 1e-9)


def test_pwr_ap_dung_lam_mat_phi_an_theo():
    _, khong = _phi(None)
    _, pwr = _phi({"name": "pwr", "H": 168, "w_min": 10, "delta": 1.0})
    assert pwr < 0.5 * khong


def test_pwrd_ghi_bao_dong_theo_chu():
    bp = {"name": "pwrd", "H": 168, "w_min": 10, "delta": 1.0}
    m = run_frame(cfg(defense=bp, wall_an_theo=THEO), seed=3).attrs["meta"]
    so = sum(1 for _, _, o, _ in m["pld_bao_dong"] if o.startswith("theo:"))
    assert so == m["pld_bao_dong_theo"]


def test_theo_doi_dung_chu_tuong_khong_bi_nan_nhan_lon_lam_nhieu():
    """Tín hiệu rút là L của chủ tường đã phát hiện (địa chỉ công khai), không phải chủ lớn nhất lúc sau: nạn nhân
    lớn hơn tường rồi rút bớt không làm ăn theo rút."""
    from agents.wall_an_theo import WallAnTheo
    p = Pool(0.0001, Z0)
    p.mint("bg:1", -100, 100, 1e5)
    tt = ThiTruongCoDinh(Z0 ** 2)
    a = WallAnTheo("theo:0", ty_le_L=0.1, tre_vao=0, giu=1000)
    p.t = 0
    a.act(0, p, tt)
    p.mint("attacker:0", 0, 1, 1e8)
    p.t = 1
    a.act(1, p, tt)
    assert a.chu_tuong == "attacker:0" and a.pid is not None
    v, _, _ = p.mint("victim:0", 0, 1, 3e8)
    p.t = 2
    a.act(2, p, tt)
    p.burn(v, 2e8)
    p.t = 3
    a.act(3, p, tt)
    assert a.t_ra is None


def test_chi_phat_hien_vi_the_moi_khong_nham_nen_hep_cu():
    """Vị thế hẹp có từ trước (nền) không phải tường dù giá đi vào tick của nó; tường là vị thế mới mint."""
    from agents.wall_an_theo import WallAnTheo
    p = Pool(0.0001, Z0)
    p.mint("bg:1", -100, 100, 1e5)
    p.mint("bg:2", 5, 6, 1e7)
    tt = ThiTruongCoDinh(Z0 ** 2)
    a = WallAnTheo("theo:0", ty_le_L=0.1, tre_vao=0, giu=1000)
    for t in range(3):
        p.t = t
        a.act(t, p, tt)
    p.swap("bg:0", zero_for_one=False, amount_in=40.0)
    assert 5 <= p.tick
    for t in range(3, 6):
        p.t = t
        a.act(t, p, tt)
    assert a.t_phat_hien is None
    p.mint("attacker:0", p.tick, p.tick + 1, 1e9)
    p.t = 6
    a.act(6, p, tt)
    assert a.t_phat_hien == 6 and a.chu_tuong == "attacker:0"


def test_phat_hien_khi_tuong_chi_gap_doi_nen():
    """Bể có nền dày ở tick giá (vụ 0x430d_58118: L nền ≈ 0,57 L_A): tường mới ≥ nền là đủ (m_phat_hien = 2)."""
    from agents.wall_an_theo import MAC_DINH, WallAnTheo
    assert MAC_DINH["m_phat_hien"] == 2.0
    p = Pool(0.0001, Z0)
    p.mint("bg:1", -100, 100, 2.3e8)
    tt = ThiTruongCoDinh(Z0 ** 2)
    a = WallAnTheo("theo:0", ty_le_L=0.1, tre_vao=0, giu=1000)
    p.t = 0
    a.act(0, p, tt)
    p.mint("attacker:0", 0, 1, 4e8)
    p.t = 1
    a.act(1, p, tt)
    assert a.t_phat_hien == 1

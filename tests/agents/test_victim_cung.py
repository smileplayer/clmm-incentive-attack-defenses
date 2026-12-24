"""Khóa cfg `victim_cung`: tổng thanh khoản nạn nhân đi theo đường cung L = S0·(lợi suất / lợi suất gốc)^ε thay cho Lemma 4.

Lemma 4 coi LP đủ vốn để chọn cỡ tối ưu, nên khi nạn nhân ít so với tường thì khối lượng chỉ cần giảm vài phần trăm là họ rút sạch
(vụ 20: L_V = 2,5% tường, V giảm 5% là về 0). LP có vốn giới hạn và mức sàn riêng thì rút dần; ε là độ co giãn của cung.
"""
import math
from types import SimpleNamespace

import pytest

from agents.victim import VictimToanTri, l_cung, l_v_sao
from scenarios.batch import cau_hinh_bien_the
from scenarios.quet_tn_that import KIEU, cfg_kieu, kich_ban
from scenarios.run import run_frame

GOC, BT = "that_v2_2chieu_gx", "f001_sau045_that"
VU = {v["id"]: v for v in kich_ban()}


@pytest.mark.parametrize("eps", [0.5, 1.0, 2.0, 5.0])
def test_nghiem_dung_phuong_trinh_cung(eps):
    f, V, L_khac, c, S0, q = 1e-4, 3e7, 40.0, 7.0, 5.0, 1.3
    for he in (0.02, 0.3, 1.0, 4.0):
        L = l_cung(f, V * he, L_khac, c, eps, S0, q)
        assert L == pytest.approx(S0 * (f * V * he / ((L_khac + L) * c * q)) ** eps, rel=1e-9)


@pytest.mark.parametrize("k,r", [(0.25, 0.1), (0.95, 0.1), (0.6, 0.0)])
def test_o_muc_goc_thi_trung_lemma4(k, r):
    """Tại khối lượng hiệu chỉnh hai mô hình cho cùng L; dưới mức đó đường cung rút ít hơn khi ε = 1."""
    L_A, s = 100.0, 1 / math.sqrt(k) - 1
    c_goc, f = 3.0, 1e-4
    V = c_goc * L_A / k / f
    c = c_goc * (1 + r) / (k * (1 + r + s) ** 2)
    q = (1 + r + s) / (1 + r)
    assert l_v_sao(f, V, L_A * (1 + r), c) == pytest.approx(s * L_A)
    assert l_cung(f, V, L_A * (1 + r), c, 1.0, s * L_A, q) == pytest.approx(s * L_A)
    assert l_cung(f, 0.67 * V, L_A * (1 + r), c, 1.0, s * L_A, q) > l_v_sao(f, 0.67 * V, L_A * (1 + r), c)


def test_co_gian_rat_lon_thi_loi_suat_ve_muc_san():
    f, V, L_khac, c, S0, q = 1e-4, 3e7, 40.0, 7.0, 5.0, 1.0
    L = l_cung(f, V, L_khac, c, 2000.0, S0, q)
    assert f * V / (L_khac + L) == pytest.approx(c * q, rel=5e-3)


def test_khong_co_khoi_luong_thi_khong_nap():
    assert l_cung(1e-4, 0.0, 40.0, 7.0, 1.0, 5.0, 1.0) == 0.0


@pytest.mark.parametrize("ten,eps", [("_e05", 0.5), ("_e1", 1.0), ("_e2", 2.0)])
def test_kieu_luoi_mang_dung_moc_hieu_chinh(ten, eps):
    vu = VU["L27_08"]
    a, b = cfg_kieu(vu, GOC, BT), cfg_kieu(vu, GOC + ten, BT)
    x, s = b.pop("victim_cung"), 1 / math.sqrt(a["k"]) - 1
    assert a == b and KIEU[GOC + ten]["cung_eps"] == eps
    L_A = cau_hinh_bien_the(vu, BT)["L_A"]
    assert x == {"eps": eps, "S0": pytest.approx(s * L_A), "q": pytest.approx((1.1 + s) / 1.1)}


def test_khong_doi_khoa_thi_log_nhu_cu_va_sai_khoa_thi_bao_loi():
    cfg = dict(cau_hinh_bien_the(VU["L27_10"], "f001"), victim_type="adaptive")
    a, b = run_frame(dict(cfg), 1), run_frame(dict(cfg, victim_cung=None), 1)
    assert a.reset_index(drop=True).equals(b.reset_index(drop=True))
    for x in ({"eps": 0.0, "S0": 1.0, "q": 1.0}, {"eps": 1.0, "S0": 1.0}, 1):
        with pytest.raises(ValueError, match="victim_cung"):
            run_frame(dict(cfg, victim_cung=x), 0)


def test_nhom_nan_nhan_chia_deu_muc_cung():
    v = [VictimToanTri(f"victim:{i}", V=3e7, c_V=7.0) for i in range(2)]
    for x in v:
        x.cung, x.nhom = (1.0, 5.0, 1.0), v
    assert all(x.muc_tieu_L(SimpleNamespace(fee=1e-4), 3e7, 40.0, 1.0, 2) == pytest.approx(l_cung(1e-4, 3e7, 40.0, 7.0, 1.0, 5.0, 1.0) / 2) for x in v)

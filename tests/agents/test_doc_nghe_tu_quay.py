"""Đọc nhóm C: tự mua khối lượng × lịch tường × tỉ lệ nghe. Hai lịch tường cùng khóa không được trộn."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

D = Path(__file__).parents[2] / "ket_qua/gd2"


@pytest.fixture(scope="module")
def m():
    sp = importlib.util.spec_from_file_location("doc_nghe_tu_quay", D / "doc_nghe_tu_quay.py")
    x = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(x)
    return x


def dong(lt, chi=0.0, o="tat_thuong", lich=0, quay=0.0, gio=0, m_LA=1.0, s="A", vu=16, phan_tuong=0.8):
    return [dict(scenario_id=s, vu_goc=vu, o=o, lich=lich, quay=quay, gio=gio, m_LA=m_LA, seed=sd, lt=float(x), chi=chi, phan_tuong=phan_tuong)
            for sd, x in enumerate(lt)]


def test_gio_giu_them_nhu_ngay_cuoi(m):
    """Vụ 23: 102 giờ đầu bằng 0,5886 ngày cuối, 298 giờ thêm bằng ngày cuối."""
    assert m.ti_le_dot(0.5886, 102, 400, nhu_ngay_cuoi=True) == pytest.approx(0.8951, abs=2e-4)
    assert m.ti_le_dot(0.5886, 102, 400, nhu_ngay_cuoi=False) == 0.5886
    assert m.ti_le_dot(0.7, 1018, 1018, nhu_ngay_cuoi=True) == pytest.approx(0.7)


def test_phi_that_tach_theo_lich(m):
    d = pd.DataFrame(dong([100] * 4, chi=10, quay=1.0) + dong([100] * 4, chi=10, quay=1.0, lich=400) + dong([100] * 4, chi=10, quay=1.0, gio=24))
    x = m.phi_that(d, {"A": 5.0}, {(16, 0): 0.5, (16, 400): 0.9}, ve_tuong=0.5)
    chi = x[x.seed == 0].set_index(["lich", "gio"]).chi
    assert chi[0, 0] == pytest.approx(10 * 5 * 0.5 * 0.6) and chi[400, 0] == pytest.approx(10 * 5 * 0.9 * 0.6) and chi[0, 24] == pytest.approx(10 * 5 * 0.6)
    assert np.allclose(x["lt"] + x.chi, 110)


def test_toc_do_lp_lay_moc_cung_lich(m):
    """Mốc không quay của lịch thật là 0, của nuôi tường là 80: lấy nhầm lịch thì số ra khác."""
    d = pd.DataFrame(dong([0] * 4) + dong([80] * 4, lich=400) + dong([100] * 4, quay=1.0, gio=24) + dong([100] * 4, quay=1.0, gio=24, lich=400))
    x = m.theo_toc_do(d, 0.46)
    x = x[(x.quay == 1) & (x.seed == 0)].set_index("lich")["lt"]
    assert x[0] == pytest.approx(46) and x[400] == pytest.approx(80 + 0.46 * 20)
    with pytest.raises(ValueError, match="không quay"):
        m.theo_toc_do(d[~((d.quay == 0) & (d.lich == 400))], 0.46)


def test_chon_ca_co_lich_va_cach_quay_tren_seed_0_1(m):
    d = pd.DataFrame(dong([5, 5, 1, 1]) + dong([4, 4, 9, 9], lich=400) + dong([6, 6, 2, 4], quay=1.0, gio=24, lich=400) + dong([5, 5, 7, 7], quay=1.0, gio=24))
    assert m.theo_vu(d).loc[16, "tat_thuong"] == 3
    assert m.theo_vu(d[d.quay == 0]).loc[16, "tat_thuong"] == 1


def test_khoi_luong_cay_theo_quy_tac_hep(m):
    o = {"khac_24h": 30.0, "farm_24h": 70.0, "mot_chieu_24h": 5.0}
    assert m.farm_ngay(o, "34%") == 70 and m.farm_ngay(o, "2%") == 95


def test_phi_tren_thuong_chi_tren_seed_0_1(m):
    k = lambda bp, phi: [dict(scenario_id="A", bp=bp, m_LA=1.0, seed=s, phi_tuong=p) for s, p in enumerate(phi)] + [dict(scenario_id="A", bp=bp, m_LA=0.5, seed=0, phi_tuong=1e6)]
    goc = pd.DataFrame(k("khong", (30, 30, 99, 99)) + k("tat_thuong", (10, 10, 0, 0)))
    assert m.phi_tren_thuong(goc, pd.DataFrame(k("tat_thuong", (35, 35, 0, 0))))["A"] == pytest.approx(25 / 20)


def test_ten_file_dung_ten_luoi_da_chay(m):
    """34%: lượt lịch thật, mọi LP nghe đã có từ mục 18; phần còn lại nằm ở các lưới C1, C2 (đợt 2) và E1, E2 (đợt bù)."""
    w = ["E1_quay_lich_80", "E1_quay_lich_w40"], ["E1_quay_nuoi_80", "E1_quay_nuoi_w40"]
    for g, cu in ((0, "tuquay"), (24, "tuquay_gio")):
        assert m._file("34%", g, 0) == [cu, "C1_quay_lich", *w[0]]
        assert m._file("34%", g, 400) == ["C1_quay_nuoi", "C1_quay_nuoi_nghe", *w[1]]
        assert m._file("2%", g, 0) == ["C2_quay_lich", "C2_quay_lich_nghe", "E2_quay_lich_80", "E2_quay_lich_w40"]
        assert m._file("2%", g, 400) == ["C2_quay_nuoi", "C2_quay_nuoi_nghe", "E2_quay_nuoi_80", "E2_quay_nuoi_w40"]


def test_du_ba_muc_nghe_cho_hai_bien_phap_co_canh_bao(m):
    assert set(m.O) == {"khong", "tat_thuong", *(f"{b}@{s}" for b in ("tat_w40", "pwrd") for s in ("0.5", "0.8", "1"))}


def o_du(m, bo=None):
    """Mỗi ô có đủ hai lịch và ba cách mua (khong chỉ có cách không mua), trừ ô `bo`."""
    ds = [(o, c, q, g) for o in m.O for c in (0, 400) for q, g in ((0.0, 0), (1.0, 0), (1.0, 24)) if q == 0 or o != "khong"]
    return pd.DataFrame([x for o, c, q, g in ds if (o, c, q, g) != bo for x in dong([1] * 4, o=o, lich=c, quay=q, gio=g)])


def test_kiem_du_bao_o_thieu(m):
    m.kiem_du(o_du(m))
    with pytest.raises(ValueError, match="thiếu"):
        m.kiem_du(o_du(m, bo=("tat_w40@0.8", 400, 1.0, 24)))
    with pytest.raises(ValueError, match="thiếu"):
        m.kiem_du(pd.concat([o_du(m), o_du(m).iloc[:1]]))


def test_dat_luat_doc_can_ca_ba_muc_nghe(m):
    """Chỉ được viết "hơn bỏ thưởng" khi cận dưới > 0 ở cả ba mức nghe."""
    assert m.dat_luat([dict(lo=0.1), dict(lo=2.0), dict(lo=5.0)])
    assert not m.dat_luat([dict(lo=-0.1), dict(lo=2.0), dict(lo=5.0)]) and not m.dat_luat([dict(lo=1.0), dict(lo=0.0), dict(lo=5.0)])

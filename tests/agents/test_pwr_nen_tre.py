"""PWR khi một phần thanh khoản nền quanh tường là vị thế trẻ và hẹp (đo ở ket_qua/that/phan_ung_lp/nen_tre_hep.csv)."""
import pandas as pd
import pytest

from defenses.pwr import PWR
from engine import Pool, sqrt_price_at_tick
from scenarios import quet_vu_that as q

Z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25


def _be(lo, hi, L=1e6):
    p = Pool(0.0001, Z0)
    p.mint("bg:1", lo, hi, L)
    for st in p._positions.values():
        st.t_mint = p.t - 720
    return p


def _pi(p, x):
    w = PWR()
    w.nen_tre_hep = x
    return w._nap(p).Y(0) / 1e6


@pytest.mark.parametrize("x", [0.0, 0.4, 1.0])
def test_phan_nen_tre_hep_bi_giu_thuong(x):
    assert _pi(_be(0, 10), x) == pytest.approx(x)


def test_mac_dinh_nen_van_la_vi_the_cu():
    assert PWR().nen_tre_hep == 0.0


def test_nen_o_xa_tuong_khong_doi():
    w = PWR()
    w.nen_tre_hep = 1.0
    assert w._nap(_be(30, 100)).Y(50) == 0


def test_vi_the_khac_khong_bi_doi():
    p = Pool(0.0001, Z0)
    p.mint("victim:0", 0, 60, 1e6)
    assert _pi(p, 1.0) == 0


def test_moi_vu_lay_dung_so_do():
    d = pd.read_csv(q.FILE_NEN).set_index("vu_id").giu_khac_tre_hep
    for v in q.danh_sach_vu(1.01, tham_so="swap", tuong_that=True):
        x = q.cfg_chung(v, "int_nhanh", True, False, True, True)["bg_tre_hep"]
        assert x == pytest.approx(min(d[v["id"][3:]], 1.0)) and 0.7 < x <= 1


def test_khong_tuong_that_thi_khong_co_khoa():
    v = q.danh_sach_vu(0.99, tham_so="swap")[0]
    assert "bg_tre_hep" not in q.cfg_chung(v, "int_nhanh", True, False, True, False)


def test_run_dua_khoa_vao_pwr(monkeypatch):
    import scenarios.run as r
    thay = []
    goc = PWR._duyet

    def ghi(self, pool):
        thay.append(self.nen_tre_hep)
        return goc(self, pool)
    monkeypatch.setattr(PWR, "_duyet", ghi)
    from scenarios.quet_gd2 import cau_hinh_bien_the
    from scenarios.quet_tn_that import kich_ban
    for dn, bong in (({"name": "pwr"}, False), (None, True)):
        thay.clear()
        c = dict(cau_hinh_bien_the(kich_ban()[0], "f001"), defense=dn, pwr_bong=bong, bg_tre_hep=0.7, victim_type="adaptive", steps=60)
        r.run_frame(c, 0) if hasattr(r, "run_frame") else r.run(c, 0)
        assert thay and set(thay) == {0.7}

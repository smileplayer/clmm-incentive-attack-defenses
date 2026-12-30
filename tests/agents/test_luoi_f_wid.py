"""Lưới --F_wid: phí theo độ rộng với kẻ tấn công chọn cỡ tường. Mỗi việc phải là đúng việc của --tdsc_wid (lượt có kẻ tấn công) thêm
hệ số cỡ tường, nên cỡ 1 phải ra đúng từng số của --tdsc_wid."""
import csv

import pytest

from scenarios import quet_gd2
from scenarios.quet_gd2 import LOAI_VICTIM, chay, danh_sach_viec


def test_moi_viec_la_viec_tdsc_wid_co_ke_tan_cong_them_co_tuong(monkeypatch):
    monkeypatch.setattr(quet_gd2, "M_LA_F_PWR", [0.1, 1.0])
    goc = [v for v in danh_sach_viec("tdsc_wid", seeds=2) if v[6]["cot"]["ke_tan_cong"] == 1]
    viec = danh_sach_viec("F_wid", seeds=2)
    assert len(viec) == 2 * len(goc)
    for m in (0.1, 1.0):
        cung = [v for v in viec if v[0]["_m_LA"] == m]
        assert [({k: x for k, x in v[0].items() if k != "_m_LA"}, *v[1:4], v[6]) for v in cung] == [(*v[:4], v[6]) for v in goc]


def test_moi_bien_phap_du_moi_co_tuong():
    viec = danh_sach_viec("F_wid", seeds=1)
    co = {}
    for vu, bp, vt, *_ in viec:
        co.setdefault((vu["id"], bp, vt), []).append(vu["_m_LA"])
    assert all(x == quet_gd2.M_LA_F_PWR for x in co.values())
    assert len({k[1] for k in co}) == 16 and {k[2] for k in co} == set(LOAI_VICTIM)


@pytest.fixture
def mot_o(monkeypatch):
    import scenarios.quet_gd3 as g3
    monkeypatch.setattr(g3, "ALPHA", [2.0])
    monkeypatch.setattr(g3, "W0", [10])
    monkeypatch.setattr(quet_gd2, "M_LA_F_PWR", [0.1, 1.0])


def _doc(f):
    with f.open(encoding="utf-8") as h:
        return list(csv.DictReader(h))


def test_chay_ghi_du_khoa_va_co_1_khop_tdsc_wid(tmp_path, mot_o):
    a, b = tmp_path / "f.csv", tmp_path / "wid.csv"
    chay(1, a, nhanh=True, bien_the="f001", F_wid=True)
    chay(1, b, nhanh=True, bien_the="f001", tdsc_wid=True)
    f, w = _doc(a), [r for r in _doc(b) if r["ke_tan_cong"] == "1"]
    assert len(f) == 2 * 2 * 2 * len(LOAI_VICTIM)
    khoa = ("scenario_id", "bp", "victim_type", "seed")
    mot = {tuple(r[k] for k in khoa): r for r in f if float(r["m_LA"]) == 1.0}
    assert len(mot) == len(w)
    for r in w:
        x = mot[tuple(r[k] for k in khoa)]
        assert {k: x[k] for k in ("dc_excess", "victim_loss_full", "vol_farmer", "do_sap", "alpha", "w0")} == \
               {k: r[k] for k in ("dc_excess", "victim_loss_full", "vol_farmer", "do_sap", "alpha", "w0")}
    chay(1, a, nhanh=True, bien_the="f001", F_wid=True)
    assert len(_doc(a)) == len(f)


def test_chi_nhan_ho_bien_the_f001(tmp_path):
    with pytest.raises(ValueError, match="f001"):
        chay(1, tmp_path / "x.csv", nhanh=True, bien_the="goc", F_wid=True)


def test_lenh_ngan_dung_nen_chuan_va_ten_file(monkeypatch):
    goi = {}
    monkeypatch.setattr(quet_gd2, "chay", lambda *a, **k: goi.update(a=a, k=k))
    monkeypatch.setattr(quet_gd2, "M_LA_F_PWR", quet_gd2.M_LA_F_PWR)
    quet_gd2.main(["--F_wid", "--seeds", "3", "--m_LA", "0.05,1"])
    assert goi["k"]["F_wid"] is True and quet_gd2.M_LA_F_PWR == [0.05, 1.0]
    assert goi["a"][1].name == "tomtat_Fwid_f001_sau045_that_s5_cVgop_at_2chieu_gx.csv"
    assert "f001_sau045_that_s5" in goi["a"] or goi["k"].get("bien_the") == "f001_sau045_that_s5"

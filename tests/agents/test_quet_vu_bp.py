"""Tùy chọn --bp của scenarios/quet_vu_that.py: chọn riêng một số biện pháp (ví dụ pwr, pwrd, pwrd1d), mặc định như cũ."""
import pandas as pd
import pytest


def _gia(monkeypatch, bat):
    import scenarios.quet_vu_that as q
    monkeypatch.setattr(q, "danh_sach_vu", lambda k_max=0.99, min_=False, **kw: [
        {"id": "A", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.5},
        {"id": "B", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.6}])

    def gia(vu, bp, vt, sd, fs, bang, bien_the, cfg_them=None, cot_them=None):
        bat.append((vu["id"], bp, vt, sd))
        return {"scenario_id": vu["id"], "bp": bp, "victim_type": vt, "seed": sd, "x": sd}

    monkeypatch.setattr(q, "dong_ket_qua", gia)
    return q


def test_mac_dinh_van_chay_du_bien_phap(monkeypatch, tmp_path):
    bat = []
    q = _gia(monkeypatch, bat)
    q.chay(1, tmp_path / "v.csv", pwr=True)
    assert {b for _, b, _, _ in bat} == set(q.BP_VU_PWR)
    bat.clear()
    q.chay(1, tmp_path / "w.csv")
    assert {b for _, b, _, _ in bat} == set(q.BP_VU)


def test_bp_chon_rieng_ba_bien_phap_pwr(monkeypatch, tmp_path):
    bat = []
    q = _gia(monkeypatch, bat)
    q.chay(2, tmp_path / "v.csv", pwr=True, bp=["pwr", "pwrd", "pwrd1d"])
    assert {b for _, b, _, _ in bat} == {"pwr", "pwrd", "pwrd1d"}
    assert len(bat) == 2 * 3 * 2 * 2
    d = pd.read_csv(tmp_path / "v.csv")
    assert set(d.bp) == {"pwr", "pwrd", "pwrd1d"} and len(d) == len(bat)


def test_bp_giu_thu_tu_nguoi_dung_va_bo_trung(monkeypatch, tmp_path):
    bat = []
    q = _gia(monkeypatch, bat)
    q.chay(1, tmp_path / "v.csv", pwr=True, bp=["pwrd", "khong", "pwrd"])
    thu_tu = []
    for _, b, _, _ in bat:
        if b not in thu_tu:
            thu_tu.append(b)
    assert thu_tu == ["pwrd", "khong"] and len(bat) == 2 * 2 * 2


def test_bp_la_bao_loi_ro(monkeypatch, tmp_path):
    q = _gia(monkeypatch, [])
    with pytest.raises(ValueError, match="pwrdd"):
        q.chay(1, tmp_path / "v.csv", pwr=True, bp=["khong", "pwrdd"])
    assert not (tmp_path / "v.csv").exists()


def test_bp_pwr_can_co_pwr(monkeypatch, tmp_path):
    q = _gia(monkeypatch, [])
    with pytest.raises(ValueError, match="--pwr"):
        q.chay(1, tmp_path / "v.csv", bp=["pwr"])
    q.chay(1, tmp_path / "w.csv", bp=["khong", "cap50"])
    assert set(pd.read_csv(tmp_path / "w.csv").bp) == {"khong", "cap50"}


def test_bp_noi_tiep_khong_chay_lai_luot_da_co(monkeypatch, tmp_path):
    bat = []
    q = _gia(monkeypatch, bat)
    q.chay(1, tmp_path / "v.csv", pwr=True, bp=["pwr"])
    n = len(bat)
    q.chay(1, tmp_path / "v.csv", pwr=True, bp=["pwr", "pwrd"])
    assert len(bat) - n == 2 * 2
    assert {b for _, b, _, _ in bat[n:]} == {"pwrd"}


def test_bp_ket_hop_nhanh_va_chia(monkeypatch, tmp_path):
    bat = []
    q = _gia(monkeypatch, bat)
    q.chay(5, tmp_path / "v.csv", nhanh=True, pwr=True, bp=["pwrd", "pwrd1d"])
    assert {b for _, b, _, _ in bat} == {"pwrd", "pwrd1d"} and {s for *_, s in bat} == {0}
    bat.clear()
    q.chay(1, tmp_path / "c.csv", pwr=True, bp=["pwr", "pwrd"], phan=(0, 2))
    q.chay(1, tmp_path / "c.csv", pwr=True, bp=["pwr", "pwrd"], phan=(1, 2))
    assert len(bat) == 2 * 2 * 2 and len(set(bat)) == len(bat)


def test_dong_lenh_bp_cach_nhau_dau_phay(monkeypatch, tmp_path):
    bat = []
    q = _gia(monkeypatch, bat)
    out = tmp_path / "v.csv"
    q.main(["--min", "--pwr", "--bp", "pwr, pwrd,pwrd1d", "--seeds", "1", "--out", str(out)])
    assert {b for _, b, _, _ in bat} == {"pwr", "pwrd", "pwrd1d"}
    assert set(pd.read_csv(out).bp) == {"pwr", "pwrd", "pwrd1d"}
    bat.clear()
    q.main(["--pwr", "--seeds", "1", "--out", str(tmp_path / "w.csv")])
    assert {b for _, b, _, _ in bat} == set(q.BP_VU_PWR)


def test_ten_file_khong_doi_khi_co_bp(monkeypatch, tmp_path):
    import scenarios.quet_vu_that as q
    assert q.ten_file(True, "swap", False, True, True, True) == "kich_ban_vu_min_swap_lu_dong_pwr.csv"

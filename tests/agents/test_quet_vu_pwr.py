"""Cờ --pwr của scenarios/quet_vu_that.py: thêm pwr, pwrd, pwrd1d cho thí nghiệm E7 (histCutLoss).

Đơn vị thời gian: ở chế độ --min engine vẫn đếm pool.t theo giờ, mỗi giờ chạy buoc_con vòng con; nên H, han_co, H_D,
bg_tuoi_dau giữ nguyên số giờ, không nhân 60.
"""
import math
from types import SimpleNamespace

import pandas as pd
import pytest

MEP = [0, 10, 100, 887272]


def _vu(min_=False):
    from scenarios.quet_vu_that import cau_hinh_vu
    r = SimpleNamespace(vu_id="thu", k=0.5, sap_400=-0.3, gio_tuong=30.0, farm_24h=0.002)
    nen = dict(mep=MEP, nen_xa=[5e-4, 5e-4, 1e-5], nen_kia=[5e-4, 5e-4, 1e-5])
    return cau_hinh_vu(r, nen, min_=min_)


def _gia(monkeypatch, bat=None):
    import scenarios.quet_vu_that as q
    monkeypatch.setattr(q, "danh_sach_vu", lambda k_max=0.99, min_=False: [
        {"id": "A", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.5},
        {"id": "B", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.6}])

    def gia(vu, bp, vt, sd, fs, bang, bien_the, cfg_them=None, cot_them=None):
        if bat is not None:
            bat.append((vu["id"], bp, vt, sd, bang, dict(cfg_them or {})))
        return {"scenario_id": vu["id"], "bp": bp, "victim_type": vt, "seed": sd, "x": sd}

    monkeypatch.setattr(q, "dong_ket_qua", gia)
    return q


def test_khong_bat_pwr_danh_sach_bien_phap_y_nhu_cu():
    import scenarios.quet_vu_that as q
    assert list(q.BP_VU) == ["khong", "cap50", "cap25", "cap05", "delay168", "warn15", "warn40", "dyncap"]
    assert list(q.BP_VU_PWR) == list(q.BP_VU) + ["pwr", "pwrd", "pwrd1d"]


def test_ba_bien_phap_pwr_dung_cau_hinh_bai_tdsc():
    from scenarios.quet_gd2 import BIEN_PHAP_TDSC
    from scenarios.quet_vu_that import BP_VU_PWR
    for k in ("pwr", "pwrd", "pwrd1d"):
        assert BP_VU_PWR[k] == BIEN_PHAP_TDSC[k]
    assert BP_VU_PWR["pwr"] == {"name": "pwr", "H": 168, "w_min": 10, "delta": 1.0}
    assert BP_VU_PWR["pwrd1d"]["han_co"] == 24


def test_che_do_min_giu_don_vi_gio_khong_nhan_60(monkeypatch, tmp_path):
    from defenses.pwr import PWR
    from defenses.pwrd import PWRD
    bat = []
    q = _gia(monkeypatch, bat)
    q.chay(1, tmp_path / "v.csv", min_=True, pwr=True)
    thu = {bp: (bang, cfg) for _, bp, _, _, bang, cfg in bat}
    assert thu["pwr"][0]["pwr"]["H"] == 168 and thu["pwr"][0]["pwrd1d"]["han_co"] == 24
    assert PWR.tu_defense(thu["pwr"][0]["pwr"]).H == 168
    pwrd = PWRD.tu_defense(thu["pwrd"][0]["pwrd"])
    assert pwrd.pld.H == 168 and pwrd.pld.H_D == 720 and pwrd.han_co is None
    assert PWRD.tu_defense(thu["pwrd1d"][0]["pwrd1d"]).han_co == 24
    assert thu["pwr"][1]["bg_tuoi_dau"] == 720


def test_engine_min_dem_pool_t_theo_gio():
    from scenarios.batch import cau_hinh_bien_the
    from scenarios.run import run_frame
    vu = _vu(min_=True)
    assert vu["buoc_con"] > 1
    df = run_frame(cau_hinh_bien_the(vu, "f001"), 0)
    assert df.t.max() == vu["steps"] - 1


def test_bg_tuoi_dau_chi_dat_khi_bat_pwr_va_cho_moi_bien_phap(monkeypatch, tmp_path):
    bat = []
    q = _gia(monkeypatch, bat)
    q.chay(1, tmp_path / "v.csv", pwr=True)
    assert {bp for _, bp, *_ in bat} == set(q.BP_VU_PWR)
    assert all(c.get("bg_tuoi_dau") == 720 and c.get("pwr_bong") is True for *_, c in bat)
    assert all(b is q.BP_VU_PWR_H for _, _, _, _, b, _ in bat)
    bat.clear()
    q.chay(1, tmp_path / "w.csv")
    assert {bp for _, bp, *_ in bat} == set(q.BP_VU)
    assert all("bg_tuoi_dau" not in c and "pwr_bong" not in c for *_, c in bat)


def test_ten_file_co_duoi_pwr():
    from scenarios.quet_vu_that import ten_file
    assert ten_file() == "kich_ban_vu.csv"
    assert ten_file(min_=True, tham_so="swap", c_V_gop=True, theo_lu=True, dong_sau=True) == "kich_ban_vu_min_swap_cVgop_lu_dong.csv"
    assert ten_file(min_=True, pwr=True) == "kich_ban_vu_min_pwr.csv"
    assert ten_file(min_=True, theo_lu=True, pwr=True, nhanh=True) == "kich_ban_vu_min_lu_pwr_nhanh.csv"


def test_noi_tiep_khac_loai_pwr_bao_loi(monkeypatch, tmp_path):
    q = _gia(monkeypatch)
    out = tmp_path / "v.csv"
    q.chay(1, out)
    with pytest.raises(ValueError, match="pwr"):
        q.chay(1, out, pwr=True)
    out2 = tmp_path / "p.csv"
    q.chay(1, out2, pwr=True)
    with pytest.raises(ValueError, match="pwr"):
        q.chay(1, out2)
    with pytest.raises(ValueError, match="pwr"):
        q.chay(1, out2, phan=(0, 2))


def test_chia_va_gop_van_dung_voi_pwr(monkeypatch, tmp_path):
    q = _gia(monkeypatch)
    out = tmp_path / "v.csv"
    for i in range(3):
        q.chay(2, out, phan=(i, 3), pwr=True)
    n = q.gop(out)
    d = pd.read_csv(out)
    assert n == len(d) == 2 * len(q.BP_VU_PWR) * 2 * 2 and not d.duplicated(q.KHOA).any()
    assert set(d.bp) == set(q.BP_VU_PWR) and (d.pwr == 1).all()
    for i in range(3):
        q.chay(2, out, phan=(i, 3), pwr=True)
    assert q.gop(out) == n


def test_thuc_te_khong_khong_doi_va_pwr_co_so_lieu():
    from scenarios.quet_gd2 import dong_ket_qua
    from scenarios.quet_vu_that import BP_VU_PWR, CFG_PWR
    vu = _vu(min_=False)
    them = {"engine": "int_nhanh"}
    a = dong_ket_qua(vu, "khong", "omniscient", 0, None, BP_VU_PWR, "f001", cfg_them=dict(them))
    b = dong_ket_qua(vu, "khong", "omniscient", 0, None, BP_VU_PWR, "f001", cfg_them={**them, **CFG_PWR})
    assert a["victim_loss_full"] == pytest.approx(b["victim_loss_full"], rel=1e-12) and a["dc_loi_them"] == pytest.approx(b["dc_loi_them"], rel=1e-12)
    r = dong_ket_qua(vu, "pwrd", "omniscient", 0, None, BP_VU_PWR, "f001", cfg_them={**them, **CFG_PWR})
    assert not math.isnan(r["pld_att"]) and not math.isnan(r["pwr_giu_tong"])


def test_meta_nhe_khong_sao_chep_danh_sach_bao_dong_va_ket_qua_khong_doi():
    import copy

    import scenarios.quet_gd2 as g
    from scenarios.quet_vu_that import BP_VU_PWR, CFG_PWR, chay_nhe_meta
    vu = _vu(min_=False)
    them = {"engine": "int_nhanh", **CFG_PWR}
    goc = g.run_frame
    cu = g.dong_ket_qua(vu, "pwrd", "omniscient", 0, None, BP_VU_PWR, "f001", cfg_them=dict(them))
    with chay_nhe_meta():
        assert g.run_frame is not goc
        df = g.run_frame(g.cau_hinh_bien_the(vu, "f001") | {"defense": BP_VU_PWR["pwrd"], "engine": "int_nhanh", **CFG_PWR}, 0)
        ds = df.attrs["meta"]["pld_bao_dong"]
        assert copy.deepcopy(df.attrs)["meta"]["pld_bao_dong"] is ds
        moi = g.dong_ket_qua(vu, "pwrd", "omniscient", 0, None, BP_VU_PWR, "f001", cfg_them=dict(them))
    assert g.run_frame is goc
    assert {k: v for k, v in cu.items() if isinstance(v, float) and not math.isnan(v)} == \
        {k: v for k, v in moi.items() if isinstance(v, float) and not math.isnan(v)}

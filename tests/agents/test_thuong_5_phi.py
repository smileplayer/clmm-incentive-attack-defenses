"""Cờ `--thuong_5_phi` của lưới 8 vụ thật: phần thưởng bằng 5 lần phí một lượt thay cho 4 lần, mọi thứ khác giữ nguyên."""
import sys

import pandas as pd
import pytest

import scenarios.quet_tn_that as tn
import scenarios.quet_vu_that as q
from scenarios.batch import cau_hinh_bien_the

VU = [{"id": "A", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.5}]


@pytest.mark.parametrize("ten, lan", [("f001", 4), ("f001_s5", 5)])
def test_muc_thuong_tinh_theo_phi(ten, lan):
    cfg = cau_hinh_bien_the({"id": "A", "k": 0.5}, ten)
    assert cfg["fee"] == pytest.approx(1e-4)
    assert cfg["sigma"] / cfg["fee"] == pytest.approx(lan)


@pytest.mark.parametrize("nen", ["f001", "f001_sau045_that"])
def test_chi_khac_muc_thuong(nen):
    goc, moi = (cau_hinh_bien_the({"id": "A", "k": 0.5}, t) for t in (nen, f"{nen}_s5"))
    assert moi["sigma"] == pytest.approx(goc["sigma"] * 5 / 4)
    assert {k for k in goc.keys() | moi.keys() if goc.get(k) != moi.get(k)} == {"sigma", "bien_the"}


def test_ten_file():
    goc = dict(min_=True, tham_so="swap", tuong_that=True, moc_ben=True, nen_truoc=True)
    assert q.ten_file(**goc, hai_chieu=True, thuong_5=True) == q.ten_file(**goc, hai_chieu=True).replace(".csv", "_s5.csv")
    assert q.ten_file(**goc, thuong_5=True, nhanh=True) == q.ten_file(**goc).replace(".csv", "_s5_nhanh.csv")


@pytest.fixture
def ghi_bien_the(monkeypatch):
    thay = {"mot": [], "ti_so": []}
    monkeypatch.setattr(q, "danh_sach_vu", lambda *a, **k: VU)

    def mot(vu, bp, vt, sd, _, bang, ten, cfg_them=None, cot_them=None):
        thay["mot"].append(ten)
        return {"scenario_id": vu["id"], "bp": bp, "victim_type": vt, "seed": sd, **(cot_them or {})}, None

    monkeypatch.setattr(tn, "luot_kem_doi_chung", mot)
    monkeypatch.setattr(q, "ti_so_kich_ban", lambda vu, ten, cfg: thay["ti_so"].append(ten) or 1.0)
    return thay


@pytest.mark.parametrize("bat, ten", [(False, "f001"), (True, "f001_s5")])
def test_luot_chay_va_ti_so_c_V_cung_muc_thuong(ghi_bien_the, tmp_path, bat, ten):
    out = tmp_path / "a.csv"
    q.chay(1, out, min_=True, tham_so="swap", tuong_that=True, bp=["khong"], c_V_gop=True, thuong_5=bat)
    assert set(ghi_bien_the["mot"]) == {ten} == set(ghi_bien_the["ti_so"])
    assert ("thuong_5_phi" in pd.read_csv(out).columns) is bat


def test_khong_noi_tiep_file_khac_muc_thuong(ghi_bien_the, tmp_path):
    co = dict(min_=True, tham_so="swap", tuong_that=True, bp=["khong"])
    for dau, sau in ((True, False), (False, True)):
        out = tmp_path / f"{dau}.csv"
        q.chay(1, out, **co, thuong_5=dau)
        with pytest.raises(ValueError, match="thuong_5_phi"):
            q.chay(1, out, **co, thuong_5=sau)


@pytest.mark.parametrize("them, ten", [([], "f001"), (["--thuong_5_phi"], "f001_s5")])
def test_do_h_cung_muc_thuong(monkeypatch, tmp_path, them, ten):
    nhan = {}
    monkeypatch.setattr(q, "danh_sach_vu", lambda *a, **k: VU)
    monkeypatch.setattr(q, "ghi_h", lambda out, viec, n: nhan.update(viec))
    monkeypatch.setattr(sys, "argv", ["q", "--min", "--tham_so", "swap", "--c_V_gop", "--tuong_that", "--do_h", "1", "--out", str(tmp_path / "a.csv"), *them])
    q.main()
    assert nhan["A"][1] == ten

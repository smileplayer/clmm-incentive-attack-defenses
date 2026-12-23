"""Bị ngắt đúng lúc đang ghi một dòng CSV: dòng cụt phải chạy lại, không được coi là đã xong, không dính vào dòng sau."""
import csv

import pytest

from scenarios import quet_gd2, quet_vu_that as q
from scenarios import tim_kiem_tan_cong as tk
from scenarios.ghi_csv import cat_dong_cut, doc_dong_du
from scenarios.quet_gd2 import KHOA_F, chay
from tests.agents.test_pwr_tuong_H import _gia_vu, gia_dong


def _doc(f):
    with open(f, encoding="utf-8", newline="") as fh:
        return list(csv.reader(fh))


@pytest.mark.parametrize("noi_dung,con", [
    (b"a,b\n1,2\n3,4\n", b"a,b\n1,2\n3,4\n"), (b"a,b\r\n1,2\r\n3,", b"a,b\r\n1,2\r\n"),
    (b"a,b\n1,2\n3,4", b"a,b\n1,2\n"), (b"a,b", b""), (b"", b"")])
def test_bo_dung_dong_cuoi_chua_xuong_dong(tmp_path, noi_dung, con):
    f = tmp_path / "x.csv"
    f.write_bytes(noi_dung)
    assert doc_dong_du(f).encode() == con
    assert f.read_bytes() == noi_dung
    cat_dong_cut(f)
    assert f.read_bytes() == con


def test_file_chua_co(tmp_path):
    assert doc_dong_du(tmp_path / "khong_co.csv") == ""
    cat_dong_cut(tmp_path / "khong_co.csv")
    assert not (tmp_path / "khong_co.csv").exists()


@pytest.mark.parametrize("bo", [3, 1, 25])
def test_vu_that_chay_lai_dong_cut(monkeypatch, tmp_path, bo):
    _gia_vu(monkeypatch, [])
    mot, hai = tmp_path / "mot.csv", tmp_path / "hai.csv"
    q.chay(2, mot)
    q.chay(2, hai)
    hai.write_bytes(hai.read_bytes()[:-bo])
    q.chay(2, hai)
    assert _doc(hai) == _doc(mot)


def test_vu_that_dong_cut_o_phan_khac_khong_bi_dem_va_khong_bi_sua(monkeypatch, tmp_path):
    _gia_vu(monkeypatch, [])
    mot, out = tmp_path / "mot.csv", tmp_path / "o.csv"
    q.chay(2, mot)
    q.chay(2, out, phan=(0, 2))
    p0 = q.file_phan(out, 0)
    p0.write_bytes(p0.read_bytes()[:-3])
    cut = p0.read_bytes()
    q.chay(2, out, phan=(1, 2))
    assert p0.read_bytes() == cut
    du = len(_doc(mot)) - 1
    assert q.gop(out) == du - 1
    out.unlink()
    q.chay(2, out, phan=(0, 2))
    assert q.gop(out) == du
    khoa = lambda f: sorted(d[:4] for d in _doc(f)[1:])
    assert khoa(out) == khoa(mot)


@pytest.mark.parametrize("bo", [3, 1, 25])
def test_luoi_gd2_chay_lai_dong_cut(gia_dong, tmp_path, bo):
    mot, hai = tmp_path / "mot.csv", tmp_path / "hai.csv"
    for f in (mot, hai):
        chay(2, f, nhanh=True, bien_the="f001", F_pwr=True)
    hai.write_bytes(hai.read_bytes()[:-bo])
    chay(2, hai, nhanh=True, bien_the="f001", F_pwr=True)
    assert _doc(hai) == _doc(mot)


def test_gop_luoi_gd2_bo_dong_cut(gia_dong, tmp_path):
    out = tmp_path / "o.csv"
    for i in range(2):
        chay(2, out, nhanh=True, bien_the="f001", F_pwr=True, chia=(i, 2))
    n = sum(len(_doc(quet_gd2.file_phan(out, i))) - 1 for i in range(2))
    p0 = quet_gd2.file_phan(out, 0)
    p0.write_bytes(p0.read_bytes()[:-3])
    assert quet_gd2.gop(out, KHOA_F) == n - 1


@pytest.mark.parametrize("ten", ["tham_so", "kiem"])
def test_hop_den_chay_lai_dong_cut(monkeypatch, tmp_path, ten):
    monkeypatch.setattr(tk, "muc_tieu", lambda vu, bp, victim, th, seeds=None, *a: th["m"])
    monkeypatch.setattr(tk, "dong_ket_qua", lambda vu, bp, vt, sd, **k: {
        "scenario_id": vu["id"], "bp": bp, "victim_type": vt, "seed": sd, "dc_excess": 1.0, "dc_farm_pnl": 2.0})
    vu = [{"id": "A", "t_0": 1}, {"id": "B", "t_0": 1}]
    a = (3, tmp_path, "", None, ["khong"], ["adaptive"], [0], [10, 11])
    tk.chay(*a, ds_vu=vu)
    f = tmp_path / f"{ten}.csv"
    du = _doc(f)
    f.write_bytes(f.read_bytes()[:-3])
    tk.chay(*a, ds_vu=vu)
    bo_giay = lambda ds: [[x for c, x in zip(du[0], d) if c != "giay"] for d in ds]
    assert bo_giay(_doc(f)) == bo_giay(du)

"""Lưới của bài (`scenarios.quet_gd2`) nhận hai cờ đã có ở lưới tác nhân sát thật: `--farmer_hai_chieu` và `--gia_ngoai_luc_xa`."""
import csv
import sys
from pathlib import Path

import pytest

from scenarios import quet_gd2

CO = ("farmer_hai_chieu", "gia_ngoai_luc_xa")


@pytest.fixture
def ghi(monkeypatch):
    nhan, ti = [], []

    def gia(vu, bp, vt, sd, fs, bang, bien_the, cfg_them=None, cot_them=None):
        nhan.append((dict(cfg_them or {}), dict(cot_them or {})))
        return {"scenario_id": vu["id"], "bp": bp, "victim_type": vt, "seed": sd, "vol_farmer": 1.0, "phi_tuong": 2.0, **(cot_them or {})}

    monkeypatch.setattr(quet_gd2, "dong_ket_qua", gia)
    monkeypatch.setattr(quet_gd2, "ti_so_kich_ban", lambda vu, bt="goc", cfg=None: ti.append(dict(cfg or {})) or 1.7)
    return nhan, ti


def cot(p):
    with Path(p).open(encoding="utf-8", newline="") as f:
        return next(csv.reader(f))


@pytest.mark.parametrize("che", [{"tdsc": True}, {"ne": True}, {"F_pwr": True}])
@pytest.mark.parametrize("co", [(CO[0],), (CO[1],), CO])
def test_moi_luot_va_ti_so_c_V_co_khoa(tmp_path, ghi, che, co):
    nhan, ti = ghi
    quet_gd2.chay(1, tmp_path / "a.csv", nhanh=True, bien_the="f001", c_V_gop=True, them_co=co, **che)
    assert nhan and ti
    for cfg, c in nhan:
        assert {k for k in CO if cfg.get(k) is True} == set(co) == {k for k in CO if c.get(k) == 1}
    assert all({k for k in CO if c.get(k) is True} == set(co) for c in ti)
    assert set(co) == set(CO) & set(cot(tmp_path / "a.csv"))


def test_khong_co_thi_nhu_cu(tmp_path, ghi):
    quet_gd2.chay(1, tmp_path / "a.csv", nhanh=True, bien_the="f001", tdsc=True)
    assert all(not set(CO) & (set(a) | set(b)) for a, b in ghi[0])


@pytest.mark.parametrize("dau, sau", [((), (CO[0],)), ((CO[1],), ()), ((CO[0],), CO)])
def test_chan_noi_tiep_file_khac_co(tmp_path, ghi, dau, sau):
    out = tmp_path / "a.csv"
    quet_gd2.chay(1, out, nhanh=True, bien_the="f001", tdsc=True, them_co=dau)
    truoc = out.read_bytes()
    with pytest.raises(ValueError, match="|".join(set(dau) ^ set(sau))):
        quet_gd2.chay(1, out, nhanh=True, bien_the="f001", tdsc=True, them_co=sau)
    assert out.read_bytes() == truoc


def test_co_la_bao_loi(tmp_path, ghi):
    with pytest.raises(ValueError, match="khong_co"):
        quet_gd2.chay(1, tmp_path / "a.csv", nhanh=True, bien_the="f001", tdsc=True, them_co=("khong_co",))


def test_file_co_tuong_phai_cung_co(tmp_path):
    p = tmp_path / "co.csv"
    ten = ["scenario_id", "victim_type", "m_LA", "seed", "bp", "bien_the", "dc_excess", "dc_farm_pnl", CO[1]]
    p.write_text(",".join(ten) + "\n" + "A,adaptive,1.0,0,khong,f001,1,0,1\n", encoding="utf-8")
    quet_gd2.doc_co_tuong(p, "f001", them_co=(CO[1],))
    for sai in ((), (CO[0],), CO):
        with pytest.raises(ValueError, match="farmer_hai_chieu|gia_ngoai_luc_xa"):
            quet_gd2.doc_co_tuong(p, "f001", them_co=sai)


@pytest.mark.parametrize("them, duoi, co", [([], "", ()), (["--farmer_hai_chieu"], "_2chieu", CO[:1]),
                                            (["--farmer_hai_chieu", "--gia_ngoai_luc_xa"], "_2chieu_gx", CO)])
def test_dong_lenh(monkeypatch, them, duoi, co):
    nhan = {}
    monkeypatch.setattr(quet_gd2, "chay", lambda seeds, out, *a, **k: nhan.update(out=out, co=k["them_co"]))
    monkeypatch.setattr(sys, "argv", ["q", "--tdsc", "--c_V_gop", "--arb_truoc", *them])
    quet_gd2.main()
    assert Path(nhan["out"]).name == f"tomtat_tdsc_f001_cVgop_at{duoi}.csv" and tuple(nhan["co"]) == tuple(co)

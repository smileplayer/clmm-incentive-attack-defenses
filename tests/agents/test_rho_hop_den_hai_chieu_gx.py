"""Hai cờ phí hai lượt (`farmer_hai_chieu`) và kéo giá trước lệnh xả (`gia_ngoai_luc_xa`) ở lưới quét ρ (E1) và tìm kiếm hộp đen (E3).

Yêu cầu: cờ tới mọi lượt chạy và lượt đo tỉ số c_V gộp, có cột đánh dấu, không nối tiếp được file đo khác cờ, tên file có đuôi
_2chieu_gx; tắt cờ thì như cũ."""
import csv
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from scenarios import quet_rho
from scenarios import tim_kiem_tan_cong as tk
from scenarios.batch import to_hop_rq1

CO = ("farmer_hai_chieu", "gia_ngoai_luc_xa")
VU = {v["id"]: v for v in to_hop_rq1()}


def doc(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def gia_rho(nk):
    def chay_mot(vu, ty_le, seed, bien_the, he_so=None, **kw):
        nk.append(("chay", kw))
        c = 1.0 if ty_le is None else ty_le
        return {"scenario_id": vu["id"], "seed": seed, "vol_farmer": 100.0 * c * c, "phi_tuong": 10.0 * c}

    def ti_so(vu, bien_the, **kw):
        nk.append(("ti_so", kw))
        return 1.5
    return chay_mot, ti_so


def dat_gia(monkeypatch):
    nk = []
    cm, ts = gia_rho(nk)
    monkeypatch.setattr(quet_rho, "chay_mot", cm)
    monkeypatch.setattr(quet_rho, "ti_so", ts)
    return nk


def test_rho_truyen_co_toi_moi_luot_va_ti_so(tmp_path, monkeypatch):
    nk = dat_gia(monkeypatch)
    quet_rho.chay(tmp_path / "r.csv", ds=[{"id": "A"}], muc=[0.3], seeds=1, c_V_gop=True, arb_truoc=True, them_co=CO)
    assert {x[0] for x in nk} == {"chay", "ti_so"} and all(x[1] == {"arb_truoc": True, "them_co": CO} for x in nk)
    assert all(r[c] == "1" for r in doc(tmp_path / "r.csv") for c in CO)


def test_rho_tat_co_khong_truyen_va_khong_them_cot(tmp_path, monkeypatch):
    nk = dat_gia(monkeypatch)
    quet_rho.chay(tmp_path / "r.csv", ds=[{"id": "A"}], muc=[0.3], seeds=1, c_V_gop=True)
    assert all(x[1] == {} for x in nk) and not set(CO) & set(doc(tmp_path / "r.csv")[0])


def test_rho_chan_noi_tiep_khac_co(tmp_path, monkeypatch):
    dat_gia(monkeypatch)
    p = tmp_path / "r.csv"
    quet_rho.chay(p, ds=[{"id": "A"}], muc=[0.3], seeds=1, them_co=CO)
    b = p.read_bytes()
    for khac in ((), CO[:1]):
        with pytest.raises(ValueError, match="gia_ngoai_luc_xa|farmer_hai_chieu"):
            quet_rho.chay(p, ds=[{"id": "A"}], muc=[0.3, 0.6], seeds=1, them_co=khac)
    assert p.read_bytes() == b


def test_rho_chay_mot_va_ti_so_that_dua_co_vao_cfg(monkeypatch):
    from scenarios import quet_gd2
    thay, do = [], []
    monkeypatch.setattr(quet_gd2, "dong_ket_qua", lambda *a, **k: thay.append(a) or {})
    monkeypatch.setattr(quet_gd2, "ti_so_kich_ban", lambda v, b, cfg: do.append(cfg) or 1.7)
    quet_rho.chay_mot({"id": "A"}, 0.4, 3, "f001", he_so=2.25, arb_truoc=True, them_co=CO)
    quet_rho.ti_so({"id": "A"}, "f001", arb_truoc=True, them_co=CO)
    assert thay[0][7] == {**quet_rho.CFG_RHO, "he_so_c_V_thich_nghi": 2.25, "arb_truoc_nn": True, **{c: True for c in CO}}
    assert thay[0][8] == {"he_so_c_V_thich_nghi": 2.25, "arb_truoc_nn": 1, **{c: 1 for c in CO}}
    assert do == [{**quet_rho.CFG_RHO, "arb_truoc_nn": True, **{c: True for c in CO}}]


def test_rho_luot_that_khac_luot_khong_co():
    vu = VU["L27_12"]
    a, b = (quet_rho.chay_mot(vu, None, 0, "f001_sau045_that_s5", arb_truoc=True, them_co=c) for c in (CO, ()))
    assert a["vol_farmer"] != b["vol_farmer"] and a["farmer_hai_chieu"] == a["gia_ngoai_luc_xa"] == 1


@pytest.mark.parametrize("co,duoi", [((), "_cVgop_at"), (CO, "_cVgop_at_2chieu_gx"), (CO[1:], "_cVgop_at_gx")])
def test_rho_ten_file(co, duoi):
    assert quet_rho.ten_file("f001", True, True, co, False).name == f"quet_rho_f001{duoi}.csv"
    assert quet_rho.ten_file("f001", True, True, co, True).name == f"quet_rho_f001{duoi}_nhanh.csv"


def _tim_kiem(tmp, monkeypatch, **k):
    luot, do = [], []
    goc_run, goc_do = tk.run_frame, tk.ti_so_kich_ban
    monkeypatch.setattr(tk, "run_frame", lambda cfg, seed: luot.append(dict(cfg)) or goc_run(cfg, seed))
    monkeypatch.setattr(tk, "ti_so_kich_ban", lambda v, *a, **kw: do.append(kw["cfg_them"]) or goc_do(v, *a, **kw))
    tk.chay(2, tmp, "", None, ["khong"], ["adaptive"], [0], [10], ds_vu=[VU["L27_12"]], khong_gian="ngan",
            bien_the="f001_sau045_that_s5", c_V_gop=True, arb_truoc=True, **k)
    return luot, do, pd.read_csv(tmp / "tham_so.csv"), pd.read_csv(tmp / "kiem.csv")


def test_hop_den_co_toi_moi_luot_ti_so_va_luot_kiem(tmp_path, monkeypatch):
    luot, do, ts, kiem = _tim_kiem(tmp_path, monkeypatch, them_co=CO)
    assert luot and all(c[co] is True for c in luot for co in CO) and len(do) == 1 and all(do[0][co] is True for co in CO)
    assert all(set(d[co]) == {1} for d in (ts, kiem) for co in CO)
    vu = dict(VU["L27_12"], _arb_truoc=True, _bien_the="f001_sau045_that_s5", _he_so_c_V=float(kiem.he_so_c_V_thich_nghi[0]))
    th = tk.theta_goc("ngan")
    moi, cu = (tk.loi_tang_them(dict(vu, **x), "khong", "adaptive", th, 10) for x in ({"_them_co": CO}, {}))
    g = kiem[kiem.kieu == "goc"].iloc[0]
    assert g.dc_excess + g.dc_farm_pnl == pytest.approx(moi, rel=1e-9) and abs(moi - cu) > 1e-6


def test_hop_den_tat_co_nhu_cu(tmp_path, monkeypatch):
    luot, do, ts, kiem = _tim_kiem(tmp_path, monkeypatch)
    assert not any(co in c for c in [*luot, *do] for co in CO) and not set(CO) & (set(ts) | set(kiem))


@pytest.mark.parametrize("co_cot", [True, False])
def test_hop_den_chan_noi_tiep_khac_co(tmp_path, co_cot):
    pd.DataFrame([{c: 0 for c in tk.KHOA_KIEM + list(CO) * co_cot}]).to_csv(tmp_path / "kiem.csv", index=False)
    with pytest.raises(ValueError, match="farmer_hai_chieu"):
        tk.chay(3, tmp_path, ds_vu=[], them_co=() if co_cot else CO)


def test_hop_den_tom_tat_tach_file_theo_co(tmp_path):
    for duoi, ti_le in (("_cVgop_at", 0.5), ("_cVgop_at_2chieu_gx", 0.1)):
        k = [{"scenario_id": "x", "bp": bp, "victim_type": "adaptive", "kieu": kieu, "seed": 10,
              "dc_excess": 10.0 * (1 if bp == "khong" else ti_le), "dc_farm_pnl": 0.0} for bp in ("khong", "cap05") for kieu in ("goc", "tim")]
        pd.DataFrame(k).to_csv(tmp_path / f"kiem{duoi}.csv", index=False)
        pd.DataFrame([{"scenario_id": "x", "bp": bp, "victim_type": "adaptive", "obj_tot": 1, "obj_goc": 1, **tk.THETA_GOC}
                      for bp in ("khong", "cap05")]).to_csv(tmp_path / f"tham_so{duoi}.csv", index=False)
    for co, can in (((), -50), (CO, -90)):
        b = tk.tom_tat(tmp_path, c_V_gop=True, arb_truoc=True, them_co=co).set_index("bp")
        assert b.loc["cap05", "goc_%"] == pytest.approx(can) and b.loc["cap05", "n_cap"] == 1


def test_hop_den_doc_co_tuong_dung_co(tmp_path, monkeypatch):
    thay = []
    monkeypatch.setattr(tk, "doc_co_tuong", lambda *a: thay.append(a) or {})
    monkeypatch.setattr(tk, "chay", lambda *a, **k: thay.append(k))
    tk.main(["--khong_gian", "ngan", "--bien_the", "f001_sau045_that_s5", "--c_V_gop", "--arb_truoc", "--farmer_hai_chieu",
             "--gia_ngoai_luc_xa", "--co_tuong", "f.csv", "--thu_muc", str(tmp_path)])
    assert thay[0][4] == CO and thay[1]["them_co"] == CO


def test_hop_den_ten_file(tmp_path):
    goc = Path(__file__).resolve().parents[2]
    mt = {**os.environ, "PYTHONPATH": str(goc), "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    p = subprocess.run([sys.executable, "-W", "ignore", "-m", "scenarios.tim_kiem_tan_cong", "--vu", "KHONG_CO", "--c_V_gop", "--arb_truoc",
                        "--farmer_hai_chieu", "--gia_ngoai_luc_xa"], cwd=tmp_path, env=mt, capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert p.returncode == 0, p.stderr[-1500:]
    assert "ket_qua/gd2/tim_kiem/kiem_cVgop_at_2chieu_gx.csv" in p.stdout.replace("\\", "/"), p.stdout[-600:]

"""Quét ρ cho RQ1 (experiment_guide E1 bước 5): mỗi kịch bản, co trần {"name": "cap", "ty_le": c} sao cho khối lượng
farmer (bể bị tấn công, nạn nhân fee-chasing) còn ρ lần lượt không trần trên seed 0, rồi chạy đủ seed ở trần đó."""
import csv
import math

import pytest

from scenarios import quet_rho
from scenarios.quet_rho import MUC_RHO, tim_tran


def test_muc_rho_mac_dinh():
    assert MUC_RHO == pytest.approx([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9])


def test_tim_tran_chia_doi():
    goi = []

    def f(c):
        goi.append(c)
        return c ** 2

    c, v = tim_tran(f, 0.5, tol=0.01)
    assert abs(v - 0.5) <= 0.01 and v == pytest.approx(c ** 2)
    assert len(goi) <= 12 and all(0.0 < x <= 1.0 for x in goi)


def test_tim_tran_trung_ngay_lan_dau():
    goi = []
    c, v = tim_tran(lambda c: goi.append(c) or c, 0.3, tol=0.02)
    assert goi == [0.3] and c == 0.3


def gia_lap(dem):
    def chay_mot(vu, ty_le, seed, bien_the):
        dem.append((vu["id"], ty_le, seed))
        c = 1.0 if ty_le is None else ty_le
        return {"scenario_id": vu["id"], "seed": seed, "vol_farmer": 100.0 * c * (1 + seed),
                "phi_tuong": 10.0 * c, "LV_chia_LA": math.sqrt(c), "loi_tang_them": 5.0 * c}
    return chay_mot


def doc(p):
    with p.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_chay_ghi_va_noi_tiep(tmp_path, monkeypatch):
    dem = []
    monkeypatch.setattr(quet_rho, "chay_mot", gia_lap(dem))
    ds = [{"id": "A"}, {"id": "B"}]
    out = tmp_path / "rho.csv"
    quet_rho.chay(out, ds=ds, muc=[0.3, 0.6], seeds=2)
    rows = doc(out)
    assert len(rows) == 2 * (2 * 2 + 2)
    assert {(r["scenario_id"], float(r["rho_muc"]), r["seed"]) for r in rows} == {
        (s, m, str(e)) for s in "AB" for m in (1.0, 0.3, 0.6) for e in (0, 1)}
    for r in rows:
        if float(r["rho_muc"]) < 1:
            assert float(r["ty_le"]) == pytest.approx(float(r["rho_muc"]), abs=0.02)
        else:
            assert float(r["ty_le"]) == 1.0
    # lượt seed 0 ở trần cuối cùng của phép chia đôi không chạy lại
    assert len({d for d in dem}) == len(dem)

    dem.clear()
    quet_rho.chay(out, ds=ds, muc=[0.3, 0.6], seeds=2)
    assert dem == [] and len(doc(out)) == 12

    # thiếu một dòng seed 1: chạy lại đúng dòng đó, dùng lại trần đã tìm, không chia đôi lại
    giu = [r for r in rows if not (r["scenario_id"] == "B" and float(r["rho_muc"]) == 0.6 and r["seed"] == "1")]
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(giu)
    tl = next(float(r["ty_le"]) for r in rows if r["scenario_id"] == "B" and float(r["rho_muc"]) == 0.6)
    quet_rho.chay(out, ds=ds, muc=[0.3, 0.6], seeds=2)
    assert dem == [("B", tl, 1)] and len(doc(out)) == 12


def test_chay_that_mot_kich_ban(tmp_path):
    from metrics.frontier import diem_tu_bang
    import pandas as pd

    out = tmp_path / "rho.csv"
    ds = quet_rho.danh_sach_kich_ban()[:1]
    quet_rho.chay(out, ds=ds, muc=[0.5], seeds=1, bien_the="f001")
    b = pd.read_csv(out)
    goc, co = b[b.rho_muc == 1.0].iloc[0], b[b.rho_muc == 0.5].iloc[0]
    assert co.vol_farmer / goc.vol_farmer == pytest.approx(0.5, abs=0.02)
    assert goc.phi_tuong > 0 and co.phi_tuong < goc.phi_tuong
    assert goc.victim_type == "adaptive" and goc.bien_the == "f001"
    d = diem_tu_bang(b)
    assert len(d) == 1 and 0 < d.rho_obs.iloc[0] < 1

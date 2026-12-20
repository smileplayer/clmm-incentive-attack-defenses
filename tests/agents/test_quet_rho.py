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
    assert len({d for d in dem}) == len(dem)

    dem.clear()
    quet_rho.chay(out, ds=ds, muc=[0.3, 0.6], seeds=2)
    assert dem == [] and len(doc(out)) == 12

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


TI_SO_GIA = {"A": 1.5, "B": 2.5, "C": 3.5}
COT = "he_so_c_V_thich_nghi"


def ghi_nhat_ky(dong):
    import os
    p = os.environ.get("RHO_NHAT_KY")
    if p:
        with open(f"{p}.{os.getpid()}", "a", encoding="utf-8") as f:
            f.write(dong + "\n")


def chay_mot(vu, ty_le, seed, bien_the, he_so=None):
    """Bản giả cho mô-đun thực thi: vol_farmer = 100·c²·(1 + seed) nên chia đôi phải lặp nhiều lần."""
    if vu["id"] == "LOI":
        raise RuntimeError("hỏng giả")
    ghi_nhat_ky(f"chay {vu['id']} {ty_le} {seed} {he_so}")
    c = 1.0 if ty_le is None else ty_le
    return {"scenario_id": vu["id"], "seed": seed, "vol_farmer": 100.0 * c * c * (1 + seed),
            "phi_tuong": 10.0 * c, "LV_chia_LA": math.sqrt(c), "loi_tang_them": 5.0 * c,
            "he_so_nhan": float("nan") if he_so is None else he_so}


def ti_so(vu, bien_the):
    ghi_nhat_ky(f"ti_so {vu['id']} {bien_the}")
    return TI_SO_GIA[vu["id"]]


@pytest.fixture
def gia(monkeypatch, tmp_path):
    monkeypatch.setattr(quet_rho, "chay_mot", chay_mot)
    monkeypatch.setattr(quet_rho, "ti_so", ti_so)
    nk = tmp_path / "nhat_ky.txt"
    monkeypatch.setenv("RHO_NHAT_KY", str(nk))
    return nk


def nhat_ky(p):
    return [x for q in sorted(p.parent.glob(p.name + ".*")) for x in q.read_text(encoding="utf-8").splitlines()]


def xoa_nhat_ky(p):
    for q in p.parent.glob(p.name + ".*"):
        q.unlink()


def test_c_V_gop_do_mot_lan_moi_kich_ban_va_truyen_moi_luot(tmp_path, gia):
    out = tmp_path / "g.csv"
    quet_rho.chay(out, ds=[{"id": "A"}, {"id": "B"}], muc=[0.3, 0.6], seeds=2, c_V_gop=True)
    nk = nhat_ky(gia)
    assert sorted(x for x in nk if x.startswith("ti_so")) == ["ti_so A f001", "ti_so B f001"]
    chay = [x.split() for x in nk if x.startswith("chay")]
    assert len(chay) > 12
    for _, sid, _, _, he in chay:
        assert float(he) == TI_SO_GIA[sid]
    rows = doc(out)
    assert len(rows) == 12
    for r in rows:
        assert float(r[COT]) == TI_SO_GIA[r["scenario_id"]] and float(r["he_so_nhan"]) == TI_SO_GIA[r["scenario_id"]]


def test_tat_co_khong_do_ti_so_khong_them_cot(tmp_path, gia):
    out = tmp_path / "t.csv"
    quet_rho.chay(out, ds=[{"id": "A"}], muc=[0.3], seeds=1)
    nk = nhat_ky(gia)
    assert not [x for x in nk if x.startswith("ti_so")]
    assert all(x.endswith(" None") for x in nk if x.startswith("chay"))
    r = doc(out)
    assert COT not in r[0] and all(math.isnan(float(x["he_so_nhan"])) for x in r)


def test_ti_so_dung_cfg_rho_va_bien_the(monkeypatch):
    from scenarios import quet_gd2
    thay = []
    monkeypatch.setattr(quet_gd2, "ti_so_kich_ban",
                        lambda vu, bien_the="goc", cfg_them=None: thay.append((vu, bien_the, cfg_them)) or 1.7)
    assert quet_rho.ti_so({"id": "A", "_m_LA": 2.0}, "f001_sau045_that") == 1.7
    assert thay == [({"id": "A"}, "f001_sau045_that", quet_rho.CFG_RHO)]


def test_chay_mot_that_truyen_he_so_vao_cfg(monkeypatch):
    from scenarios import quet_gd2
    nhan = []
    monkeypatch.setattr(quet_gd2, "dong_ket_qua", lambda *a: nhan.append(a) or {})
    quet_rho.chay_mot({"id": "A"}, 0.4, 3, "f001", he_so=2.25)
    quet_rho.chay_mot({"id": "A"}, None, 3, "f001")
    (_, _, vt, _, _, _, _, cfg1, *cot1), (_, _, _, _, _, _, _, cfg0, *cot0) = nhan
    assert vt == "adaptive"
    assert cfg1 == {**quet_rho.CFG_RHO, COT: 2.25} and cot1 == [{COT: 2.25}]
    assert cfg0 == quet_rho.CFG_RHO and not any(cot0)


def test_noi_tiep_khac_loai_bi_chan(tmp_path, gia):
    ds = [{"id": "A"}]
    cu, moi = tmp_path / "cu.csv", tmp_path / "moi.csv"
    quet_rho.chay(cu, ds=ds, muc=[0.3], seeds=1)
    quet_rho.chay(moi, ds=ds, muc=[0.3], seeds=1, c_V_gop=True)
    b_cu, b_moi = cu.read_bytes(), moi.read_bytes()
    with pytest.raises(ValueError, match="c_V_gop"):
        quet_rho.chay(cu, ds=ds, muc=[0.3, 0.6], seeds=1, c_V_gop=True)
    with pytest.raises(ValueError, match="c_V_gop"):
        quet_rho.chay(moi, ds=ds, muc=[0.3, 0.6], seeds=1)
    assert cu.read_bytes() == b_cu and moi.read_bytes() == b_moi
    n = len(nhat_ky(gia))
    quet_rho.chay(moi, ds=ds, muc=[0.3], seeds=1, c_V_gop=True)
    assert len(nhat_ky(gia)) == n and moi.read_bytes() == b_moi


def test_noi_tiep_khong_do_lai_ti_so_kich_ban_da_xong(tmp_path, gia):
    out = tmp_path / "x.csv"
    quet_rho.chay(out, ds=[{"id": "A"}], muc=[0.3], seeds=1, c_V_gop=True)
    xoa_nhat_ky(gia)
    quet_rho.chay(out, ds=[{"id": "A"}, {"id": "B"}], muc=[0.3], seeds=1, c_V_gop=True)
    ti = [x for x in nhat_ky(gia) if x.startswith("ti_so")]
    assert ti == ["ti_so B f001"]


def khoa_dong(r):
    return (r["scenario_id"], float(r["rho_muc"]), int(r["seed"]))


def test_luong_song_song_trung_voi_tuan_tu(tmp_path, gia, capsys):
    ds = [{"id": "A"}, {"id": "B"}, {"id": "C"}]
    tt, ss = tmp_path / "tt.csv", tmp_path / "ss.csv"
    quet_rho.chay(tt, ds=ds, muc=[0.3, 0.6], seeds=2, c_V_gop=True)
    capsys.readouterr()
    xoa_nhat_ky(gia)
    quet_rho.chay(ss, ds=ds, muc=[0.3, 0.6], seeds=2, c_V_gop=True, luong=2, mod_thuc_thi=__name__)
    ra = capsys.readouterr().out
    a, b = doc(tt), doc(ss)
    assert len(a) == len(b) == 18
    assert sorted(a, key=khoa_dong) == sorted(b, key=khoa_dong)
    nk = nhat_ky(gia)
    assert sorted(x for x in nk if x.startswith("ti_so")) == ["ti_so A f001", "ti_so B f001", "ti_so C f001"]
    assert "3/3" in ra and "còn" in ra


def test_luong_chay_tiep_chi_lam_phan_thieu(tmp_path, gia):
    ds = [{"id": "A"}, {"id": "B"}, {"id": "C"}]
    out = tmp_path / "ss.csv"
    quet_rho.chay(out, ds=ds, muc=[0.3, 0.6], seeds=2, luong=2, mod_thuc_thi=__name__)
    rows = doc(out)
    giu = [r for r in rows if not (r["scenario_id"] == "B" and float(r["rho_muc"]) == 0.6)]
    giu = [r for r in giu if r["scenario_id"] != "C"]
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(giu)
    xoa_nhat_ky(gia)
    quet_rho.chay(out, ds=ds, muc=[0.3, 0.6], seeds=2, luong=2, mod_thuc_thi=__name__)
    assert sorted(map(khoa_dong, doc(out))) == sorted(map(khoa_dong, rows))
    cac = {x.split()[1] for x in nhat_ky(gia) if x.startswith("chay")}
    assert cac == {"B", "C"}
    assert sorted(doc(out), key=khoa_dong) == sorted(rows, key=khoa_dong)


def test_luong_loi_o_tien_trinh_con_bao_len(tmp_path, gia):
    with pytest.raises(RuntimeError, match="LOI"):
        quet_rho.chay(tmp_path / "l.csv", ds=[{"id": "A"}, {"id": "LOI"}], muc=[0.3], seeds=1, luong=2,
                      mod_thuc_thi=__name__)

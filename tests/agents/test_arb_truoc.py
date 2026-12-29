"""Khóa cfg `arb_truoc_nn`: nếu giá bể đã ra khỏi tick của giá ngoài thì arbitrageur kéo về ngay trước vòng nạn nhân.

Lỗi gốc: tường mỏng (L_A nhân 0,05) thì lệnh nền đẩy giá ra khỏi tick tường, nạn nhân chọn tick theo giá vừa bị đẩy
rồi giữ mãi, arbitrageur sau đó kéo giá về tường; nạn nhân nằm ngoài tường, thiệt hại đo bằng 0.
Tắt khóa (vắng mặt hoặc False) phải cho log trùng từng dòng với bản cũ.
"""
import csv
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from scenarios import quet_gd2, quet_rho
from scenarios import tim_kiem_tan_cong as tk
from scenarios.batch import cau_hinh_bien_the, to_hop_rq1
from scenarios.quet_gd2 import kiem_noi_tiep
from scenarios.run import run_frame

KHOA = "arb_truoc_nn"
VU = {v["id"]: v for v in to_hop_rq1()}


def cau(vu="L27_10", nhan=0.05, victim="adaptive", **sua):
    c = cau_hinh_bien_the(VU[vu], "f001")
    c["L_A"] = c["L_A"] * nhan
    return dict(c, victim_type=victim, **sua)


@pytest.fixture(scope="module")
def chay():
    nho = {}

    def f(cfg, seed=0):
        ma = (json.dumps(cfg, sort_keys=True, default=str), seed)
        if ma not in nho:
            nho[ma] = run_frame(cfg, seed)
        return nho[ma]
    return f


def mint_nan_nhan(df):
    m = df.attrs["meta"]
    x = df[(df.owner.str.startswith("victim:")) & (df.kind == "mint")]
    return x[x.t < m["t_rut"]] if m["t_rut"] is not None else x


@pytest.mark.parametrize("vu,nhan,victim", [("L27_10", 1.0, "adaptive"), ("L27_10", 0.05, "adaptive"),
                                            ("L27_05", 0.05, "omniscient")])
def test_tat_khoa_log_trung_tung_dong(chay, vu, nhan, victim):
    goc = chay(cau(vu, nhan, victim), 1)
    for sua in ({KHOA: False},):
        b = chay(cau(vu, nhan, victim, **sua), 1)
        assert goc.reset_index(drop=True).equals(b.reset_index(drop=True))


@pytest.mark.parametrize("vu", ["L27_10", "L27_05"])
@pytest.mark.parametrize("victim", ["adaptive", "omniscient"])
def test_bat_khoa_nan_nhan_mint_dung_tick_tuong(chay, vu, victim):
    for seed in range(4):
        df = chay(cau(vu, victim=victim, **{KHOA: True}), seed)
        m = df.attrs["meta"]
        mi = mint_nan_nhan(df)
        assert len(mi) > 0
        assert set(mi.tick_lower) == {float(m["wall_tick"])}
        assert set(mi.tick_upper) == {float(m["wall_tick"]) + 1}


def test_tat_khoa_co_luot_lech_tick(chay):
    lech = 0
    for victim in ("adaptive", "omniscient"):
        for seed in range(4):
            df = chay(cau("L27_10", victim=victim), seed)
            wt = df.attrs["meta"]["wall_tick"]
            lech += int((mint_nan_nhan(df).tick_lower != wt).sum())
    assert lech > 0


def tick(z):
    return math.floor(2 * math.log(z) / math.log(1.0001) + 1e-7)


def arb_truoc_nan_nhan(df):
    """Các swap của arb đứng trước một mint của nạn nhân trong cùng giờ: [(giờ, giá căn trước swap, giá căn sau swap)]."""
    ra = []
    ev = df.sort_values(["t", "seq"])
    gia = ev.sqrt_price_after.ffill().shift(1)
    for _, r in mint_nan_nhan(df).iterrows():
        x = ev[(ev.t == r.t) & (ev.seq < r.seq) & (ev.kind == "swap") & ev.owner.str.startswith("arb:")]
        ra += [(int(r.t), float(gia[i]), float(x.sqrt_price_after[i])) for i in x.index]
    return ra


@pytest.mark.parametrize("victim", ["adaptive", "omniscient"])
def test_arb_chi_keo_gia_khi_gia_da_ra_khoi_tick_tuong(chay, victim):
    tong, trong_tick = 0, 0
    for nhan, seed in [(n, s) for n in (0.05, 0.5, 1.0) for s in range(3)]:
        df = chay(cau("L27_10", nhan, victim, **{KHOA: True}), seed)
        m = df.attrs["meta"]
        for t, truoc, sau in arb_truoc_nan_nhan(df):
            tong += 1
            assert tick(truoc) != m["wall_tick"]
            assert sau ** 2 == pytest.approx(m["pe_farmer"][t], rel=1e-9)
        gio_arb = {t for t, _, _ in arb_truoc_nan_nhan(df)}
        trong_tick += sum(int(t) not in gio_arb for t in mint_nan_nhan(df).t)
    assert tong > 0 and trong_tick > 0


def test_tuong_dung_o_tick_cua_gia_ngoai(chay):
    lech_tat = 0
    for seed in range(4):
        for bat in (True, False):
            m = chay(cau("L27_00", 1.0, **{KHOA: bat}), seed).attrs["meta"]
            lech = m["wall_tick"] - tick(math.sqrt(m["pe_farmer"][m["t_m"]]))
            if bat:
                assert lech == 0
            else:
                lech_tat += lech != 0
    assert lech_tat > 0


def test_bat_khoa_nan_nhan_chiu_thiet_hai(chay):
    for victim in ("adaptive", "omniscient"):
        tat = chay(cau(victim=victim), 1)
        bat = chay(cau(victim=victim, **{KHOA: True}), 1)
        assert not tat.equals(bat)
        wt = bat.attrs["meta"]["wall_tick"]
        assert (mint_nan_nhan(bat).tick_lower == wt).all()


@pytest.mark.parametrize("gia_tri", [1, 0, "True", "", None, 1.0])
def test_sai_kieu_bao_loi(gia_tri):
    with pytest.raises(ValueError, match=KHOA):
        run_frame(cau(**{KHOA: gia_tri}), 0)


def test_dung_kieu_bool_khong_loi_ngay_ca_khi_khong_dung_den(chay):
    chay(cau("L27_10", 1.0, **{KHOA: True}), 0)


def test_chua_ho_tro_san_ngoai():
    c = cau(**{KHOA: True, "san_ngoai": {"do_sau": 1e9}})
    with pytest.raises(ValueError, match="san_ngoai"):
        run_frame(c, 0)


def bien_ghi(monkeypatch, ds_ti_so=None):
    nhan = []

    def gia(vu, bp, vt, sd, fs, bang, bien_the, cfg_them=None, cot_them=None):
        nhan.append((vu["id"], bp, vt, sd, dict(cfg_them or {}), dict(cot_them or {})))
        return {"scenario_id": vu["id"], "bp": bp, "victim_type": vt, "seed": sd, "vol_farmer": 1.0,
                "phi_tuong": 2.0, **(cot_them or {})}

    ti = []

    def gia_ti_so(vu, bien_the="goc", cfg_them=None):
        ti.append(dict(cfg_them or {}))
        return 1.7

    monkeypatch.setattr(quet_gd2, "dong_ket_qua", gia)
    monkeypatch.setattr(quet_gd2, "ti_so_kich_ban", gia_ti_so)
    return nhan, ti


def doc(p):
    with Path(p).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


CHE_DO = [{}, {"tdsc": True}, {"tdsc_wid": True}, {"tdsc_cu": True}, {"tdsc_heso": True}, {"tdsc_nn": True},
          {"F": True}, {"F_pwr": True}]


@pytest.mark.parametrize("che", CHE_DO, ids=lambda c: next(iter(c), "chinh"))
def test_chay_gd2_bat_co_moi_luot_co_khoa_va_cot(tmp_path, monkeypatch, che):
    nhan, ti = bien_ghi(monkeypatch)
    out = tmp_path / "a.csv"
    quet_gd2.chay(1, out, nhanh=True, bien_the="f001", c_V_gop=True, arb_truoc=True, **che)
    assert nhan
    for _, _, vt, _, cfg, cot in nhan:
        assert cfg[KHOA] is True and cot[KHOA] == 1
    assert ti and all(c[KHOA] is True for c in ti)
    rows = doc(out)
    assert len(rows) == len(nhan) and {r[KHOA] for r in rows} == {"1"}
    assert {r["victim_type"] for r in rows} <= {"adaptive", "omniscient"}


@pytest.mark.parametrize("che", CHE_DO, ids=lambda c: next(iter(c), "chinh"))
def test_chay_gd2_tat_co_nhu_cu(tmp_path, monkeypatch, che):
    nhan, ti = bien_ghi(monkeypatch)
    out = tmp_path / "b.csv"
    quet_gd2.chay(1, out, nhanh=True, bien_the="f001", **che)
    assert nhan and all(KHOA not in cfg and KHOA not in cot for *_, cfg, cot in nhan)
    assert not ti and KHOA not in doc(out)[0]


def test_chay_gd2_bat_co_khong_c_V_gop_van_co_cot(tmp_path, monkeypatch):
    nhan, ti = bien_ghi(monkeypatch)
    out = tmp_path / "c.csv"
    quet_gd2.chay(1, out, nhanh=True, bien_the="f001", arb_truoc=True)
    assert not ti and {r[KHOA] for r in doc(out)} == {"1"}


def test_kiem_noi_tiep_tuong_thich_ba_tham_so_va_hai_chieu(tmp_path):
    kiem_noi_tiep("x", None, False)
    kiem_noi_tiep("x", ["a"], False)
    kiem_noi_tiep("x", ["a", quet_gd2.COT_C_V_GOP], True)
    kiem_noi_tiep("x", ["a", KHOA], False, True)
    kiem_noi_tiep("x", None, False, True)
    with pytest.raises(ValueError, match=KHOA):
        kiem_noi_tiep("x", ["a"], False, True)
    with pytest.raises(ValueError, match=KHOA):
        kiem_noi_tiep("x", ["a", KHOA], False)
    with pytest.raises(ValueError, match=KHOA):
        kiem_noi_tiep("x", ["a", KHOA], False, False)
    with pytest.raises(ValueError, match="c_V_gop"):
        kiem_noi_tiep("x", ["a"], True, True)


def test_chay_gd2_chan_noi_tiep_hai_chieu(tmp_path, monkeypatch):
    bien_ghi(monkeypatch)
    cu, moi = tmp_path / "cu.csv", tmp_path / "moi.csv"
    quet_gd2.chay(1, cu, nhanh=True, bien_the="f001")
    quet_gd2.chay(1, moi, nhanh=True, bien_the="f001", arb_truoc=True)
    b_cu, b_moi = cu.read_bytes(), moi.read_bytes()
    with pytest.raises(ValueError, match=KHOA):
        quet_gd2.chay(1, cu, nhanh=True, bien_the="f001", arb_truoc=True)
    with pytest.raises(ValueError, match=KHOA):
        quet_gd2.chay(1, moi, nhanh=True, bien_the="f001")
    assert cu.read_bytes() == b_cu and moi.read_bytes() == b_moi
    quet_gd2.chay(1, moi, nhanh=True, bien_the="f001", arb_truoc=True)
    assert moi.read_bytes() == b_moi


def test_chay_gd2_chan_noi_tiep_file_phan(tmp_path, monkeypatch):
    bien_ghi(monkeypatch)
    out = tmp_path / "p.csv"
    quet_gd2.chay(1, out, nhanh=True, bien_the="f001", chia=(0, 2))
    assert quet_gd2.file_phan(out, 0).exists()
    with pytest.raises(ValueError, match=KHOA):
        quet_gd2.chay(1, out, nhanh=True, bien_the="f001", arb_truoc=True, chia=(1, 2))
    out2 = tmp_path / "q.csv"
    quet_gd2.chay(1, out2, nhanh=True, bien_the="f001", arb_truoc=True, chia=(0, 2))
    with pytest.raises(ValueError, match=KHOA):
        quet_gd2.chay(1, out2, nhanh=True, bien_the="f001", chia=(1, 2))


@pytest.mark.parametrize("co,nhanh,ket", [
    (["--F_pwr", "--c_V_gop", "--arb_truoc"], False, "tomtat_Fpwr_f001_cVgop_at.csv"),
    (["--F_pwr", "--c_V_gop", "--arb_truoc"], True, "tomtat_Fpwr_f001_cVgop_at_nhanh.csv"),
    (["--F_pwr", "--arb_truoc"], False, "tomtat_Fpwr_f001_at.csv"),
    (["--F_pwr", "--c_V_gop"], False, "tomtat_Fpwr_f001_cVgop.csv"),
    (["--F_pwr", "--c_V_gop"], True, "tomtat_Fpwr_f001_cVgop_nhanh.csv"),
    (["--F_pwr", "--nen", "cu"], False, "tomtat_Fpwr_f001.csv"),
])
def test_ten_file_mac_dinh(monkeypatch, co, nhanh, ket):
    nhan = []
    monkeypatch.setattr(quet_gd2, "chay", lambda *a, **k: nhan.append((a, k)))
    quet_gd2.main(co + (["--nhanh"] if nhanh else []))
    (a, k), = nhan
    assert Path(a[1]).name == ket
    assert k.get("arb_truoc", False) == ("--arb_truoc" in co)


def gia_rho(nhat_ky):
    def chay_mot(vu, ty_le, seed, bien_the, he_so=None, **kw):
        nhat_ky.append(("chay", vu["id"], ty_le, seed, he_so, kw))
        c = 1.0 if ty_le is None else ty_le
        return {"scenario_id": vu["id"], "seed": seed, "vol_farmer": 100.0 * c * c * (1 + seed),
                "phi_tuong": 10.0 * c, "LV_chia_LA": c ** 0.5, "loi_tang_them": 5.0 * c}

    def ti_so(vu, bien_the, **kw):
        nhat_ky.append(("ti_so", vu["id"], kw))
        return 1.5
    return chay_mot, ti_so


def test_quet_rho_bat_co_truyen_moi_luot_va_ti_so(tmp_path, monkeypatch):
    nk = []
    cm, ts = gia_rho(nk)
    monkeypatch.setattr(quet_rho, "chay_mot", cm)
    monkeypatch.setattr(quet_rho, "ti_so", ts)
    out = tmp_path / "r.csv"
    quet_rho.chay(out, ds=[{"id": "A"}, {"id": "B"}], muc=[0.3], seeds=1, c_V_gop=True, arb_truoc=True)
    chay = [x for x in nk if x[0] == "chay"]
    ti = [x for x in nk if x[0] == "ti_so"]
    assert chay and all(x[5] == {"arb_truoc": True} for x in chay)
    assert len(ti) == 2 and all(x[2] == {"arb_truoc": True} for x in ti)
    rows = doc(out)
    assert len(rows) == 4 and {r[KHOA] for r in rows} == {"1"}


def test_quet_rho_tat_co_khong_truyen_tham_so_moi(tmp_path, monkeypatch):
    nk = []

    def chay_mot(vu, ty_le, seed, bien_the, he_so=None):
        nk.append(("chay", he_so))
        c = 1.0 if ty_le is None else ty_le
        return {"scenario_id": vu["id"], "seed": seed, "vol_farmer": 100.0 * c * c, "phi_tuong": 1.0}

    def ti_so(vu, bien_the):
        nk.append(("ti_so",))
        return 2.0

    monkeypatch.setattr(quet_rho, "chay_mot", chay_mot)
    monkeypatch.setattr(quet_rho, "ti_so", ti_so)
    out = tmp_path / "t.csv"
    quet_rho.chay(out, ds=[{"id": "A"}], muc=[0.3], seeds=1, c_V_gop=True)
    quet_rho.chay(tmp_path / "u.csv", ds=[{"id": "A"}], muc=[0.3], seeds=1)
    assert ("ti_so",) in nk and KHOA not in doc(out)[0] and KHOA not in doc(tmp_path / "u.csv")[0]


def test_quet_rho_chan_noi_tiep_hai_chieu(tmp_path, monkeypatch):
    cm, ts = gia_rho([])
    monkeypatch.setattr(quet_rho, "chay_mot", cm)
    monkeypatch.setattr(quet_rho, "ti_so", ts)
    ds = [{"id": "A"}]
    cu, moi = tmp_path / "cu.csv", tmp_path / "moi.csv"
    quet_rho.chay(cu, ds=ds, muc=[0.3], seeds=1)
    quet_rho.chay(moi, ds=ds, muc=[0.3], seeds=1, arb_truoc=True)
    b_cu, b_moi = cu.read_bytes(), moi.read_bytes()
    with pytest.raises(ValueError, match=KHOA):
        quet_rho.chay(cu, ds=ds, muc=[0.3, 0.6], seeds=1, arb_truoc=True)
    with pytest.raises(ValueError, match=KHOA):
        quet_rho.chay(moi, ds=ds, muc=[0.3, 0.6], seeds=1)
    assert cu.read_bytes() == b_cu and moi.read_bytes() == b_moi


def test_quet_rho_chay_mot_that_truyen_khoa_vao_cfg(monkeypatch):
    nhan = []
    monkeypatch.setattr(quet_gd2, "dong_ket_qua", lambda *a: nhan.append(a) or {})
    quet_rho.chay_mot({"id": "A"}, 0.4, 3, "f001", he_so=2.25, arb_truoc=True)
    quet_rho.chay_mot({"id": "A"}, None, 3, "f001", arb_truoc=True)
    quet_rho.chay_mot({"id": "A"}, None, 3, "f001")
    (a1, a2, a0) = nhan
    assert a1[7] == {**quet_rho.CFG_RHO, "he_so_c_V_thich_nghi": 2.25, KHOA: True}
    assert a1[8][KHOA] == 1 and a1[8]["he_so_c_V_thich_nghi"] == 2.25
    assert a2[7] == {**quet_rho.CFG_RHO, KHOA: True} and a2[8] == {KHOA: 1}
    assert a0[7] == quet_rho.CFG_RHO and not a0[8]


def test_quet_rho_ti_so_that_truyen_khoa(monkeypatch):
    thay = []
    monkeypatch.setattr(quet_gd2, "ti_so_kich_ban",
                        lambda vu, bien_the="goc", cfg_them=None: thay.append(cfg_them) or 1.7)
    assert quet_rho.ti_so({"id": "A"}, "f001", arb_truoc=True) == 1.7
    quet_rho.ti_so({"id": "A"}, "f001")
    assert thay == [{**quet_rho.CFG_RHO, KHOA: True}, quet_rho.CFG_RHO]


def chay_mot(vu, ty_le, seed, bien_the, he_so=None, arb_truoc=False):
    c = 1.0 if ty_le is None else ty_le
    return {"scenario_id": vu["id"], "seed": seed, "vol_farmer": 100.0 * c * c, "phi_tuong": 1.0,
            "thay_arb_truoc": arb_truoc}


def ti_so(vu, bien_the, arb_truoc=False):
    return 1.5


def test_quet_rho_luong_hai_chay_voi_co(tmp_path):
    out = tmp_path / "l.csv"
    quet_rho.chay(out, ds=[{"id": "A"}, {"id": "B"}], muc=[0.3], seeds=1, c_V_gop=True, arb_truoc=True, luong=2,
                  mod_thuc_thi=__name__)
    rows = doc(out)
    assert len(rows) == 4 and {r[KHOA] for r in rows} == {"1"}
    assert {r["scenario_id"] for r in rows} == {"A", "B"}
    assert all(r["thay_arb_truoc"] == "True" for r in rows)


def _tim_kiem(tmp, monkeypatch, **k):
    """Chạy tìm kiếm thật 3 lượt thử trên một vụ; trả (cfg của mọi lượt, cfg_them lúc đo tỉ số, bảng tham số, bảng kiểm)."""
    luot, do = [], []
    goc_run, goc_do = tk.run_frame, tk.ti_so_kich_ban
    monkeypatch.setattr(tk, "run_frame", lambda cfg, seed: luot.append(dict(cfg)) or goc_run(cfg, seed))
    monkeypatch.setattr(tk, "ti_so_kich_ban", lambda v, *a, **kw: do.append((a, kw)) or goc_do(v, *a, **kw))
    tk.chay(3, tmp, "", None, ["cap05"], ["adaptive"], [0], [10], ds_vu=[VU["L27_12"]], **k)
    return luot, do, pd.read_csv(tmp / "tham_so.csv"), pd.read_csv(tmp / "kiem.csv")


def test_tim_kiem_bat_co_moi_luot_va_ti_so(tmp_path, monkeypatch):
    luot, do, ts, kiem = _tim_kiem(tmp_path, monkeypatch, c_V_gop=True, arb_truoc=True)
    assert luot and all(c.get("arb_truoc_nn") is True for c in luot)
    assert len(do) == 1 and "'arb_truoc_nn': True" in repr(do[0])
    assert set(ts.arb_truoc_nn) == {1} and set(kiem.arb_truoc_nn) == {1} and set(kiem.kieu) == {"goc", "tim"}


def test_tim_kiem_luot_kiem_do_dung_voi_co(tmp_path, monkeypatch):
    """Dòng kiểm ở θ gốc phải trùng lượt chạy thẳng có khóa arb_truoc_nn, không phải lượt thiếu khóa."""
    theta = dict(tk.THETA_GOC, m=0.25)
    monkeypatch.setattr(tk, "THETA_GOC", theta)
    _, _, _, kiem = _tim_kiem(tmp_path, monkeypatch, arb_truoc=True)
    moi, cu = (tk.loi_tang_them(dict(VU["L27_12"], **({"_arb_truoc": True} if b else {})), "cap05", "adaptive", theta, 10) for b in (True, False))
    g = kiem[kiem.kieu == "goc"].iloc[0]
    assert g.dc_excess + g.dc_farm_pnl == pytest.approx(moi, rel=1e-9) and abs(moi - cu) > 1e-6


def test_tim_kiem_tat_co_nhu_cu(tmp_path, monkeypatch):
    luot, do, ts, kiem = _tim_kiem(tmp_path, monkeypatch, c_V_gop=True)
    assert luot and all("arb_truoc_nn" not in c for c in luot) and "arb_truoc_nn" not in repr(do)
    assert "arb_truoc_nn" not in ts.columns and "arb_truoc_nn" not in kiem.columns


@pytest.mark.parametrize("co_cot", [True, False])
def test_tim_kiem_chan_noi_tiep_hai_chieu(tmp_path, co_cot):
    pd.DataFrame([{c: 0 for c in tk.KHOA_KIEM + ["arb_truoc_nn"] * co_cot}]).to_csv(tmp_path / "kiem.csv", index=False)
    with pytest.raises(ValueError, match="arb_truoc_nn"):
        tk.chay(3, tmp_path, ds_vu=[], arb_truoc=not co_cot)


def test_tim_kiem_bang_tom_tat_tach_file_at(tmp_path):
    for duoi, ti_le in (("_cVgop", 0.5), ("_cVgop_at", 0.1)):
        k = [{"scenario_id": "x", "bp": bp, "victim_type": "adaptive", "kieu": kieu, "seed": 10,
              "dc_excess": 10.0 * (1 if bp == "khong" else ti_le), "dc_farm_pnl": 0.0} for bp in ("khong", "cap05") for kieu in ("goc", "tim")]
        pd.DataFrame(k).to_csv(tmp_path / f"kiem{duoi}.csv", index=False)
        pd.DataFrame([{"scenario_id": "x", "bp": bp, "victim_type": "adaptive", "obj_tot": 1, "obj_goc": 1, **tk.THETA_GOC}
                      for bp in ("khong", "cap05")]).to_csv(tmp_path / f"tham_so{duoi}.csv", index=False)
    for at, can in ((False, -50), (True, -90)):
        b = tk.tom_tat(tmp_path, c_V_gop=True, arb_truoc=at).set_index("bp")
        assert b.loc["cap05", "goc_%"] == pytest.approx(can) and b.loc["cap05", "n_cap"] == 1


def test_tim_kiem_ten_file_mac_dinh(tmp_path):
    goc = Path(__file__).resolve().parents[2]
    mt = {**os.environ, "PYTHONPATH": str(goc), "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    p = subprocess.run([sys.executable, "-W", "ignore", "-m", "scenarios.tim_kiem_tan_cong", "--vu", "KHONG_CO", "--c_V_gop", "--arb_truoc"],
                       cwd=tmp_path, env=mt, capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert p.returncode == 0, p.stderr[-1500:]
    assert "ket_qua/gd2/tim_kiem/kiem_cVgop_at.csv" in p.stdout.replace("\\", "/"), p.stdout[-600:]

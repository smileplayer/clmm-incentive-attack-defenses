"""E3 phần B: tìm kiếm hộp đen với không gian né (đặc tả DAC_TA_E3_CON_THIEU.md, B1 đến B4)."""
import csv
import importlib.util
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import scenarios.tim_kiem_tan_cong as tk
from scenarios.batch import FILE_TO_HOP, cau_hinh, cau_hinh_bien_the
from scenarios.quet_gd2 import BIEN_PHAP_TDSC, dong_ket_qua

GOC = Path(__file__).resolve().parents[2]
DS = json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))
VU = DS[0]
V12 = next(v for v in DS if v["id"] == "L27_12")
BT = "f001_sau045_that"
AD = "adaptive"
THEM = ("tuoi", "w", "bac_thang", "buoc", "rua", "dem")


def _doc(p):
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _bang_nhau(a, b):
    assert list(a) == list(b)
    for k in a:
        x, y = a[k], b[k]
        if isinstance(x, float) and np.isnan(x):
            assert np.isnan(y), k
        else:
            assert x == y, k


def _ban_head(tmp_path):
    p = subprocess.run(["git", "show", "HEAD:scenarios/tim_kiem_tan_cong.py"], cwd=GOC, capture_output=True)
    if p.returncode:
        pytest.skip("không có git")
    f = tmp_path / "tk_head.py"
    f.write_bytes(p.stdout)
    spec = importlib.util.spec_from_file_location("tk_head", f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_khong_gian_cu_trung_ban_HEAD(tmp_path, monkeypatch):
    cu = _ban_head(tmp_path)

    def chay(m, bp, vt):
        day = []

        def gia(vu, bp, victim, th, seeds=None):
            day.append(dict(th))
            return -(np.log(th["m"]) - 0.7) ** 2 - ((th["t_0"] - 120) / 50) ** 2 + 0.1 * th["dump_steps"]
        monkeypatch.setattr(m, "muc_tieu", gia)
        return m.tim_kiem(VU, bp, vt, 200), day

    for bp, vt in (("khong", "omniscient"), ("cap05", AD), ("phat168", AD)):
        assert chay(tk, bp, vt) == chay(cu, bp, vt)
    r1, r2 = np.random.default_rng(3), np.random.default_rng(3)
    for _ in range(20):
        a, b = tk.mau_ngau_nhien(r1), cu.mau_ngau_nhien(r2)
        assert a == b
        assert tk.mau_lan_can(r1, a, 0.5) == cu.mau_lan_can(r2, b, 0.5)
        assert tk.cau_hinh_luot(VU, "cap05", AD, a) == cu.cau_hinh_luot(VU, "cap05", AD, b)
    assert tk.duoi_file("cu", None, False, False, False) == ""
    assert tk.duoi_file("cu", None, False, True, True) == "_cVgop_at"
    assert tk.duoi_file("ngan", BT, False, True, True) == f"_ngan_{BT}_cVgop_at"
    assert tk.duoi_file("dai", BT, True, False, True) == f"_dai_{BT}_rong_at"
    assert list(tk.THETA_GOC) == list(cu.THETA_GOC) and set(tk.BANG_TK) == set(cu.BANG_TK)


def test_dong_kiem_cu_trung_ban_HEAD_va_du_cot(tmp_path):
    cu = _ban_head(tmp_path)
    th = dict(tk.THETA_GOC, m=2.0, t_0=120, dump_steps=4)
    a = tk.lam_viec(VU, "cap05", AD, 1, [0], [10], th, set())["kiem"]
    b = cu.lam_viec(VU, "cap05", AD, 1, [0], [10], th, set())["kiem"]
    assert len(a) == len(b) == 2
    for x, y in zip(a, b):
        _bang_nhau(y, {k: x[k] for k in y})
        for c in ("loi_tang_them", "chi_phi_ne", "chi_phi_c_K", "chuan_bi"):
            assert c in x, c
        assert x["chi_phi_c_K"] == 0 and x["chi_phi_ne"] == 0


def test_bang_bien_phap_moi():
    assert set(tk.BANG_TK_MOI) == set(tk.BANG_TK) | {"pwr", "pwrd"}
    for b in ("pwr", "pwrd"):
        assert tk.BANG_TK_MOI[b] == BIEN_PHAP_TDSC[b]


@pytest.mark.parametrize("tham, ten", [
    (dict(bp_chon=["cap05", "cap5"]), "cap5"),
    (dict(victim_chon=["adaptiv"]), "adaptiv"),
    (dict(bp_chon=["pwrd"]), "ngan"),
    (dict(khong_gian="ngan"), "bien_the"),
    (dict(khong_gian="dai"), "bien_the"),
    (dict(khong_gian="ngan", bien_the="nen_that"), "f001"),
    (dict(khong_gian="ngan", bien_the="f001_khong_co"), "f001_khong_co"),
])
def test_ten_la_va_thieu_bien_the_bao_loi(tmp_path, tham, ten):
    with pytest.raises(ValueError, match=ten):
        tk.chay(2, tmp_path, ds_vu=[VU], **tham)
    assert not list(tmp_path.iterdir())


def test_vu_la_chi_canh_bao(tmp_path, capsys):
    tk.chay(2, tmp_path, ds_vu=[VU], vu_chon=["KHONG_CO"])
    ra = capsys.readouterr().out
    assert "KHONG_CO" in ra and "0 việc" in ra


@pytest.mark.parametrize("co, ten", [
    (["--bien_phap", "khongco"], "khongco"),
    (["--victim", "la_hoac"], "la_hoac"),
    (["--khong_gian", "ngan", "--nen", "cu"], "bien_the"),
    (["--seed_hl", "11"], "seed_hl"),
    (["--seed_kiem", "0"], "seed_kiem"),
])
def test_dong_lenh_bao_loi(tmp_path, co, ten, capsys):
    with pytest.raises(SystemExit) as e:
        tk.main([*co, "--thu_muc", str(tmp_path), "--vu", "KHONG_CO"])
    assert e.value.code != 0 and ten in capsys.readouterr().err


def test_dong_lenh_seed_va_ten_file(tmp_path, monkeypatch):
    goi = {}
    monkeypatch.setattr(tk, "chay", lambda *a, **k: goi.update(a=a, k=k))
    tk.main(["--thu_muc", str(tmp_path)])
    assert goi["a"][2] == "" and list(goi["a"][6]) == list(range(10)) and list(goi["a"][7]) == list(range(10, 20))
    tk.main(["--thu_muc", str(tmp_path), "--khong_gian", "dai", "--bien_the", BT, "--tru_chi_phi", "--c_V_gop",
             "--arb_truoc", "--seed_hl", "2", "--seed_kiem", "3", "--hau_to", "_a"])
    assert goi["a"][2] == f"_a_dai_{BT}_rong_cVgop_at"
    assert list(goi["a"][6]) == [0, 1] and list(goi["a"][7]) == [10, 11, 12]
    assert goi["k"]["khong_gian"] == "dai" and goi["k"]["bien_the"] == BT and goi["k"]["tru_chi_phi"]
    tk.main(["--thu_muc", str(tmp_path), "--nhanh"])
    assert list(goi["a"][6]) == [0, 1, 2] and list(goi["a"][7]) == [10, 11, 12]


def _hop_le_theta(th, kg):
    assert set(th) == set(tk.TEN_KG[kg])
    assert 0.05 <= th["m"] <= 4.0 and tk.T0_MIN <= th["t_0"] <= tk.T0_MAX
    assert th["tuoi"] in (0, 24, 48, 72, 120, 168, 192, 240, 336) and th["w"] in (1, 2, 3, 5, 10, 20)
    if kg == "dai":
        assert th["bac_thang"] in (0, 1, 2, 3, 4, 6, 8) and th["buoc"] in (12, 24, 48)
        assert th["rua"] in (0, 1) and th["dem"] in (0, 1, 2, 3, 6)
        if th["bac_thang"] == 0:
            assert th["buoc"] == 24 and th["dem"] == 0


@pytest.mark.parametrize("kg", ["ngan", "dai"])
def test_mau_trong_khong_gian(kg):
    goc = tk.THETA_GOC_KG[kg]
    _hop_le_theta(goc, kg)
    assert goc["tuoi"] == 0 and goc["w"] == 1 and goc["m"] == 1.0
    if kg == "dai":
        assert (goc["bac_thang"], goc["buoc"], goc["rua"], goc["dem"]) == (0, 24, 0, 0)
    rng = np.random.default_rng(1)
    ds = [tk.mau_ngau_nhien(rng, kg) for _ in range(400)]
    tot = dict(goc)
    for i in range(400):
        tot = tk.mau_lan_can(rng, tot, 1.0, kg)
        ds.append(tot)
    for th in ds:
        _hop_le_theta(th, kg)
    assert min(t["m"] for t in ds) < 0.1
    assert {t["tuoi"] for t in ds} >= {0, 168, 336} and {t["w"] for t in ds} >= {1, 20}
    if kg == "dai":
        for k, can in (("bac_thang", {0, 8}), ("buoc", {12, 48}), ("rua", {0, 1}), ("dem", {0, 1, 2, 3, 6})):
            assert {t[k] for t in ds} >= can, k


def test_co_dem_toi_duoc_ke_tan_cong():
    th = dict(tk.THETA_GOC_KG["dai"], bac_thang=4, rua=1, dem=6)
    ne = tk.ne_ghep(th)
    assert ne["dem"] == 6 and ne["rua"] is True
    assert tk.cau_hinh_luot(dict(V12, _bien_the=BT), "pwrd", "adaptive", th)["ne"]["dem"]["he_so"] == 6


@pytest.mark.parametrize("kg", ["ngan", "dai"])
def test_cau_hinh_mau_co_steps_hop_le(kg):
    """Cấu hình tim_kiem đưa vào mục tiêu luôn dựng được và steps <= 2160."""
    vu = dict(V12, _bien_the=BT)
    da = []

    def gia(vu, bp, victim, th, seeds=None, ghi=None):
        da.append(dict(th))
        if ghi is not None:
            ghi["chuan_bi"] = 24
        return float(len(da))
    cu, tk.muc_tieu = tk.muc_tieu, gia
    try:
        tk.tim_kiem(vu, "pwr", AD, 40, khong_gian=kg)
    finally:
        tk.muc_tieu = cu
    assert da[0] == tk.THETA_GOC_KG[kg] and len(da) > 30
    for th in da:
        cfg = tk.cau_hinh_luot(vu, "pwr", AD, th)
        assert cfg["steps"] <= 2160 and cfg["bg_tuoi_dau"] == 720 and cfg["defense"]["name"] == "pwr"
        assert cfg["bien_the"] == BT


def test_cau_hinh_bi_loai_khong_tinh_vao_n_thu(monkeypatch):
    goi = {"mau": 0, "loai": 0}
    da = []

    def hop_le(vu, bp, victim, th):
        goi["mau"] += 1
        if goi["mau"] % 2:
            goi["loai"] += 1
            return False
        return True

    def gia(vu, bp, victim, th, seeds=None, ghi=None):
        da.append(th)
        if ghi is not None:
            ghi["chuan_bi"] = 0
        return 0.0
    monkeypatch.setattr(tk, "hop_le", hop_le)
    monkeypatch.setattr(tk, "muc_tieu", gia)
    r = tk.tim_kiem(VU, "pwr", AD, 12, khong_gian="dai")
    assert goi["loai"] >= 11 and r["n_danh_gia"] == len(da) == 12


def test_theta_goc_ngan_trung_tung_bit_dong_ket_qua():
    goc = tk.THETA_GOC_KG["ngan"]
    vu = dict(V12, _bien_the=BT)
    thuong = tk.cau_hinh_luot(vu, "pwr", AD, tk.THETA_GOC)
    cfg = tk.cau_hinh_luot(vu, "pwr", AD, goc)
    assert cfg == dict(thuong, bg_tuoi_dau=720) and "ne" not in cfg
    v = tk.vu_tham_so(vu, goc)
    r0 = dong_ket_qua(v, "pwr", AD, 0, bang=tk.BANG_TK_MOI, bien_the=BT, cfg_them={"bg_tuoi_dau": 720})
    r1 = dong_ket_qua(v, "pwr", AD, 0, bang=tk.BANG_TK_MOI, bien_the=BT,
                      cfg_them={"bg_tuoi_dau": 720, "_ne_ghep": tk.ne_ghep(goc)})
    assert set(r1) - set(r0) == {"von_them", "chi_phi_c_K", "chuan_bi"}
    assert r1["von_them"] == 0 and r1["chi_phi_c_K"] == 0 and r1["chuan_bi"] == 24
    _bang_nhau(r0, {k: r1[k] for k in r0})
    assert tk.loi_tang_them(vu, "pwr", AD, goc, 0) == r0["dc_excess"] + r0["dc_farm_pnl"]


def test_duong_nhe_khop_dong_ket_qua_khi_ne():
    th = dict(tk.THETA_GOC_KG["ngan"], m=0.3, tuoi=48, w=3)
    vu = dict(V12, _bien_the=BT)
    r = dong_ket_qua(tk.vu_tham_so(vu, th), "pwrd", AD, 1, bang=tk.BANG_TK_MOI, bien_the=BT,
                     cfg_them={"bg_tuoi_dau": 720, "_ne_ghep": tk.ne_ghep(th)})
    assert r["t_0"] == th["t_0"] + 48 and r["steps"] == th["t_0"] + 72 + 48
    ghi = {}
    x = tk.loi_tang_them(vu, "pwrd", AD, th, 1, ghi)
    assert x == pytest.approx(r["dc_excess"] + r["dc_farm_pnl"], rel=1e-12, abs=1e-9)
    assert ghi["chuan_bi"] == r["chuan_bi"]
    rong = tk.loi_tang_them(dict(vu, _tru_chi_phi=True), "pwrd", AD, th, 1)
    assert r["chi_phi_c_K"] > 0
    assert rong == pytest.approx(x - r["chi_phi_ne"] - r["chi_phi_c_K"], rel=1e-12, abs=1e-9)


def test_tru_chi_phi_doi_dung_muc_tieu(monkeypatch):
    class Df:
        attrs = {"meta": {"attacker_chi_phi_ne": 3.0, "attacker_chi_phi_von_them": 4.0, "attacker_chuan_bi": 100}}
    monkeypatch.setattr(tk, "run_frame", lambda cfg, seed: Df())
    monkeypatch.setattr(tk, "loi_nhuan_dia_chi", lambda df: {"dc_excess": 10.0 * 1, "dc_farm_pnl": 5.0})
    assert tk.loi_tang_them(VU, "cap05", AD, tk.THETA_GOC, 0) == 15.0
    assert tk.loi_tang_them(dict(VU, _tru_chi_phi=True), "cap05", AD, tk.THETA_GOC, 0) == 8.0
    assert tk.muc_tieu(dict(VU, _tru_chi_phi=True), "cap05", AD, tk.THETA_GOC, [0, 1]) == 8.0
    ghi = {}
    tk.muc_tieu(VU, "cap05", AD, tk.THETA_GOC, [0, 1], ghi)
    assert ghi == {"chuan_bi": 100}


def _gia_dai(vu, bp, victim, th, seeds=None, ghi=None):
    cb = 24 + th["tuoi"] + 168 * th.get("bac_thang", 0)
    if ghi is not None:
        ghi["chuan_bi"] = cb
    return float(cb) - (np.log(th["m"]) - 0.2) ** 2


def test_gioi_han_chuan_bi_30_ngay(monkeypatch):
    monkeypatch.setattr(tk, "muc_tieu", _gia_dai)
    monkeypatch.setattr(tk, "hop_le", lambda *a: True)
    for bp in ("pwr", "pwrd", "cap05"):
        r = tk.tim_kiem(VU, bp, AD, 120, khong_gian="dai")
        sub = r["ngan30"]
        assert set(sub) == set(tk.TEN_KG["dai"])
        assert _gia_dai(None, None, None, sub) == r["obj_ngan30"] <= r["obj_tot"]
        assert 24 + sub["tuoi"] + 168 * sub["bac_thang"] < 720
        assert r["obj_ngan30"] < r["obj_tot"]
        assert r["obj_ngan30"] >= r["obj_goc"]
    assert "ngan30" not in tk.tim_kiem(VU, "pwr", AD, 5, khong_gian="ngan")


def _gia_dong(dem):
    def dkq(vu, bp, victim, seed, bang=None, bien_the="goc", cfg_them=None, cot_them=None):
        dem["kiem"].append((bp, seed, bien_the, dict(cfg_them or {})))
        return {"scenario_id": vu["id"], "bp": bp, "victim_type": victim, "seed": seed, "bien_the": bien_the,
                "dc_excess": 2.0 if bp == "khong" else 1.0, "dc_farm_pnl": 0.0, "chi_phi_ne": 0.0,
                "chi_phi_c_K": 0.0, "chuan_bi": 24, **(cot_them or {})}
    return dkq


@pytest.mark.parametrize("kg, kieu", [("ngan", ("goc", "tim")), ("dai", ("goc", "tim", "tim_ngan30"))])
def test_chay_tiep_va_ba_kieu(tmp_path, monkeypatch, kg, kieu):
    dem = {"mt": 0, "kiem": [], "ti_so": []}

    def mt(*a, **k):
        dem["mt"] += 1
        return _gia_dai(*a, **k)

    def ti_so(vu, bien_the="goc", cfg_them=None):
        dem["ti_so"].append((bien_the, dict(cfg_them)))
        return 2.0
    monkeypatch.setattr(tk, "muc_tieu", mt)
    monkeypatch.setattr(tk, "dong_ket_qua", _gia_dong(dem))
    monkeypatch.setattr(tk, "ti_so_kich_ban", ti_so)
    hau = tk.duoi_file(kg, BT, False, True, True)
    tham = dict(n_thu=6, thu_muc=tmp_path, hau_to=hau, ds_vu=[V12], bp_chon=["khong", "pwr"], victim_chon=[AD],
                seed_hl=[0, 1], seed_kiem=[10], c_V_gop=True, arb_truoc=True, khong_gian=kg, bien_the=BT)
    tk.chay(**tham)
    n_mt, n_kiem = dem["mt"], len(dem["kiem"])
    assert n_mt > 0 and n_kiem == 2 * len(kieu)
    assert dem["ti_so"][0] == (BT, {"bg_tuoi_dau": 720, "arb_truoc_nn": True})
    for bp, seed, bt, them in dem["kiem"]:
        assert bt == BT and them["bg_tuoi_dau"] == 720 and them["he_so_c_V_thich_nghi"] == 2.0
        assert them["arb_truoc_nn"] and set(them["_ne_ghep"]) <= set(THEM) and "tuoi" in them["_ne_ghep"]
    dong = _doc(tmp_path / f"kiem{hau}.csv")
    assert [r["kieu"] for r in dong if r["bp"] == "pwr"] == list(kieu)
    for c in ("loi_tang_them", "chi_phi_ne", "chi_phi_c_K", "chuan_bi", "th_tuoi", "th_w"):
        assert c in dong[0], c
    ts = _doc(tmp_path / f"tham_so{hau}.csv")
    assert len(ts) == 2 and ts[0]["seed_hl"] == "0 1" and "tuoi" in ts[0]
    assert ("obj_ngan30" in ts[0]) == (kg == "dai")
    tk.chay(**tham)
    assert dem["mt"] == n_mt and len(dem["kiem"]) == n_kiem
    truoc = {(r["bp"], r["kieu"]): [r[f"th_{k}"] for k in tk.TEN_KG[kg]] for r in dong}
    tk.chay(**dict(tham, seed_kiem=[10, 11]))
    assert dem["mt"] == n_mt and len(dem["kiem"]) == 2 * n_kiem
    for r in _doc(tmp_path / f"kiem{hau}.csv"):
        assert [r[f"th_{k}"] for k in tk.TEN_KG[kg]] == truoc[(r["bp"], r["kieu"])]
    with pytest.raises(ValueError, match="seed_hl"):
        tk.chay(**dict(tham, seed_hl=[0]))
    with pytest.raises(ValueError, match="n_thu"):
        tk.chay(**dict(tham, n_thu=8))
    bang = tk.tom_tat(tmp_path, c_V_gop=True, arb_truoc=True, khong_gian=kg, bien_the=BT)
    assert set(bang.bp) == {"khong", "pwr"} and (bang.n_cap == 2).all()
    assert bang.set_index("bp").loc["pwr", "goc_%"] == pytest.approx(-50)
    assert ("ngan30_%" in bang.columns) == (kg == "dai")


def test_tom_tat_khong_tron_khong_gian(tmp_path):
    for hau, x in (("", 1.0), ("_a", 1.0), ("_ngan_f001", 2.0), ("_dai_f001", 3.0), ("_f001", 4.0), ("_rong", 5.0),
                   (f"_ngan_{BT}", 6.0)):
        vu = f"v{hau}"
        pd.DataFrame([{"scenario_id": vu, "bp": "khong", "victim_type": AD, "kieu": k, "seed": 10, "dc_excess": x,
                       "dc_farm_pnl": 0.0} for k in ("goc", "tim")]).to_csv(tmp_path / f"kiem{hau}.csv", index=False)
        th = tk.THETA_GOC_KG["dai"]
        pd.DataFrame([{"scenario_id": vu, "bp": "khong", "victim_type": AD, "obj_tot": 1, "obj_goc": 1,
                       **th}]).to_csv(tmp_path / f"tham_so{hau}.csv", index=False)
    for tham, n, tv in ((dict(), 2, 1.0), (dict(khong_gian="ngan", bien_the="f001"), 1, 2.0),
                        (dict(khong_gian="dai", bien_the="f001"), 1, 3.0), (dict(bien_the="f001"), 1, 4.0),
                        (dict(tru_chi_phi=True), 1, 5.0), (dict(khong_gian="ngan", bien_the=BT), 1, 6.0)):
        b = tk.tom_tat(tmp_path, **tham)
        assert b.n_cap.sum() == n and b.goc_tv.iloc[0] == tv, tham


def test_tom_tat_ngan30_cung_mau_so_voi_tim(tmp_path):
    """Mẫu số của tim_ngan30 là lợi 'khong' tìm trên cả không gian, nên mức cắt dưới 30 ngày không nhỏ hơn mức cắt chung."""
    loi = {("khong", "goc"): 100, ("khong", "tim"): 400, ("khong", "tim_ngan30"): 200,
           ("pwr", "goc"): 0, ("pwr", "tim"): 60, ("pwr", "tim_ngan30"): 60}
    with open(tmp_path / f"kiem_dai_{BT}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kieu", "scenario_id", "bp", "victim_type", "seed", "dc_excess", "dc_farm_pnl"])
        w.writerows([kieu, "A", bp, "adaptive", 10, x, 0] for (bp, kieu), x in loi.items())
    ten = tk.TEN_KG["dai"]
    with open(tmp_path / f"tham_so_dai_{BT}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario_id", "bp", "victim_type", *ten, "obj_tot", "obj_goc"])
        w.writerows(["A", bp, "adaptive", *[tk.THETA_GOC_KG["dai"][k] for k in ten], 1, 0] for bp in ("khong", "pwr"))
    b = tk.tom_tat(tmp_path, khong_gian="dai", bien_the=BT).set_index("bp")
    assert b.loc["pwr", "tim_%"] == pytest.approx(-85) and b.loc["pwr", "ngan30_%"] == pytest.approx(-85)
    assert b.loc["khong", "ngan30_%"] == pytest.approx(-50) and b.loc["pwr", "goc_%"] == pytest.approx(-100)


def test_goc_theo_co_tuong_tu_chon(tmp_path, monkeypatch):
    """--co_tuong: θ gốc của ngan/dai dùng cỡ tường tự chọn khi chưa phòng thủ, riêng cho từng nạn nhân."""
    monkeypatch.setattr(tk, "muc_tieu", lambda vu, bp, victim, th, seeds=None, *a: -abs(th["m"] - 0.3))
    monkeypatch.setattr(tk, "dong_ket_qua", _gia_dong({"kiem": []}))
    co = {("L27_12", "adaptive"): 0.25, ("L27_12", "omniscient"): 0.5}
    hau = tk.duoi_file("ngan", BT, False, False, False, True)
    assert hau == f"_ngan_{BT}_tuchon"
    tham = dict(n_thu=1, thu_muc=tmp_path, hau_to=hau, ds_vu=[V12], bp_chon=["pwr"], seed_hl=[0], seed_kiem=[10],
                khong_gian="ngan", bien_the=BT)
    tk.chay(**tham, co_tuong=co)
    m = {(r["victim_type"], r["kieu"]): float(r["th_m"]) for r in _doc(tmp_path / f"kiem{hau}.csv")}
    assert m == {("adaptive", "goc"): 0.25, ("adaptive", "tim"): 0.25, ("omniscient", "goc"): 0.5, ("omniscient", "tim"): 0.5}
    with pytest.raises(ValueError, match="cỡ tường"):
        tk.chay(**tham, co_tuong={k: 0.1 for k in co})
    with pytest.raises(ValueError, match="thiếu"):
        tk.chay(**dict(tham, hau_to="_x"), co_tuong={("L27_12", "adaptive"): 0.25})
    with pytest.raises(ValueError, match="co_tuong"):
        tk.chay(**dict(tham, hau_to="_y", khong_gian="cu", bien_the=None, bp_chon=["khong"]), co_tuong=co)


def test_co_tuong_tu_dong_lenh(tmp_path, monkeypatch):
    goi = {}
    monkeypatch.setattr(tk, "chay", lambda *a, **k: goi.update(a=a, k=k))
    monkeypatch.setattr(tk, "doc_co_tuong", lambda *a: goi.update(doc=a) or {"x": 1})
    tk.main(["--thu_muc", str(tmp_path), "--khong_gian", "dai", "--bien_the", BT, "--c_V_gop", "--arb_truoc",
             "--co_tuong", "luoi.csv"])
    assert goi["doc"] == ("luoi.csv", BT, True, True) and goi["k"]["co_tuong"] == {"x": 1}
    assert goi["a"][2] == f"_dai_{BT}_tuchon_cVgop_at"
    for tu_chon in (True, False):
        p = Path(f"kiem_dai_{BT}{'_tuchon' if tu_chon else ''}_cVgop_at.csv")
        assert tk._cung_nhom(p, "dai", BT, False, tu_chon) and not tk._cung_nhom(p, "dai", BT, False, not tu_chon)

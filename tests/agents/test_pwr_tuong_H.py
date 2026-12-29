"""Hai phép thử mới của PWR và PWR+D.

A. quet_gd2 --F_pwr: kẻ tấn công chọn cỡ tường (m_LA nhân vào L_A), biện pháp khong, pwr, pwrd; từ 22/12 thêm pwrd1d (cờ
   24 giờ) và pen168 (phạt rút sớm), hai hàng còn thiếu của bảng chính. --bp chọn chạy một phần biện pháp.
B. H dài hơn: quet_gd2 --tdsc_H (pwr336, pwr504, pwrd336, pwrd504, cùng ô với --tdsc) và quet_vu_that --pwr --bp.
C. quet_gd2 --chia i/n rồi --gop cho đúng tập dòng của bản chạy một mạch, chạy tiếp không lặp dòng.
"""
import csv
from collections import Counter

import pytest

from defenses.pld import PLD
from defenses.pwr import PWR
from defenses.pwrd import PWRD
from engine import Pool, sqrt_price_at_tick
from scenarios import quet_gd2, quet_vu_that
from scenarios.quet_gd2 import BIEN_PHAP_TDSC, KHOA_F, KHOA_TDSC, LOAI_VICTIM, chay, danh_sach_viec

BP_F_PWR = ["khong", "pwr", "pwrd", "pwrd1d", "pen168"]
BP_H = ["pwr336", "pwr504", "pwrd336", "pwrd504"]
M_MAC_DINH = [0.05, 0.1, 0.15, 0.25, 0.5, 1.0]
CFG_TDSC = {"bg_tuoi_dau": 720, "pwr_bong": True}


def test_bang_bien_phap_f_pwr():
    b = quet_gd2.BIEN_PHAP_F_PWR
    assert list(b) == BP_F_PWR
    assert b["khong"] is None
    assert all(b[x] == BIEN_PHAP_TDSC[x] for x in BP_F_PWR)
    assert b["pwrd1d"]["han_co"] == 24 and b["pen168"] == {"name": "phat", "cua_so": 168}


def test_bang_bien_phap_tdsc_h():
    b = quet_gd2.BIEN_PHAP_TDSC_H
    assert list(b) == BP_H
    for ten, H in (("pwr336", 336), ("pwr504", 504), ("pwrd336", 336), ("pwrd504", 504)):
        goc = BIEN_PHAP_TDSC[ten[:-3]]
        assert b[ten] == dict(goc, H=H)
        assert goc["H"] == 168


def test_luoi_f_pwr_dung_so_luong_va_khoa_duy_nhat():
    assert quet_gd2.M_LA_F_PWR == M_MAC_DINH
    assert quet_gd2.M_LA == [0.25, 0.5, 1.0, 2.0, 4.0]
    viec = danh_sach_viec("F_pwr", seeds=2)
    n_kb = len({v[0]["id"] for v in viec})
    assert n_kb == 30
    assert len(viec) == 30 * len(M_MAC_DINH) * len(BP_F_PWR) * len(LOAI_VICTIM) * 2 == 3600
    khoa = Counter((v[0]["id"], str(v[0]["_m_LA"]), v[1], v[2], str(v[3])) for v in viec)
    assert set(khoa.values()) == {1}
    assert {v[0]["_m_LA"] for v in viec} == set(M_MAC_DINH)
    assert {v[1] for v in viec} == set(BP_F_PWR)
    for vu, bp, vt, sd, fs, bang, ex in viec:
        assert bang is quet_gd2.BIEN_PHAP_F_PWR and fs is None
        assert ex["cfg"] == {"khong_ke_tan_cong": False, **CFG_TDSC}
        assert ex["cot"] == {}


def test_luoi_f_pwr_nhan_m_la_tuy_chon(monkeypatch):
    monkeypatch.setattr(quet_gd2, "M_LA_F_PWR", [0.3, 2.0])
    viec = danh_sach_viec("F_pwr", seeds=1, nhanh=True)
    assert {v[0]["_m_LA"] for v in viec} == {0.3, 2.0}
    assert len(viec) == 2 * 2 * len(BP_F_PWR) * len(LOAI_VICTIM)


def test_luoi_tdsc_h_dung_so_luong_khoa_va_cung_o_voi_tdsc():
    viec = danh_sach_viec("tdsc_H", seeds=2)
    goc = [v for v in danh_sach_viec("tdsc", seeds=2) if v[1] == "pwr"]
    assert "tdsc_H" in quet_gd2.TDSC_CHE_DO
    assert len(viec) == 30 * len(BP_H) * len(LOAI_VICTIM) * 2 * 2 == 960
    khoa = Counter((v[0]["id"], v[1], v[2], str(v[6]["cot"]["ke_tan_cong"]), str(v[3])) for v in viec)
    assert set(khoa.values()) == {1}
    assert {v[1] for v in viec} == set(BP_H)
    o_goc = {(v[0]["id"], v[2], v[3], v[6]["cot"]["ke_tan_cong"]) for v in goc}
    for bp in BP_H:
        assert {(v[0]["id"], v[2], v[3], v[6]["cot"]["ke_tan_cong"]) for v in viec if v[1] == bp} == o_goc
    for vu, bp, vt, sd, fs, bang, ex in viec:
        assert bang is quet_gd2.BIEN_PHAP_TDSC_H and fs is None
        assert ex["cfg"] == {"khong_ke_tan_cong": ex["cot"]["ke_tan_cong"] == 0, **CFG_TDSC}


@pytest.mark.parametrize("ten,H", [("pwr336", 336), ("pwr504", 504), ("pwrd336", 336), ("pwrd504", 504)])
def test_h_toi_duoc_pwr_va_pld(ten, H):
    d = quet_gd2.BIEN_PHAP_TDSC_H[ten]
    assert PWR.tu_defense(d).H == H
    if ten.startswith("pwrd"):
        p = PWRD.tu_defense(d)
        assert isinstance(p.pld, PLD) and p.pld.H == H and p.han_co is None
        assert p.pld.H_D == 720


def test_h_toi_duoc_run_qua_dong_ket_qua(monkeypatch):
    thay = []
    goc_pwr, goc_pwrd = PWR.tu_defense.__func__, PWRD.tu_defense.__func__

    def ghi_pwr(cls, defense):
        p = goc_pwr(cls, defense)
        thay.append(("pwr", p.H))
        return p

    def ghi_pwrd(cls, defense, ton_kho=None):
        p = goc_pwrd(cls, defense, ton_kho)
        thay.append(("pld", p.pld.H))
        return p
    monkeypatch.setattr(PWR, "tu_defense", classmethod(ghi_pwr))
    monkeypatch.setattr(PWRD, "tu_defense", classmethod(ghi_pwrd))
    vu, bp, vt, sd, fs, bang, ex = next(v for v in danh_sach_viec("tdsc_H", seeds=1, nhanh=True)
                                        if v[1] == "pwrd504" and v[2] == "adaptive" and v[6]["cot"]["ke_tan_cong"] == 1)
    r = quet_gd2.dong_ket_qua(vu, bp, vt, sd, fs, bang, "f001", ex["cfg"], ex["cot"])
    assert ("pwr", 504) in thay and ("pld", 504) in thay
    assert r["bp"] == "pwrd504" and r["ke_tan_cong"] == 1


def test_m_la_nhan_dung_l_a():
    viec = [v for v in danh_sach_viec("F_pwr", seeds=1, nhanh=True) if v[1] == "pwr" and v[2] == "omniscient"]
    theo_m = {v[0]["_m_LA"]: v for v in viec}
    r = {}
    for m in (0.25, 1.0):
        vu, bp, vt, sd, fs, bang, ex = theo_m[m]
        r[m] = quet_gd2.dong_ket_qua(vu, bp, vt, sd, fs, bang, "f001", ex["cfg"], ex["cot"])
    assert r[0.25]["m_LA"] == 0.25 and r[1.0]["m_LA"] == 1.0
    assert r[0.25]["L_A"] == pytest.approx(0.25 * r[1.0]["L_A"])
    assert r[0.25]["c_V"] == pytest.approx(r[1.0]["c_V"])
    assert r[0.25]["k_thuc"] == pytest.approx(0.25 * r[1.0]["k_thuc"])


def _chay_main(monkeypatch, argv):
    bat = []
    monkeypatch.setattr(quet_gd2, "chay", lambda *a, **k: bat.append((a, k)))
    monkeypatch.setattr(quet_gd2, "M_LA", list(quet_gd2.M_LA))
    monkeypatch.setattr(quet_gd2, "M_LA_F_PWR", list(quet_gd2.M_LA_F_PWR))
    quet_gd2.main(argv)
    return bat[0]


@pytest.mark.parametrize("argv,ten", [
    (["--tdsc", "--nen", "cu"], "ket_qua/gd2/tomtat_tdsc_f001.csv"),
    (["--tdsc", "--c_V_gop"], "ket_qua/gd2/tomtat_tdsc_f001_cVgop.csv"),
    (["--tdsc_heso", "--nen", "cu"], "ket_qua/gd2/tomtat_tdsc_heso_f001.csv"),
    (["--tdsc_nn", "--c_V_gop"], "ket_qua/gd2/tomtat_tdsc_nn_f001_cVgop.csv"),
    (["--F", "--nen", "cu"], "ket_qua/gd2/tomtat_F_v4.csv"),
    (["--F", "--phien", "v5", "--bien_the", "f001", "--c_V_gop"], "ket_qua/gd2/tomtat_F_f001_v5_cVgop.csv"),
    (["--farm"], "ket_qua/gd2/tomtat_farm_v4.csv"),
    ([], "ket_qua/gd2/tomtat_v4.csv"),
])
def test_che_do_cu_giu_ten_file_mac_dinh(monkeypatch, argv, ten):
    a, k = _chay_main(monkeypatch, argv)
    assert a[1].as_posix() == ten
    assert k.get("chia") is None


def test_ten_file_mac_dinh_che_do_moi(monkeypatch):
    a, k = _chay_main(monkeypatch, ["--F_pwr", "--nen", "cu"])
    assert a[1].as_posix() == "ket_qua/gd2/tomtat_Fpwr_f001.csv" and k["F_pwr"] is True and a[8] is False
    a, k = _chay_main(monkeypatch, ["--F_pwr", "--c_V_gop"])
    assert a[1].as_posix() == "ket_qua/gd2/tomtat_Fpwr_f001_cVgop.csv"
    a, k = _chay_main(monkeypatch, ["--tdsc_H", "--c_V_gop"])
    assert a[1].as_posix() == "ket_qua/gd2/tomtat_tdsc_H_f001_cVgop.csv" and k["tdsc_H"] is True
    a, k = _chay_main(monkeypatch, ["--tdsc_H", "--bien_the", "f001_sau045_that"])
    assert a[1].as_posix() == "ket_qua/gd2/tomtat_tdsc_H_f001_sau045_that.csv"
    assert a[6] == "f001_sau045_that"
    a, k = _chay_main(monkeypatch, ["--F_pwr", "--m_LA", "0.3,2"])
    assert quet_gd2.M_LA_F_PWR == [0.3, 2.0] and quet_gd2.M_LA == [0.25, 0.5, 1.0, 2.0, 4.0]
    monkeypatch.undo()
    a, k = _chay_main(monkeypatch, ["--F", "--m_LA", "0.3"])
    assert quet_gd2.M_LA == [0.3] and quet_gd2.M_LA_F_PWR == M_MAC_DINH


def test_m_la_chi_dung_voi_f_hoac_f_pwr(monkeypatch):
    with pytest.raises(SystemExit):
        _chay_main(monkeypatch, ["--tdsc", "--m_LA", "0.3"])


def test_che_do_cu_giu_danh_sach_viec():
    assert len(danh_sach_viec("F", seeds=2)) == 30 * 5 * 7 * 2 * 2
    assert len(danh_sach_viec("tdsc", seeds=1)) == 30 * len(BIEN_PHAP_TDSC) * 2 * 2 + 30
    assert len(danh_sach_viec("tdsc_heso", seeds=1)) == 30 * 3 * 2 * 2
    assert list(BIEN_PHAP_TDSC) == ["khong", "cap50", "cap05", "delay168", "warn40", "dyncap", "pen168", "pwr", "pwrd",
                                    "pwrd1d"]
    assert quet_gd2.TDSC_CHE_DO[:5] == ("tdsc", "tdsc_wid", "tdsc_cu", "tdsc_heso", "tdsc_nn")
    assert quet_gd2.KHOA_F == ["scenario_id", "m_LA", "bp", "victim_type", "seed"]


def test_quet_vu_that_pwr_mac_dinh_khong_doi(monkeypatch, tmp_path):
    q = quet_vu_that
    cu = ["khong", "cap50", "cap25", "cap05", "delay168", "warn15", "warn40", "dyncap"]
    assert list(q.BP_VU) == cu
    assert list(q.BP_VU_PWR) == cu + ["pwr", "pwrd", "pwrd1d"]
    assert list(q.BP_VU_PWR_H) == cu + ["pwr", "pwrd", "pwrd1d"] + BP_H + ["tat_thuong"]
    for ten in BP_H:
        assert q.BP_VU_PWR_H[ten] == quet_gd2.BIEN_PHAP_TDSC_H[ten]
    bat = []
    _gia_vu(monkeypatch, bat)
    q.chay(1, tmp_path / "mac_dinh.csv", pwr=True)
    assert {b[1] for b in bat} == set(q.BP_VU_PWR)
    assert len(bat) == 2 * len(q.BP_VU_PWR) * 2


def _gia_vu(monkeypatch, bat):
    q = quet_vu_that
    monkeypatch.setattr(q, "danh_sach_vu", lambda k_max=0.99, min_=False: [
        {"id": "A", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.5},
        {"id": "B", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.6}])

    def gia(vu, bp, vt, sd, fs, bang, bien_the, cfg_them=None, cot_them=None):
        bat.append((vt, bp, vu["id"], sd, bang[bp], dict(cfg_them or {}), quet_gd2.run_frame.__name__))
        return {"scenario_id": vu["id"], "bp": bp, "victim_type": vt, "seed": sd, "x": sd}
    monkeypatch.setattr(q, "dong_ket_qua", gia)


def test_quet_vu_that_bp_moi_chi_chay_khi_neu(monkeypatch, tmp_path):
    q = quet_vu_that
    bat = []
    _gia_vu(monkeypatch, bat)
    q.chay(1, tmp_path / "h.csv", pwr=True, bp=["pwr336", "pwrd336", "pwr504", "pwrd504"])
    assert {b[1] for b in bat} == set(BP_H)
    assert len(bat) == 2 * 4 * 2
    for vt, bp, vu, sd, defense, cfg, ten_run in bat:
        assert defense == quet_gd2.BIEN_PHAP_TDSC_H[bp]
        assert cfg["bg_tuoi_dau"] == 720 and cfg["pwr_bong"] is True
        assert ten_run == "nhe"
    assert q.chon_bien_phap(q.BP_VU_PWR_H, ["pwr336", "pwrd504"], True) == ["pwr336", "pwrd504"]
    with pytest.raises(ValueError, match="pwr336"):
        q.chay(1, tmp_path / "k.csv", pwr=False, bp=["pwr336"])


def test_quet_vu_that_meta_nhe_ap_cho_bien_phap_moi():
    from scenarios.quet_vu_that import chay_nhe_meta

    class Df:
        attrs = {"meta": {"pld_bao_dong": [(1, 2, "a", 3)], "pwr_ghi": {"a": [(1, 1, 1.0)]}}}

    import copy
    goc = quet_gd2.run_frame
    quet_gd2.run_frame = lambda cfg, seed: Df()
    try:
        with chay_nhe_meta():
            df = quet_gd2.run_frame({}, 0)
        m = df.attrs["meta"]
        assert copy.deepcopy(m["pld_bao_dong"]) is m["pld_bao_dong"]
        assert copy.deepcopy(m["pwr_ghi"]) is m["pwr_ghi"]
    finally:
        quet_gd2.run_frame = goc


def _fake_dong(vu, bp, vt, sd, fs, bang, bien_the, cfg_them=None, cot_them=None):
    co = not cfg_them.get("khong_ke_tan_cong", False)
    r = {"scenario_id": vu["id"], **({} if "_m_LA" not in vu else {"m_LA": vu["_m_LA"]}), "bp": bp,
         "victim_type": vt, "seed": sd, "x": hash((vu["id"], bp, vt, sd, co)) % 1000, **(cot_them or {})}
    if co:
        r.update(loi=sd + 0.5, rieng_ke_tan_cong=1)
    return r


@pytest.fixture
def gia_dong(monkeypatch):
    monkeypatch.setattr(quet_gd2, "dong_ket_qua", _fake_dong)
    return _fake_dong


def _doc(f):
    with open(f, encoding="utf-8", newline="") as fh:
        rd = csv.DictReader(fh)
        return rd.fieldnames, list(rd)


def _khoa(dong, khoa):
    return Counter(tuple(d[k] for k in khoa) for d in dong)


@pytest.mark.parametrize("che,khoa,kw", [("tdsc_H", KHOA_TDSC, {"tdsc_H": True}), ("F_pwr", KHOA_F, {"F_pwr": True})])
@pytest.mark.parametrize("n", [2, 3])
def test_chia_roi_gop_dung_tap_dong_cua_ban_mot_mach(gia_dong, tmp_path, che, khoa, kw, n):
    mot = tmp_path / "mot.csv"
    chay(2, mot, nhanh=True, bien_the="f001", **kw)
    cot_mot, dong_mot = _doc(mot)
    nhieu = tmp_path / "nhieu.csv"
    for i in range(n):
        chay(2, nhieu, nhanh=True, bien_the="f001", chia=(i, n), **kw)
    assert quet_gd2.file_phan(nhieu, 0).exists() and not nhieu.exists()
    tong = sum(len(_doc(quet_gd2.file_phan(nhieu, i))[1]) for i in range(n))
    assert tong == len(dong_mot)
    for i in range(n):
        cot_i, dong_i = _doc(quet_gd2.file_phan(nhieu, i))
        assert cot_i == cot_mot
        assert all(d["scenario_id"] for d in dong_i)
    assert quet_gd2.gop(nhieu, khoa) == len(dong_mot)
    cot_g, dong_g = _doc(nhieu)
    assert cot_g == cot_mot
    assert _khoa(dong_g, khoa) == _khoa(dong_mot, khoa)
    assert set(_khoa(dong_g, khoa).values()) == {1}
    assert sorted(map(tuple, (d.items() for d in dong_g))) == sorted(map(tuple, (d.items() for d in dong_mot)))


def test_bp_chi_chay_bien_phap_neu_ten_roi_chay_not_phan_con_lai(gia_dong, tmp_path):
    """Chạy --bp khong trước (mốc cho E3), sau đó chạy tiếp cả lưới: đủ tập dòng, không lặp, chia phần không đổi."""
    mot, hai = tmp_path / "mot.csv", tmp_path / "hai.csv"
    chay(2, mot, nhanh=True, bien_the="f001", F_pwr=True)
    for i in range(3):
        chay(2, hai, nhanh=True, bien_the="f001", F_pwr=True, chia=(i, 3), bp=["khong"])
    dau = [d for i in range(3) for d in _doc(quet_gd2.file_phan(hai, i))[1]]
    assert {d["bp"] for d in dau} == {"khong"}
    assert len(dau) == sum(d["bp"] == "khong" for d in _doc(mot)[1])
    for i in range(3):
        chay(2, hai, nhanh=True, bien_the="f001", F_pwr=True, chia=(i, 3))
    tat = [d for i in range(3) for d in _doc(quet_gd2.file_phan(hai, i))[1]]
    assert _khoa(tat, KHOA_F) == _khoa(_doc(mot)[1], KHOA_F)
    assert set(_khoa(tat, KHOA_F).values()) == {1}


def test_bp_la_thi_bao_loi(gia_dong, tmp_path):
    with pytest.raises(ValueError, match="khonk"):
        chay(1, tmp_path / "x.csv", nhanh=True, bien_the="f001", F_pwr=True, bp=["khonk"])


def test_bp_tu_dong_lenh(monkeypatch):
    assert _chay_main(monkeypatch, ["--F_pwr"])[1].get("bp") is None
    assert _chay_main(monkeypatch, ["--F_pwr", "--bp", "khong, pwr"])[1]["bp"] == ["khong", "pwr"]


def test_chia_chay_tiep_khong_lap_dong(gia_dong, tmp_path, monkeypatch):
    out = tmp_path / "t.csv"
    mot = tmp_path / "mot.csv"
    chay(2, mot, nhanh=True, bien_the="f001", tdsc_H=True)
    n_mot = len(_doc(mot)[1])
    dung = {"n": 0}

    def hay_dung(*a, **k):
        dung["n"] += 1
        if dung["n"] == 6:
            raise KeyboardInterrupt
        return _fake_dong(*a, **k)
    monkeypatch.setattr(quet_gd2, "dong_ket_qua", hay_dung)
    with pytest.raises(KeyboardInterrupt):
        chay(2, out, nhanh=True, bien_the="f001", tdsc_H=True, chia=(1, 3))
    assert len(_doc(quet_gd2.file_phan(out, 1))[1]) == 5
    monkeypatch.setattr(quet_gd2, "dong_ket_qua", _fake_dong)
    for i in (1, 0, 2):
        chay(2, out, nhanh=True, bien_the="f001", tdsc_H=True, chia=(i, 3))
    chay(2, out, nhanh=True, bien_the="f001", tdsc_H=True, chia=(1, 3))
    assert quet_gd2.gop(out, KHOA_TDSC) == n_mot
    assert set(_khoa(_doc(out)[1], KHOA_TDSC).values()) == {1}
    tong = sum(len(_doc(quet_gd2.file_phan(out, i))[1]) for i in range(3))
    assert tong == n_mot


def test_chia_doi_n_giua_chung_khong_lap(gia_dong, tmp_path):
    out = tmp_path / "t.csv"
    chay(2, out, nhanh=True, bien_the="f001", tdsc_H=True, chia=(0, 4))
    chay(2, out, nhanh=True, bien_the="f001", tdsc_H=True, chia=(0, 2))
    chay(2, out, nhanh=True, bien_the="f001", tdsc_H=True, chia=(1, 2))
    mot = tmp_path / "mot.csv"
    chay(2, mot, nhanh=True, bien_the="f001", tdsc_H=True)
    assert quet_gd2.gop(out, KHOA_TDSC) == len(_doc(mot)[1])


def test_gop_giu_nguyen_van_ban_so(tmp_path):
    out = tmp_path / "g.csv"
    quet_gd2.file_phan(out, 0).write_text("a,b\n1,0.10\n2,1e-05\n", encoding="utf-8")
    quet_gd2.file_phan(out, 1).write_text("a,b\n2,1e-05\n3,\n", encoding="utf-8")
    assert quet_gd2.gop(out, ["a"]) == 3
    assert out.read_text(encoding="utf-8").replace("\r\n", "\n") == "a,b\n1,0.10\n2,1e-05\n3,\n"


def test_main_gop_gop_cac_phan_va_thoat(gia_dong, tmp_path, monkeypatch):
    out = tmp_path / "t.csv"
    for i in range(2):
        chay(1, out, nhanh=True, bien_the="f001", tdsc_H=True, chia=(i, 2))
    monkeypatch.setattr(quet_gd2, "dong_ket_qua", lambda *a, **k: pytest.fail("không được chạy lượt nào"))
    quet_gd2.main(["--tdsc_H", "--gop", "--out", str(out)])
    assert len(_doc(out)[1]) == 32


def test_main_chia_truyen_i_n(monkeypatch):
    a, k = _chay_main(monkeypatch, ["--tdsc_H", "--chia", "2/5"])
    assert k["chia"] == (2, 5)


def be_co_tuong(t_tuong=10, k=0.8):
    pool = Pool(0.0001, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    pool.t = 0
    pool.mint("bg:1", -5000, 5000, 1_000_000.0)
    pool.t = t_tuong
    lo = pool.tick
    pool.mint("attacker:0", lo, lo + 1, k / (1 - k) * 1_000_000.0)
    return pool


def test_tuong_264_gio_tuoi_h168_khong_giu_h336_co_giu():
    pool = be_co_tuong(t_tuong=10)
    pool.t = 10 + 264
    kq = pool.swap("farmer:0", False, amount_in=1.0)
    p168, p336, p504 = PWR(H=168), PWR(H=336), PWR(H=504)
    assert p168.y_cua(pool, kq) == 0.0
    assert p168.du_dieu_kien(pool, kq) == pytest.approx(kq.amount_in)
    assert p336.y_cua(pool, kq) == pytest.approx(0.8 * kq.amount_in, rel=1e-9)
    assert p336.du_dieu_kien(pool, kq) == pytest.approx(0.2 * kq.amount_in, rel=1e-9)
    assert p504.y_cua(pool, kq) == pytest.approx(0.8 * kq.amount_in, rel=1e-9)
    assert p336.y_cua_chu(pool, kq, "attacker:0") == pytest.approx(0.8 * kq.amount_in, rel=1e-9)
    assert p168.y_cua_chu(pool, kq, "attacker:0") == 0.0


def test_tuong_tuoi_bang_h_thi_het_giu():
    pool = be_co_tuong(t_tuong=10)
    pool.t = 10 + 336
    kq = pool.quote_swap(zero_for_one=False, amount_in=1.0)
    assert PWR(H=336).y_cua(pool, kq) == 0.0
    pool.t = 10 + 335
    assert PWR(H=336).y_cua(pool, kq) == pytest.approx(0.8, rel=1e-9)

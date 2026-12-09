"""Độ nhạy PWR+D theo hệ số cảnh báo (quet_gd2 --tdsc_heso): LP có khoảng giá chứa tick bị PLD gắn cờ thấy chi phí
cảm nhận × he_so. Bài TDSC dùng 4 (warn40); lưới này chạy thêm 1,5; 2; 10 với cùng kịch bản, seed, loại nạn nhân và
cặp có/không kẻ tấn công như lưới --tdsc, để ghép với hàng khong/pwr/pwrd của file --tdsc có sẵn (cùng KHOA_TDSC).
Với he_so = 1 PWR+D chỉ còn là PWR: nạn nhân thấy chi phí như PWR."""
import csv
from collections import Counter

import pytest

from defenses.pwrd import PWRD
from scenarios import quet_gd2
from scenarios.quet_gd2 import BIEN_PHAP_TDSC, KHOA_TDSC, LOAI_VICTIM, chay, danh_sach_viec, dong_ket_qua


def bien_phap_he_so(muc):
    return quet_gd2.bien_phap_he_so(muc)


def test_muc_he_so_mac_dinh():
    assert quet_gd2.HE_SO_PWRD == (1.5, 2.0, 10.0)
    bang = bien_phap_he_so(quet_gd2.HE_SO_PWRD)
    assert list(bang) == ["pwrd15", "pwrd20", "pwrd100"]
    for bp, h in zip(bang, quet_gd2.HE_SO_PWRD):
        assert bang[bp] == dict(BIEN_PHAP_TDSC["pwrd"], he_so=h)
    assert bien_phap_he_so([4.0]) == {"pwrd40": dict(BIEN_PHAP_TDSC["pwrd"], he_so=4.0)}


def test_luoi_heso_cung_kich_ban_seed_nan_nhan_nhu_luoi_tdsc():
    viec = danh_sach_viec("tdsc_heso", seeds=2)
    goc = [v for v in danh_sach_viec("tdsc", seeds=2) if v[1] == "pwrd"]
    bang = bien_phap_he_so(quet_gd2.HE_SO_PWRD)
    assert {v[1] for v in viec} == set(bang)
    dem = Counter()
    for vu, bp, vt, sd, fs, bg, ex in viec:
        assert bg == bang and fs is None
        assert ex["cfg"] == {"khong_ke_tan_cong": ex["cot"]["ke_tan_cong"] == 0, "bg_tuoi_dau": 720, "pwr_bong": True}
        dem[(vu["id"], bp, vt, sd, ex["cot"]["ke_tan_cong"])] += 1
    assert set(dem.values()) == {1}
    o_goc = {(v[0]["id"], v[2], v[3], v[6]["cot"]["ke_tan_cong"]) for v in goc}
    for bp in bang:
        assert {(k[0], k[2], k[3], k[4]) for k in dem if k[1] == bp} == o_goc
    assert len(viec) == len(bang) * len(goc)
    assert {v[0]["id"]: v[0] for v in viec} == {v[0]["id"]: v[0] for v in goc}


def test_luoi_heso_nhan_muc_tuy_chon_va_nhanh():
    viec = danh_sach_viec("tdsc_heso", seeds=3, he_so=[4.0])
    assert {v[1] for v in viec} == {"pwrd40"}
    assert all(v[5]["pwrd40"]["he_so"] == 4.0 for v in viec)
    nh = danh_sach_viec("tdsc_heso", seeds=3, nhanh=True)
    assert len({v[0]["id"] for v in nh}) == 2 and {v[3] for v in nh} == {0}


@pytest.mark.parametrize("bp,h", [("pwrd15", 1.5), ("pwrd20", 2.0), ("pwrd100", 10.0)])
def test_he_so_toi_pwrd_va_cong_bo(bp, h):
    from engine import Pool, sqrt_price_at_tick
    d = PWRD.tu_defense(bien_phap_he_so(quet_gd2.HE_SO_PWRD)[bp])
    assert d.he_so == h
    pool = Pool(0.0001, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    pool.t = 0
    pool.mint("bg:1", -5000, 5000, 1e6)
    pool.t = 1000
    pool.sau_mint = lambda pid, o, lo, hi: d.sau_mint(pool, pid, o, lo, hi)
    pool.mint("attacker:0", 0, 1, 99e6)
    assert d.he_so_cong_bo(pool, 0, 1) == h
    assert d.he_so_cong_bo(pool, 1, 2) == 1.0


def test_dong_ket_qua_truyen_he_so_toi_run(monkeypatch):
    goc = PWRD.tu_defense.__func__
    thay = []

    def ghi(cls, defense, ton_kho=None):
        d = goc(cls, defense, ton_kho)
        if d is not None:
            thay.append(d.he_so)
        return d
    monkeypatch.setattr(PWRD, "tu_defense", classmethod(ghi))
    vu, bp, vt, sd, fs, bang, ex = next(v for v in danh_sach_viec("tdsc_heso", seeds=1, nhanh=True)
                                        if v[1] == "pwrd15" and v[2] == "adaptive" and v[6]["cot"]["ke_tan_cong"] == 1)
    r = dong_ket_qua(vu, bp, vt, sd, fs, bang, "f001", ex["cfg"], ex["cot"])
    assert thay == [1.5]
    assert r["bp"] == "pwrd15" and r["ke_tan_cong"] == 1 and r["pld_att"] >= 1


def _cot_nn(df):
    v = df[df.role == "victim"]
    return v[["t", "kind", "owner", "tick_lower", "tick_upper", "liquidity", "amount0", "amount1"]].reset_index(drop=True)


@pytest.mark.parametrize("vt,ke_tan_cong", [("adaptive", 1), ("omniscient", 0)])
def test_he_so_mot_nan_nhan_thay_chi_phi_nhu_pwr(vt, ke_tan_cong):
    """Nạn nhân informed không vào bể bị tấn công dưới PWR ở mọi lượt của lưới; he_so chạm tới họ qua báo động
    PLD trong bể không kẻ tấn công, nên kiểm loại này ở lượt ke_tan_cong = 0."""
    from scenarios.batch import cau_hinh_bien_the
    from scenarios.run import run_frame
    vu = next(v[0] for v in danh_sach_viec("tdsc", seeds=1, nhanh=True))
    cfg = dict(cau_hinh_bien_the(vu, "f001"), victim_type=vt, attacker_farm_share=0.0,
               khong_ke_tan_cong=not ke_tan_cong, bg_tuoi_dau=720, pwr_bong=True)
    a = run_frame(dict(cfg, defense=BIEN_PHAP_TDSC["pwr"]), seed=0)
    b = run_frame(dict(cfg, defense=dict(BIEN_PHAP_TDSC["pwrd"], he_so=1.0)), seed=0)
    c = run_frame(dict(cfg, defense=BIEN_PHAP_TDSC["pwrd"]), seed=0)
    assert b.attrs["meta"]["pld_bao_dong"]
    assert len(_cot_nn(a)) > 0
    assert _cot_nn(b).equals(_cot_nn(a))
    assert not _cot_nn(c).equals(_cot_nn(a))


def test_chay_tdsc_heso_ghi_file_rieng_va_noi_tiep(tmp_path, monkeypatch):
    monkeypatch.setattr(quet_gd2, "HE_SO_PWRD", (1.5,))
    out = tmp_path / "heso.csv"
    chay(1, out, nhanh=True, bien_the="f001", tdsc_heso=True)
    with out.open(encoding="utf-8") as f:
        rd = csv.DictReader(f)
        assert set(KHOA_TDSC) <= set(rd.fieldnames)
        dong = list(rd)
    assert len(dong) == 2 * 1 * len(LOAI_VICTIM) * 2
    assert {d["bp"] for d in dong} == {"pwrd15"}
    assert {d["ke_tan_cong"] for d in dong} == {"0", "1"}
    chay(1, out, nhanh=True, bien_the="f001", tdsc_heso=True)
    with out.open(encoding="utf-8") as f:
        assert len(list(csv.DictReader(f))) == len(dong)


def test_ten_file_mac_dinh_khong_de_file_tdsc():
    assert quet_gd2.file_tdsc_heso("f001") == "ket_qua/gd2/tomtat_tdsc_heso_f001.csv"
    assert quet_gd2.file_tdsc_heso("f001_sau045_that") == "ket_qua/gd2/tomtat_tdsc_heso_f001_sau045_that.csv"


"""Bảng phân tích (metrics.e2_tdsc.bang_he_so): ghép file --tdsc_heso với hàng khong/pwr/pwrd của file --tdsc, mỗi
he_so × chỉ số × loại nạn nhân một mức giảm ghép cặp như Table 2 (1 − mean(có)/mean(không), bootstrap cụm hai tầng),
cộng hai tỉ số trả lời câu hỏi "cảnh báo yếu còn giữ bao nhiêu": so_4 = mức(h) / mức(4) và
them_pwr = (mức(h) − mức(PWR)) / (mức(4) − mức(PWR)), phần tăng thêm của PWR+D so với PWR còn lại ở hệ số h.
PWR được coi là he_so = 1 (test_he_so_mot_nan_nhan_thay_chi_phi_nhu_pwr)."""
import math

CAT = {"pwr": 0.5, "pwrd15": 0.6, "pwrd20": 0.7, "pwrd": 0.9, "pwrd100": 0.95}
LOSS = {"pwr": 0.4, "pwrd15": 0.5, "pwrd20": 0.6, "pwrd": 0.8, "pwrd100": 0.9}
VOL_ATT = {"pwr": 0.3, "pwrd15": 0.32, "pwrd20": 0.34, "pwrd": 0.4, "pwrd100": 0.5}
VOL_NO = {"pwr": 0.05, "pwrd15": 0.06, "pwrd20": 0.07, "pwrd": 0.1, "pwrd100": 0.2}
HE = {"pwr": 1.0, "pwrd15": 1.5, "pwrd20": 2.0, "pwrd": 4.0, "pwrd100": 10.0}


def _bang_gia(n_kb=4, n_sd=3, nhieu=0.0):
    import pandas as pd
    rows = []
    for s in range(n_kb):
        for e in range(n_sd):
            for vt in ("omniscient", "adaptive"):
                for co in (1, 0):
                    d0, l0, v0 = 100.0 * (s + 1) + 10 * e, 50.0 * (s + 1), 1000.0 * (s + 1) + e
                    for i, bp in enumerate(("khong", *CAT)):
                        z = 1.0 + nhieu * math.sin(7 * s + 3 * e + 5 * i)
                        c, lo, va, vn = (0.0, 0.0, 0.0, 0.0) if bp == "khong" else (CAT[bp], LOSS[bp], VOL_ATT[bp],
                                                                                     VOL_NO[bp])
                        rows.append(dict(scenario_id=f"S{s}", seed=e, victim_type=vt, ke_tan_cong=co, bp=bp, breached=1.0,
                                         loi_tang_them=(1 - c) * d0 * z if co else math.nan,
                                         victim_loss_full=(math.nan if not co or (e == 2 and bp == "pwrd15")
                                                           else (1 - lo) * l0 * z),
                                         vol_farmer=(1 - va) * v0 * z if co else (1 - vn) * 2 * v0 * z))
    df = pd.DataFrame(rows)
    return (df[df.bp.isin(["khong", "pwr", "pwrd"])].reset_index(drop=True),
            df[df.bp.isin(["pwrd15", "pwrd20", "pwrd100"])].reset_index(drop=True))


def test_he_so_cua_bp():
    from metrics.e2_tdsc import he_so_cua_bp
    assert [he_so_cua_bp(b) for b in ("pwr", "pwrd15", "pwrd20", "pwrd", "pwrd40", "pwrd100")] == [1.0, 1.5, 2.0, 4.0,
                                                                                                  4.0, 10.0]
    assert he_so_cua_bp("khong") is None and he_so_cua_bp("pwrd1d") is None and he_so_cua_bp("cap50") is None


def test_bang_he_so_muc_giam_va_ti_so():
    from metrics.e2_tdsc import bang_he_so
    cu, moi = _bang_gia()
    b = bang_he_so(cu, moi, B=40)
    assert set(b.loai) == {"adaptive", "omniscient"}
    assert set(b.chi_so) == {"cut", "lossCut", "volLossAtt", "volLossNo"}
    assert len(b) == 2 * 4 * 5
    r = b.set_index(["loai", "chi_so", "he_so"])
    for bp, h in HE.items():
        for loai in ("adaptive", "omniscient"):
            for chi_so, muc in (("cut", CAT), ("lossCut", LOSS), ("volLossAtt", VOL_ATT), ("volLossNo", VOL_NO)):
                x = r.loc[(loai, chi_so, h)]
                assert x.bp == bp
                for k in ("diem", "lo", "hi"):
                    assert x[k] == pytest.approx(muc[bp])
                for k in ("so_4", "so_4_lo", "so_4_hi"):
                    assert x[k] == pytest.approx(muc[bp] / muc["pwrd"])
                for k in ("them_pwr", "them_pwr_lo", "them_pwr_hi"):
                    assert x[k] == pytest.approx((muc[bp] - muc["pwr"]) / (muc["pwrd"] - muc["pwr"]))


def test_bang_he_so_muc_va_khoang_nhu_table2():
    import pandas as pd
    from metrics.e2_tdsc import bang_he_so, giam_ghep_cap
    cu, moi = _bang_gia(n_kb=6, n_sd=4, nhieu=0.3)
    b = bang_he_so(cu, moi, B=200).set_index(["loai", "chi_so", "bp"])
    gop = pd.concat([cu, moi])
    for bp in ("pwrd", "pwrd15"):
        assert tuple(b.loc[("adaptive", "cut", bp), ["diem", "lo", "hi"]]) == pytest.approx(
            giam_ghep_cap(gop, "loi_tang_them", bp, "adaptive", B=200))
        assert tuple(b.loc[("adaptive", "lossCut", bp), ["diem", "lo", "hi"]]) == pytest.approx(
            giam_ghep_cap(gop, "victim_loss_full", bp, "adaptive", B=200, bo_nan=True))
        assert tuple(b.loc[("omniscient", "volLossNo", bp), ["diem", "lo", "hi"]]) == pytest.approx(
            giam_ghep_cap(gop, "vol_farmer", bp, "omniscient", ke_tan_cong=0, B=200))
    for _, x in b.iterrows():
        assert x.lo <= x.diem <= x.hi
        assert x.so_4_lo <= x.so_4 <= x.so_4_hi
    assert b.loc[("adaptive", "cut", "pwrd15")].so_4_hi > b.loc[("adaptive", "cut", "pwrd15")].so_4_lo


def test_bang_he_so_bao_loi_khi_file_moi_thieu_hoac_trung():
    import pandas as pd
    from metrics.e2_tdsc import bang_he_so
    cu, moi = _bang_gia()
    with pytest.raises(ValueError, match="thiếu cặp"):
        bang_he_so(cu, moi.iloc[1:], B=0)
    with pytest.raises(ValueError, match="pwrd.*lấy từ file --tdsc"):
        bang_he_so(cu, pd.concat([moi, cu[cu.bp == "pwrd"]]), B=0)
    with pytest.raises(ValueError, match="he_so"):
        bang_he_so(cu, pd.concat([moi, cu[cu.bp == "pwrd"].assign(bp="pwrd40")]), B=0)


def test_main_he_so_doc_csv_va_ghi_bang(tmp_path):
    import pandas as pd
    from metrics.e2_tdsc import main_he_so
    cu, moi = _bang_gia()
    cu.to_csv(tmp_path / "cu.csv", index=False)
    moi.to_csv(tmp_path / "moi.csv", index=False)
    b = main_he_so(["--he_so", str(tmp_path / "moi.csv"), "--vao", str(tmp_path / "cu.csv"), "--B", "20",
                    "--bang_ra", str(tmp_path / "bang.csv")])
    doc = pd.read_csv(tmp_path / "bang.csv")
    assert len(doc) == len(b) == 40
    x = doc[(doc.loai == "adaptive") & (doc.chi_so == "cut") & (doc.he_so == 1.5)].iloc[0]
    assert x.diem == pytest.approx(CAT["pwrd15"])

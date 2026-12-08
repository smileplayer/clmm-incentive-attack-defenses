"""Lưới E2 của bài TDSC (quet_gd2 --tdsc): mỗi (kịch bản, biện pháp, loại nạn nhân, seed) chạy hai lượt, có và không
có kẻ tấn công, để tính volLossAtt* (so với bể bị tấn công không phòng thủ) và volLossNo* (so với cùng bể không có kẻ
tấn công, Sec. 6.4)."""
import csv
from collections import Counter

import pytest

from scenarios import quet_gd2
from scenarios.quet_gd2 import BIEN_PHAP_TDSC, LOAI_VICTIM, chay, danh_sach_viec, dong_ket_qua


def test_luoi_tdsc_co_hai_luot_moi_o():
    viec = [v for v in danh_sach_viec("tdsc", seeds=2) if v[1] != "khong_nn"]
    dem = Counter()
    for vu, bp, vt, sd, fs, bang, ex in viec:
        assert ex["cfg"]["pwr_bong"] is True  # rewSavedPwrManuf đo trên mọi lượt
        assert bang is BIEN_PHAP_TDSC and fs is None
        assert ex["cfg"]["khong_ke_tan_cong"] == (ex["cot"]["ke_tan_cong"] == 0)
        dem[(vu["id"], bp, vt, sd, ex["cot"]["ke_tan_cong"])] += 1
    assert set(dem.values()) == {1}
    n_kb = len({k[0] for k in dem})
    assert len(viec) == n_kb * len(BIEN_PHAP_TDSC) * len(LOAI_VICTIM) * 2 * 2
    assert {k[1] for k in dem} == set(BIEN_PHAP_TDSC)


def test_luoi_tdsc_co_luot_bo_nan_nhan():
    # wallGainShare (supp S2): metric bài gốc khi bỏ nạn nhân, cùng kịch bản và seed, không phòng thủ
    viec = danh_sach_viec("tdsc", seeds=2)
    nn = [v for v in viec if v[1] == "khong_nn"]
    n_kb = len({v[0]["id"] for v in viec})
    assert len(nn) == n_kb * 2
    assert len({(v[0]["id"], v[3]) for v in nn}) == len(nn)
    for vu, bp, vt, sd, fs, bang, ex in nn:
        assert vt == "omniscient" and bang[bp] is None
        assert ex["cfg"]["n_victims"] == 0 and ex["cfg"]["khong_ke_tan_cong"] is False and ex["cot"]["ke_tan_cong"] == 1


def test_dong_ket_qua_co_cot_e2_moi():
    viec = danh_sach_viec("tdsc", seeds=1, nhanh=True)
    vu, bp, vt, sd, fs, bang, ex = next(v for v in viec if v[1] == "khong" and v[2] == "adaptive"
                                        and v[6]["cot"]["ke_tan_cong"] == 1)
    r = dong_ket_qua(vu, bp, vt, sd, fs, bang, "f001", ex["cfg"], ex["cot"])
    assert r["phi_tuong"] > 0 and 0 < r["pwr_giu_tuong"] <= r["pwr_giu_tong"]
    vu, bp, vt, sd, fs, bang, ex = next(v for v in viec if v[1] == "khong_nn" and v[0]["id"] == vu["id"])
    r = dong_ket_qua(vu, bp, vt, sd, fs, bang, "f001", ex["cfg"], ex["cot"])
    assert r["bp"] == "khong_nn" and r["dc_paper"] == r["dc_paper"]


def test_dong_ket_qua_luot_khong_ke_tan_cong():
    vu, bp, vt, sd, fs, bang, ex = next(v for v in danh_sach_viec("tdsc", seeds=1, nhanh=True)
                                        if v[6]["cot"]["ke_tan_cong"] == 0 and v[1] == "pwr")
    r = dong_ket_qua(vu, bp, vt, sd, fs, bang, "f001", ex["cfg"], ex["cot"])
    assert r["ke_tan_cong"] == 0 and r["bp"] == "pwr"
    assert r["t_rut"] is None
    assert r["vol_farmer"] > 0


def test_chay_tdsc_ghi_va_noi_tiep(tmp_path, monkeypatch):
    monkeypatch.setattr(quet_gd2, "BIEN_PHAP_TDSC", {k: BIEN_PHAP_TDSC[k] for k in ("khong", "pwr")})
    out = tmp_path / "tdsc.csv"
    chay(1, out, nhanh=True, bien_the="f001", tdsc=True)
    with out.open(encoding="utf-8") as f:
        dong = list(csv.DictReader(f))
    assert len(dong) == 2 * 2 * len(LOAI_VICTIM) * 2 + 2  # + lượt bỏ nạn nhân mỗi (kịch bản, seed)
    assert {d["ke_tan_cong"] for d in dong} == {"0", "1"}
    chay(1, out, nhanh=True, bien_the="f001", tdsc=True)
    with out.open(encoding="utf-8") as f:
        assert len(list(csv.DictReader(f))) == len(dong)


# --- width fee (Đức 07/12: quét như bản hội nghị, chọn (α, w0) sau) ---

def test_luoi_tdsc_wid_quet_alpha_w0_kieu_S3():
    from agents.do_rong import l_tren_von
    from engine import sqrt_price_at_tick
    from scenarios.batch import cau_hinh_bien_the
    from scenarios.quet_gd3 import ALPHA, LP_LANH_MANH, W0
    viec = danh_sach_viec("tdsc_wid", seeds=1)
    bps = {"khong"} | {f"wid_a{a}_w{w0}" for a in ALPHA for w0 in W0}
    assert {v[1] for v in viec} == bps
    n_kb = len({v[0]["id"] for v in viec})
    assert len(viec) == n_kb * len(bps) * len(LOAI_VICTIM) * 2
    z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
    for vu, bp, vt, sd, fs, bang, ex in viec[:: 37]:
        c = ex["cfg"]
        assert bang[bp] is None  # không phải biện pháp theo tên; φ đi qua cấu hình
        assert c["phi"] == (None if bp == "khong" else {"alpha": ex["cot"]["alpha"], "w0": ex["cot"]["w0"]})
        assert c["w_victim"] == "tu_chon" and c["vi_tri_victim"] == "giua" and c["tuong_von_co_dinh"] is True
        assert c["lp_lanh_manh"] == LP_LANH_MANH and c["bg_tuoi_dau"] == 720
        assert c["c_V_von"] == pytest.approx(cau_hinh_bien_the(vu, "f001")["c_V"] * l_tren_von(1, z0, 0))
        assert c["khong_ke_tan_cong"] == (ex["cot"]["ke_tan_cong"] == 0)


def test_tdsc_wid_nhan_bien_the_dong_nen(tmp_path):
    from agents.do_rong import l_tren_von
    from engine import sqrt_price_at_tick
    from scenarios.batch import cau_hinh_bien_the
    z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
    viec = danh_sach_viec("tdsc_wid", seeds=1, bien_the="f001_sau045_that")
    vu, *_, ex = viec[0]
    assert ex["cfg"]["c_V_von"] == pytest.approx(cau_hinh_bien_the(vu, "f001_sau045_that")["c_V"]
                                                 * l_tren_von(1, z0, 0))
    with pytest.raises(ValueError):
        chay(1, tmp_path / "x.csv", nhanh=True, bien_the="goc", tdsc_wid=True)


def test_dong_ket_qua_luot_wid():
    vu, bp, vt, sd, fs, bang, ex = next(v for v in danh_sach_viec("tdsc_wid", seeds=1, nhanh=True)
                                        if v[1] == "wid_a2.0_w10" and v[6]["cot"]["ke_tan_cong"] == 1)
    r = dong_ket_qua(vu, bp, vt, sd, fs, bang, "f001", ex["cfg"], ex["cot"])
    assert r["bp"] == "wid_a2.0_w10" and r["alpha"] == 2.0 and r["w0"] == 10 and r["ke_tan_cong"] == 1
    assert r["vol_farmer"] > 0


def test_chay_tdsc_wid_ghi_file_rieng(tmp_path, monkeypatch):
    import scenarios.quet_gd3 as g3
    monkeypatch.setattr(g3, "ALPHA", [2.0])
    monkeypatch.setattr(g3, "W0", [10])
    out = tmp_path / "wid.csv"
    chay(1, out, nhanh=True, bien_the="f001", tdsc_wid=True)
    with out.open(encoding="utf-8") as f:
        dong = list(csv.DictReader(f))
    assert len(dong) == 2 * 2 * len(LOAI_VICTIM) * 2
    assert {d["bp"] for d in dong} == {"khong", "wid_a2.0_w10"}


def test_chay_tdsc_khong_noi_vao_file_thieu_cot(tmp_path, monkeypatch):
    # file đo bằng mã cũ (thiếu phi_tuong…) mà nối tiếp thì DictWriter bỏ âm thầm cột mới → phải dừng và báo
    def gia(vu, bp, vt, sd, fs, bang, bien_the, cfg, cot):
        return {"scenario_id": vu["id"], "bp": bp, "victim_type": vt, "ke_tan_cong": cot["ke_tan_cong"], "seed": sd,
                "vol_farmer": 1.0, "phi_tuong": 2.0}
    monkeypatch.setattr(quet_gd2, "dong_ket_qua", gia)
    monkeypatch.setattr(quet_gd2, "BIEN_PHAP_TDSC", {"khong": None})
    out = tmp_path / "cu.csv"
    out.write_text("scenario_id,bp,victim_type,ke_tan_cong,seed,vol_farmer\nX,khong,adaptive,1,0,1.0\n",
                   encoding="utf-8")
    with pytest.raises(ValueError, match="phi_tuong"):
        chay(1, out, nhanh=True, bien_the="f001", tdsc=True)
    assert out.read_text(encoding="utf-8").count("\n") == 2  # không ghi thêm dòng nào

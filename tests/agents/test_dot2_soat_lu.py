"""Đợt 2 của SOAT_SO_VOI_LU.md: V5 + V19 (bể hết thanh khoản), V13 (giá định giá thiệt hại). Mọi khóa mặc định tắt."""
import math

import pandas as pd
import pytest

from metrics.phases import phases
from metrics.pnl import victim_loss
from scenarios.batch import cau_hinh_bien_the, to_hop_rq1
from scenarios.quet_gd2 import loi_nhuan_dia_chi
from scenarios.quet_vu_that import DAT_THEO_LU
from scenarios.run import run_frame

GH = 0.05
V5 = {"het_thanh_khoan": "toi_gioi_han", "gioi_han_gia": GH}


def cau(**k):
    return {**cau_hinh_bien_the(to_hop_rq1()[12], "f001"), "victim_type": "adaptive", **k}


def be_mong(**k):
    """Tường đứng trên nền chỉ rộng 30 tick: rút tường và xả thì bể cạn (như vụ 0x985c_29918)."""
    c = cau(**k)
    L = c["L_A"]
    return {**c, "bg_vi_the": [[-30, 0, 0.02 * L], [0, 30, 0.02 * L]], "bg_band": None, "bg_tail": 0.0, "bg_size": 50.0,
            "c_A": 1.0, "c_A_ty_le": 0.56, "dump_steps": 1, "attacker_inventory": 1e6}


@pytest.fixture(scope="module")
def mong():
    return {k: run_frame(be_mong(**x), 0) for k, x in {"cu": {}, "chi_het": {"het_thanh_khoan": "toi_gioi_han"}, "v5": V5}.items()}


def gia_sau(df):
    m = df.attrs["meta"]
    s = df[df.kind == "step"].groupby("t").sqrt_price_after.last() ** 2
    return s[s.index >= m["t_rut"]], float(s[m["t_rut"] - 1])


def test_v5_xa_toi_dung_gia_dung(mong):
    """Bể cạn: giá chạy tới giới hạn của lệnh xả (giá vốn), thay vì đứng ở mép 30 tick."""
    sau, truoc = gia_sau(mong["cu"])
    assert sau.iloc[0] / truoc > 0.99
    sau, truoc = gia_sau(mong["v5"])
    assert sau.iloc[0] / truoc == pytest.approx(0.56, abs=0.01)


def test_v5_lenh_nen_va_farmer_khong_day_gia_qua_gioi_han(mong):
    for k, trong in (("chi_het", False), ("v5", True)):
        sw = mong[k][(mong[k].kind == "swap") & mong[k].owner.astype(str).str.startswith(("bg:", "farmer:"))]
        pe = mong[k][mong[k].kind == "step"].groupby("t").external_price.last()
        moc = sw.t.map(pe.shift(1))
        P, mua = sw.sqrt_price_after ** 2, sw.amount1 > 0
        vuot = ((mua & (P > moc * (1 + GH) * 1.06)) | (~mua & (P < moc * (1 - GH) / 1.06))).any()
        assert vuot != trong, k


def test_v5_thiet_hai_co_so_va_loi_khong_doi():
    """Nền phía trên rộng và lệnh nền nhỏ để không lệnh nào chạm mép trước lúc rút tường; khi đó bật khóa chỉ đổi phần
    sau cú sập."""
    L = cau()["L_A"]
    rieng = {"bg_size": 1.0, "bg_vi_the": [[-30, 0, 0.02 * L], [0, 3000, 0.02 * L]]}
    mong = {k: run_frame({**be_mong(**x), **rieng}, 0) for k, x in {"cu": {}, "v5": V5}.items()}
    th = {}
    for k in ("cu", "v5"):
        try:
            th[k] = float(victim_loss(mong[k], phases(mong[k])).loc["TOTAL", "loss_full"])
        except ValueError:
            th[k] = math.nan
    assert math.isnan(th["cu"]) and th["v5"] > 0
    cu, moi = (loi_nhuan_dia_chi(mong[k])["dc_excess"] for k in ("cu", "v5"))
    assert moi == pytest.approx(cu, rel=1e-6)


def test_v19_phat_lai_doc_dung_khoa(mong, monkeypatch):
    """Tắt: phát lại bằng engine số thực như cũ. Bật: cùng engine và cùng cách xử lý bể cạn với lượt chính."""
    import engine
    goc, da_tao = engine.tao_pool, []
    monkeypatch.setattr(engine, "tao_pool", lambda c=None, *a, **k: da_tao.append(c) or goc(c, *a, **k))
    from metrics.pnl import attacker_profit
    for k, can in (("cu", 0), ("v5", 2)):
        da_tao.clear()
        loi_nhuan_dia_chi(mong[k])
        try:
            attacker_profit(mong[k], phases(mong[k]))
        except ValueError:
            pass
        assert len(da_tao) == can
        assert all(c["het_thanh_khoan"] == "toi_gioi_han" for c in da_tao)


def test_mac_dinh_giu_nguyen_tung_bit():
    """Khóa ghi rõ giá trị mặc định cho log y hệt khi không có khóa."""
    a, b = run_frame(cau(), 0), run_frame(cau(het_thanh_khoan="dung", gioi_han_gia=None, gia_thiet_hai="hai_gio"), 0)
    assert a.reset_index(drop=True).equals(b.reset_index(drop=True))


def test_gioi_han_gia_rong_khong_doi_luot_thuong():
    """Lượt có nền dày: không lệnh nào chạm giới hạn rất rộng nên log không đổi."""
    a, b = run_frame(cau(), 0), run_frame(cau(gioi_han_gia=0.9), 0)
    assert a.reset_index(drop=True).equals(b.reset_index(drop=True))


@pytest.mark.parametrize("x", [0, -0.1, 1.0, float("nan")])
def test_gioi_han_gia_khong_hop_le(x):
    with pytest.raises(ValueError, match="gioi_han_gia"):
        run_frame(cau(gioi_han_gia=x), 0)


@pytest.mark.parametrize("cach, bo", [("tu_lenh_sap", 0), ("sau_lenh_sap", 1)])
def test_v13_vwap_mot_gio_ke_tu_cu_sap(cach, bo):
    """Lu: giá trung bình theo khối lượng trong một giờ kể từ t_b, tính cả lệnh ở t_b. t_b là lúc giá giảm quá 10% (ghi chú
    trong 4_time_metrics.json của Lu), lệnh trước đó trong cùng giờ phải bỏ. Mô phỏng xả bằng một, hai lệnh nên tính hay bỏ lệnh làm sập là hai cách khác hẳn nhau."""
    df = run_frame(cau(), 0)
    ph = phases(df)
    cu = float(victim_loss(df, ph).loc["TOTAL", "p_alpha"])
    moi_df = df.copy()
    moi_df.attrs["meta"] = {**df.attrs["meta"], "gia_thiet_hai": cach}
    moi = float(victim_loss(moi_df, ph).loc["TOTAL", "p_alpha"])
    t_b, lo = ph["t_b"], ph["wall_tick_lower"]
    sw = df[(df.kind == "swap") & (df.t.isin([t_b, t_b + 1]))].sort_values(["t", "seq"])
    dau = sw.index.get_loc(sw.index[(sw.t == t_b) & (sw.sqrt_price_after ** 2 < 0.9 * 1.0001 ** lo)][0])
    s = sw.iloc[dau + bo:]
    can = s.amount1.abs().sum() / s.amount0.abs().sum()
    assert moi == pytest.approx(can, rel=1e-9) and moi != pytest.approx(cu, rel=1e-4)
    th_cu, th_moi = (victim_loss(d, ph).loc["TOTAL", "loss_full"] for d in (df, moi_df))
    assert th_moi > 0 and (moi > cu) == (th_moi < th_cu)


def test_v13_ten_la_bao_loi():
    df = run_frame(cau(), 0)
    df.attrs["meta"] = {**df.attrs["meta"], "gia_thiet_hai": "xyz"}
    with pytest.raises(ValueError, match="gia_thiet_hai"):
        victim_loss(df, phases(df))


def test_8_vu_bat_v5_va_ghi_thiet_hai_theo_ca_ba_gia():
    """Log không lưu, nên ghi sẵn thiệt hại theo cả ba cách lấy giá; cột victim_loss_full giữ cách cũ."""
    from scenarios.quet_gd2 import dong_ket_qua
    assert DAT_THEO_LU == {"het_thanh_khoan": "toi_gioi_han", "gioi_han_gia": 0.05, "_ba_gia": True}
    vu = to_hop_rq1()[12]
    r = dong_ket_qua(vu, "khong", "adaptive", 0, None, None, "f001", {"_ba_gia": True})
    goc = dong_ket_qua(vu, "khong", "adaptive", 0, None, None, "f001")
    assert set(r) - set(goc) == {"loss_hai_gio", "loss_tu_lenh_sap", "loss_sau_lenh_sap"}
    assert all(r[k] == goc[k] or (r[k] != r[k] and goc[k] != goc[k]) for k in goc)
    df = run_frame(cau(), 0)
    for c in ("hai_gio", "tu_lenh_sap", "sau_lenh_sap"):
        df.attrs["meta"] = {**df.attrs["meta"], "gia_thiet_hai": c}
        assert r[f"loss_{c}"] == pytest.approx(victim_loss(df, phases(df)).loc["TOTAL", "loss_full"], rel=1e-9)
    assert r["loss_hai_gio"] == pytest.approx(r["victim_loss_full"], rel=1e-9)


def test_khong_co_nan_nhan_thi_ba_cot_thiet_hai_bang_0():
    from scenarios.quet_gd2 import dong_ket_qua
    r = dong_ket_qua(to_hop_rq1()[12], "cap05", "omniscient", 0, None, None, "f001", {"_ba_gia": True})
    assert r["victim_loss_full"] == 0.0
    assert [r[f"loss_{c}"] for c in ("hai_gio", "tu_lenh_sap", "sau_lenh_sap")] == [0.0, 0.0, 0.0]

"""Khóa cfg `gia_ngoai_luc_xa`: arbitrageur kéo giá bể về giá ngoài ngay trước lượt của kẻ tấn công.

Lỗi gốc: farmer chỉ mua một chiều trong giờ, nên lệnh xả đứng sau họ bắt đầu ở chỗ giá đã bị đẩy lên trong tick. Biện pháp
nào làm bớt khối lượng cày thì cũng hạ điểm bắt đầu này, và lợi tấn công đổi theo dù lượng thanh khoản nạn nhân không đổi.
"""
import math

import pytest

from scenarios.batch import cau_hinh_bien_the, to_hop_rq1
from scenarios.run import run_frame

KHOA = "gia_ngoai_luc_xa"
VU = {v["id"]: v for v in to_hop_rq1()}


def cau(vu="L27_10", bien_the="f001", **sua):
    return dict(cau_hinh_bien_the(VU[vu], bien_the), victim_type="adaptive", **sua)


def truoc_lenh_xa(df):
    """(giá bể, giờ, thứ tự) ngay trước lệnh bán đầu tiên của kẻ tấn công."""
    s = df[df.kind == "swap"].reset_index(drop=True)
    i = s.index[(s.owner == "attacker:0") & (s.amount0 > 0)][0]
    return s.sqrt_price_after[i - 1], int(s.t[i]), s.loc[i - 1]


def gia_ngoai(df, t):
    """Giá ngoài của giờ t khi chưa có lệnh xả nào: giá cuối giờ trước, vì arbitrageur luôn kéo về cuối giờ."""
    s = df[(df.kind == "swap") & (df.t < t)]
    return s.sqrt_price_after.iloc[-1]


@pytest.mark.parametrize("tre", [0, 5])
@pytest.mark.parametrize("vu", ["L27_10", "L27_05"])
def test_lenh_xa_bat_dau_o_gia_ngoai(vu, tre):
    for seed in range(3):
        df = run_frame(cau(vu, tre_xa=tre, **{KHOA: True}), seed)
        z, t, _ = truoc_lenh_xa(df)
        assert z == pytest.approx(gia_ngoai(df, t), rel=1e-9)


def test_tat_khoa_thi_lenh_xa_bat_dau_lech_gia_ngoai():
    lech = []
    for seed in range(4):
        df = run_frame(cau(), seed)
        z, t, _ = truoc_lenh_xa(df)
        lech.append(abs(2 * math.log(z / gia_ngoai(df, t)) / math.log(1.0001)))
    assert max(lech) > 0.05


@pytest.mark.parametrize("sua", [{}, {"arb_truoc_nn": True}])
def test_tat_khoa_log_trung_tung_dong(sua):
    a, b = run_frame(cau(**sua), 1), run_frame(cau(**sua, **{KHOA: False}), 1)
    assert a.reset_index(drop=True).equals(b.reset_index(drop=True))


def test_truoc_gio_xa_khong_doi_nhip_nap_cua_nan_nhan():
    a, b = run_frame(cau(tre_xa=5), 2), run_frame(cau(tre_xa=5, **{KHOA: True}), 2)
    t = truoc_lenh_xa(a)[1]
    m = lambda d: d[(d.kind == "mint") & d.owner.str.startswith("victim:") & (d.t < t)]
    x, y = m(a), m(b)
    assert len(x) == len(y) > 0 and x.t.tolist() == y.t.tolist()
    assert y.liquidity.sum() == pytest.approx(x.liquidity.sum(), rel=0.02)


def test_xa_nhieu_buoc_chi_keo_gia_truoc_buoc_dau():
    df = run_frame(cau(dump_steps=3, **{KHOA: True}), 0)
    t0 = truoc_lenh_xa(df)[1]
    sau = df[(df.kind == "swap") & (df.t > t0) & (df.t < t0 + 3)]
    assert not (sau.owner == "arb:0").any()


def test_khoa_sai_kieu_va_chua_ho_tro_san_ngoai():
    with pytest.raises(ValueError, match=KHOA):
        run_frame(cau(**{KHOA: 1}), 0)
    with pytest.raises(ValueError, match=KHOA):
        run_frame(cau(san_ngoai={"L": 1.0}, **{KHOA: True}), 0)


def test_kieu_luoi_chi_khac_mot_khoa():
    from scenarios.quet_tn_that import KIEU, KIEU_MAC_DINH
    for moi, goc in (("that_v2_gx", "that_v2"), ("that_v2_2chieu_gx", "that_v2_2chieu")):
        assert KIEU[moi] == {**KIEU[goc], KHOA: True}
        assert moi not in KIEU_MAC_DINH


def test_luoi_vu_that_co_co_va_ten_file(monkeypatch, tmp_path):
    import pandas as pd

    import scenarios.quet_tn_that as tn
    import scenarios.quet_vu_that as q
    co = dict(min_=True, tham_so="swap", tuong_that=True)
    assert q.ten_file(**co, hai_chieu=True, thuong_5=True, gia_xa=True) == q.ten_file(**co).replace(".csv", "_2chieu_s5_gx.csv")
    monkeypatch.setattr(q, "danh_sach_vu", lambda *a, **k: [{"id": "A", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.5}])
    thay = []

    def mot(vu, bp, vt, sd, *_, cfg_them=None, cot_them=None):
        thay.append(cfg_them.get(KHOA, False))
        return {"scenario_id": vu["id"], "bp": bp, "victim_type": vt, "seed": sd, **(cot_them or {})}, None

    monkeypatch.setattr(tn, "luot_kem_doi_chung", mot)
    for bat in (False, True):
        thay.clear()
        out = tmp_path / f"{bat}.csv"
        q.chay(1, out, **co, bp=["khong"], gia_xa=bat)
        assert set(thay) == {bat} and (KHOA in pd.read_csv(out).columns) is bat
        with pytest.raises(ValueError, match=KHOA):
            q.chay(1, out, **co, bp=["khong"], gia_xa=not bat)

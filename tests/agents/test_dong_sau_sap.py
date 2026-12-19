"""Phát lại giao dịch thật trong một giờ sau cú sập (khóa `dong_sau_sap`, đo bởi metrics/dong_sau_sap.py)."""
import math

import numpy as np
import pandas as pd
import pytest

from metrics.dong_sau_sap import do_dong
from metrics.phases import phases
from metrics.pnl import victim_loss
from scenarios.batch import cau_hinh_bien_the, to_hop_rq1
from scenarios.quet_gd2 import loi_nhuan_dia_chi
from scenarios.run import run_frame

LU = {"het_thanh_khoan": "toi_gioi_han", "gioi_han_gia": 0.05, "gia_thiet_hai": "tu_lenh_sap"}
DONG = [[0.60, 1e-4], [0.80, 2e-4], [0.70, 5e-4]]


def cau(**k):
    c = {**cau_hinh_bien_the(to_hop_rq1()[12], "f001"), "victim_type": "adaptive", "c_A": 1.0, "c_A_ty_le": 0.30,
         "dump_steps": 1, "attacker_inventory": 1e7, **LU, **k}
    return c


@pytest.fixture(scope="module")
def hai():
    return run_frame(cau(), 0), run_frame(cau(dong_sau_sap=DONG), 0)


def _gia(df):
    s = df[df.kind == "step"].groupby("t").sqrt_price_after.last() ** 2
    return s / s[df.attrs["meta"]["t_rut"] - 1]


def swap_gia(huong):
    """Bốn swap ở hai nửa giờ; bảng ghi theo token0/token1, Alpha là token0 nếu huong < 0."""
    p = [0.5, 0.5, 0.8, 0.8]
    y = [10.0, 30.0, 50.0, 10.0]
    x = [a / b for a, b in zip(y, p)]
    a0, a1 = (x, [-v for v in y]) if huong < 0 else ([-v for v in y], x)
    return pd.DataFrame(dict(block=[100, 120, 160, 190], a0=a0, a1=a1))


@pytest.mark.parametrize("huong", [-1, 1])
def test_do_dong_gop_theo_o(huong):
    sw = swap_gia(huong)
    cot = "a1" if huong < 0 else "a0"
    sw[cot] *= 4.0
    d = do_dong(sw, 100, 200, huong, can_p0=2.0, L_A=5.0, so_o=2)
    assert np.allclose(d, [[0.5, 4 * 40 / 2 / 5], [0.8, 4 * 60 / 2 / 5]])


def test_do_dong_bo_o_trong_va_ngoai_cua_so():
    sw = pd.concat([swap_gia(-1), pd.DataFrame(dict(block=[99, 201], a0=[1e6, 1e6], a1=[-1.0, -1.0]))])
    assert np.allclose(do_dong(sw, 100, 200, -1, 1.0, 1.0, so_o=4), [[0.5, 40.0], [0.8, 50.0], [0.8, 10.0]])


def test_truoc_va_trong_gio_sap_khong_doi(hai):
    a, b = hai
    t = a.attrs["meta"]["t_rut"]
    assert t == b.attrs["meta"]["t_rut"]
    assert a[a.t < t].reset_index(drop=True).equals(b[b.t < t].reset_index(drop=True))
    xa = [d[(d.t == t) & (d.owner == "attacker:0") & (d.kind == "swap")] for d in (a, b)]
    for c in ("amount0", "amount1"):
        assert xa[0][c].sum() == pytest.approx(xa[1][c].sum(), rel=1e-9)
    assert _gia(a)[t] == pytest.approx(_gia(b)[t], rel=1e-9)


def test_gia_di_theo_dong_that(hai):
    a, b = hai
    t = a.attrs["meta"]["t_rut"]
    assert _gia(a)[t] == pytest.approx(0.30, abs=0.01) and _gia(a)[t + 1] < 0.40
    bg = b[(b.t == t + 1) & (b.owner == "bg:sau_sap")]
    assert bg.sqrt_price_after.iloc[-1] ** 2 / (b[(b.t == t - 1) & (b.kind == "step")].sqrt_price_after.iloc[-1] ** 2) == pytest.approx(0.70, rel=0.02)
    assert _gia(b)[t + 1] == pytest.approx(0.70, rel=0.05)


def test_khoi_luong_va_vwap_dung_so_do(hai):
    _, b = hai
    m = b.attrs["meta"]
    t = m["t_rut"]
    P0 = float(b[(b.t == t - 1) & (b.kind == "step")].sqrt_price_after.iloc[-1]) ** 2
    bg = b[(b.t == t + 1) & (b.owner == "bg:sau_sap")]
    y, x = bg.amount1.abs().sum(), bg.amount0.abs().sum()
    assert y == pytest.approx(sum(v for _, v in DONG) * m["L_A"] * math.sqrt(P0), rel=0.02)
    assert m["dong_sau_sap_kq"]["y_chay"] == pytest.approx(y, rel=1e-9)
    assert y / x / P0 == pytest.approx(sum(v for _, v in DONG) / sum(v / r for r, v in DONG), rel=0.02)


def test_khong_con_lenh_nen_ngau_nhien_trong_gio_phat_lai(hai):
    _, b = hai
    t = b.attrs["meta"]["t_rut"]
    assert not len(b[(b.t == t + 1) & (b.owner == "bg:0")]) and len(b[(b.t == t + 2) & (b.owner == "bg:0")])


def test_thiet_hai_theo_dung_cong_thuc_lu(hai):
    """Dòng thật lớn hơn lệnh xả nhiều lần nên tính hay bỏ lệnh làm sập gần như nhau, như trên chuỗi."""
    _, b = hai
    kq = {}
    for c in ("tu_lenh_sap", "sau_lenh_sap"):
        b.attrs["meta"] = {**b.attrs["meta"], "gia_thiet_hai": c}
        kq[c] = victim_loss(b, phases(b)).loc["TOTAL", ["loss_full", "p_alpha"]]
    assert kq["tu_lenh_sap"]["p_alpha"] == pytest.approx(kq["sau_lenh_sap"]["p_alpha"], rel=0.10)


def test_loi_tang_them_khong_doi(hai):
    a, b = (loi_nhuan_dia_chi(x)["dc_excess"] for x in hai)
    assert a == pytest.approx(b, rel=1e-6)


def test_gia_co_the_bat_len_qua_tuong():
    df = run_frame(cau(dong_sau_sap=[[1.02, 1.0]]), 0)
    t = df.attrs["meta"]["t_rut"]
    assert df[(df.t == t + 1) & (df.owner == "bg:sau_sap")].sqrt_price_after.iloc[-1] > 0


def test_khoa_trong_giu_nguyen_tung_bit(hai):
    a, _ = hai
    for v in (None, []):
        assert run_frame(cau(dong_sau_sap=v), 0).reset_index(drop=True).equals(a.reset_index(drop=True))


@pytest.mark.parametrize("x", [[[0.0, 1.0]], [[0.5, -1.0]], [[0.5]], [[float("nan"), 1.0]]])
def test_dong_khong_hop_le(x):
    with pytest.raises(ValueError, match="dong_sau_sap"):
        run_frame(cau(dong_sau_sap=x), 0)


def test_lenh_xa_tach_o_moc_giam_10_phan_tram(hai):
    """Lu lấy t_b là lúc giá giảm quá 10%, nên phần bán trước mốc đó nằm ngoài cửa sổ định giá."""
    _, b = hai
    ph = phases(b)
    xa = b[(b.owner == "attacker:0") & (b.kind == "swap") & (b.t == ph["t_b"])]
    nguong = 0.9 * 1.0001 ** ph["wall_tick_lower"]
    assert len(xa) == 2 and xa.sqrt_price_after.iloc[0] ** 2 == pytest.approx(nguong, rel=1e-6)
    s = b[(b.kind == "swap") & b.t.isin([ph["t_b"], ph["t_b"] + 1])].sort_values(["t", "seq"])
    s = s[s.index.to_numpy() >= xa.index[1]]
    b.attrs["meta"] = {**b.attrs["meta"], "gia_thiet_hai": "tu_lenh_sap"}
    assert float(victim_loss(b, ph).loc["TOTAL", "p_alpha"]) == pytest.approx(s.amount1.abs().sum() / s.amount0.abs().sum(), rel=1e-9)


def test_be_mong_van_chay_du_khoi_luong():
    """Trên chuỗi có LP mới vào sau cú sập; ở đây một vị thế tạm cấp độ sâu rồi rút ngay, không còn lại gì."""
    c = cau(dong_sau_sap=[[0.5, 5e-3], [0.7, 5e-2]])
    df = run_frame({**c, "bg_vi_the": [[-30, 0, 1e-4 * c["L_A"]], [0, 30, 1e-4 * c["L_A"]]], "bg_band": None, "bg_tail": 0.0}, 0)
    k = df.attrs["meta"]["dong_sau_sap_kq"]
    assert k["y_chay"] == pytest.approx(k["y_do"], rel=0.02)
    tam = df[df.owner == "bg:lp_sau_sap"]
    assert set(tam.kind) >= {"mint", "burn"} and set(tam.t) == {df.attrs["meta"]["t_rut"] + 1}
    assert tam.liquidity[tam.kind == "mint"].sum() == pytest.approx(tam.liquidity[tam.kind == "burn"].abs().sum())


def test_dong_cua_vu_chan_o_day_cua_simulator(tmp_path):
    """Cú xả của simulator dừng ở −95%; giá thật thấp hơn thì phát lại ở −95%, nếu không bể phải đi xuyên lớp thanh
    khoản dày nằm dưới đáy đó (vụ 0x9485_-59718)."""
    import json

    from scenarios.quet_vu_that import dong_cua_vu
    f = tmp_path / "d.json"
    f.write_text(json.dumps({"a": {"o": [[0.6, 1e-6], [0.03, 1e-8]]}}), encoding="utf-8")
    assert dong_cua_vu("VU_a", f) == [[0.6, 1e-6], [pytest.approx(0.05), 1e-8]]
    with pytest.raises(ValueError, match="dong_sau_sap"):
        dong_cua_vu("VU_b", f)


def test_chay_8_vu_voi_dong_sau(tmp_path, monkeypatch):
    import scenarios.quet_vu_that as q
    monkeypatch.setattr(q, "danh_sach_vu", lambda *a, **k: [v for v in _ds if v["id"].endswith("0x985c_29918")])
    out = tmp_path / "r.csv"
    q.chay(1, out, nhanh=True, tham_so="swap", theo_lu=True, dong_sau=True)
    d = pd.read_csv(out)
    assert (d.dong_sau == 1).all() and len(d) == 4
    with pytest.raises(ValueError, match="dong_sau"):
        q.chay(1, out, nhanh=True, tham_so="swap", theo_lu=True)
    with pytest.raises(ValueError, match="theo_lu"):
        q.chay(1, tmp_path / "x.csv", nhanh=True, tham_so="swap", dong_sau=True)


from scenarios.quet_vu_that import danh_sach_vu as _dsv

_ds = _dsv(0.99, False, tham_so="swap")


@pytest.mark.parametrize("vu", _ds, ids=[v["id"] for v in _ds])
def test_gia_sau_sap_khop_so_that(vu):
    """Giá Lu tính trên log mô phỏng phải gần giá Lu tính trên chuỗi (cột sap_vwap1h), cho cả 8 vụ."""
    from scenarios.quet_vu_that import DAT_THEO_LU, dong_cua_vu
    that = pd.read_csv("ket_qua/that/tham_so_vu_swap.csv").set_index("vu_id").sap_vwap1h[vu["id"][3:]]
    cfg = {**cau_hinh_bien_the(vu, "f001"), "victim_type": "adaptive", **{k: v for k, v in DAT_THEO_LU.items() if k[0] != "_"},
           "dong_sau_sap": dong_cua_vu(vu["id"]), "gia_thiet_hai": "tu_lenh_sap"}
    df = run_frame(cfg, 0)
    p = float(victim_loss(df, phases(df)).loc["TOTAL", "p_alpha"])
    t = df.attrs["meta"]["t_rut"]
    P0 = float(df[(df.t == t - 1) & (df.kind == "step")].sqrt_price_after.iloc[-1]) ** 2
    assert p / P0 - 1 == pytest.approx(that, abs=0.08 if "0x8a37" in vu["id"] else 0.04)

"""Trễ xả của attacker (`tre_xa`) và phản ứng của LP nạn nhân khi tường bị rút (`victim_phan_ung` = {p, d}).

Bước mô phỏng = 1 giờ (SETTINGS.md). Thứ tự trong một bước: nạn nhân hành động trước attacker, nên nạn nhân thấy tường
bị rút ở bước t_rut sớm nhất ở bước t_rut + 1. Phản ứng (rút hết, không vào lại) xảy ra ở bước t_rut + 1 + d.
Mặc định (khóa vắng) = hành vi cũ: attacker xả ngay bước t_rut, nạn nhân không phản ứng (tương đương p = 0).
"""
import numpy as np
import pandas as pd
import pytest

from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame


def cfg(**them) -> dict:
    c = dict(cau_hinh_bien_the({"id": "NA", "k": 0.8}, "f001"), victim_type="omniscient")
    c.update(them)
    return c


def _xa(df):
    return df[(df.kind == "swap") & (df.owner == "attacker:0") & (df.amount0 > 0)]


def _L_victim_sau(df, t: int) -> float:
    """L ròng của mọi vị thế victim sau toàn bộ sự kiện có t' <= t."""
    v = df[(df.role == "victim") & df.kind.isin(["mint", "burn"]) & (df.t <= t)]
    return float((np.where(v.kind == "mint", 1.0, -1.0) * v.liquidity.astype(float)).sum())


@pytest.mark.parametrize("vt", ["omniscient", "adaptive"])
def test_mac_dinh_khong_doi(vt):
    a = run_frame(cfg(victim_type=vt), seed=0)
    for them in ({"tre_xa": 0}, {"victim_phan_ung": None}, {"victim_phan_ung": {"p": 0.0, "d": 0}},
                 {"victim_phan_ung": {"p": 0.0, "d": [0, 3, 7]}, "tre_xa": 0}):
        b = run_frame(cfg(victim_type=vt, **them), seed=0)
        pd.testing.assert_frame_equal(a, b)
    assert "victim_phan_ung_kq" not in a.attrs["meta"]


def test_tre_xa_doi_luot_xa():
    a = run_frame(cfg(), seed=0)
    b = run_frame(cfg(tre_xa=3), seed=0)
    t_rut = a.attrs["meta"]["t_rut"]
    assert b.attrs["meta"]["t_rut"] == t_rut
    assert _xa(a).t.min() == t_rut
    assert _xa(b).t.min() == t_rut + 3
    assert _xa(b).t.max() <= t_rut + 3 + b.attrs["meta"]["dump_steps"] - 1
    br = b[(b.kind == "burn") & (b.owner == "attacker:0")]
    assert set(br.t) == {t_rut}


def test_tre_xa_am_bao_loi():
    with pytest.raises(ValueError):
        run_frame(cfg(tre_xa=-1), seed=0)


def test_dang_xa_lech_tre_xa():
    from agents.attacker import Attacker
    a = Attacker("attacker:0", L_A=1.0, t_m=0, kho_token0=1.0, c_A=0.0, t_0=5, so_buoc_xa=2, tre_xa=3)
    a.t_rut = 10
    assert [t for t in range(8, 20) if a.dang_xa(t)] == [13, 14]


def test_p1_d0_rut_truoc_khi_xa():
    """p = 1, d = 0, trễ xả 3 bước: mọi nạn nhân rút hết ở t_rut + 1, trước lượt xả đầu ở t_rut + 3."""
    df = run_frame(cfg(tre_xa=3, victim_phan_ung={"p": 1.0, "d": 0}), seed=0)
    t_rut = df.attrs["meta"]["t_rut"]
    assert _L_victim_sau(df, t_rut) > 0
    assert _L_victim_sau(df, t_rut + 1) == pytest.approx(0.0, abs=1e-6)
    assert df[(df.role == "victim") & (df.kind == "mint") & (df.t > t_rut)].empty
    kq = df.attrs["meta"]["victim_phan_ung_kq"]
    assert all(x["thay"] and x["t_phan_ung"] == t_rut + 1 for x in kq)


def test_phan_ung_giam_thiet_hai():
    from metrics.report import summarize
    goc = summarize(run_frame(cfg(tre_xa=3), seed=0))
    pu = summarize(run_frame(cfg(tre_xa=3, victim_phan_ung={"p": 1.0, "d": 0}), seed=0))
    assert goc["victim_loss_full"] > 0
    assert (pu.get("victim_loss_full") or 0.0) < goc["victim_loss_full"]


def test_d_lon_hon_tre_xa_van_bi_xa():
    df = run_frame(cfg(tre_xa=2, victim_phan_ung={"p": 1.0, "d": 5}), seed=0)
    t_rut = df.attrs["meta"]["t_rut"]
    assert _L_victim_sau(df, t_rut + 2) > 0
    assert _L_victim_sau(df, t_rut + 6) == pytest.approx(0.0, abs=1e-6)


def test_p0_giong_khong_phan_ung_ca_khi_tre_xa():
    a = run_frame(cfg(tre_xa=3), seed=1)
    b = run_frame(cfg(tre_xa=3, victim_phan_ung={"p": 0.0, "d": 0}), seed=1)
    pd.testing.assert_frame_equal(a, b)


def test_rut_tham_theo_seed_va_ti_le():
    c = cfg(tre_xa=3, n_victims=40, victim_phan_ung={"p": 0.5, "d": [0, 1, 2]})
    a = run_frame(c, seed=3).attrs["meta"]["victim_phan_ung_kq"]
    b = run_frame(c, seed=3).attrs["meta"]["victim_phan_ung_kq"]
    assert a == b
    n_thay = sum(x["thay"] for x in a)
    assert 10 <= n_thay <= 30
    assert {x["d"] for x in a if x["thay"]} <= {0, 1, 2}
    assert len({x["d"] for x in a if x["thay"]}) > 1


def test_rut_tham_khong_dung_dong_ngau_nhien_cu():
    """Bật phản ứng không làm đổi nền, giá ngoài, giờ vào: mọi dòng trước t_rut + 1 giống hệt."""
    a = run_frame(cfg(tre_xa=3), seed=2)
    b = run_frame(cfg(tre_xa=3, victim_phan_ung={"p": 0.7, "d": 1}), seed=2)
    t_rut = a.attrs["meta"]["t_rut"]
    pd.testing.assert_frame_equal(a[a.t <= t_rut].reset_index(drop=True), b[b.t <= t_rut].reset_index(drop=True))


def test_phan_ung_sai_tham_so():
    for x in ({"p": 1.5, "d": 0}, {"p": 0.5, "d": -1}, {"p": 0.5}, {"p": 0.5, "d": []}):
        with pytest.raises(ValueError):
            run_frame(cfg(victim_phan_ung=x), seed=0)

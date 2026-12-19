"""Quy đổi block → thời gian: ưu tiên timestamp thật (moc.csv), dự phòng theo mốc nâng cấp BSC.

Mốc Maxwell (1,5 → 0,75 giây/block) ước từ moc.csv trong máy: block ≈ 52.337.194, 30/06/2025 ≈ 02:31 UTC.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from metrics.thoi_gian_block import BLOCK_MAXWELL, giay_giua, gio_giua, ts_cua_block

GOC_DA = Path(__file__).resolve().parents[4]
TIME_JSON = GOC_DA / "00_Bai_goc" / "submission" / "Part2" / "2-metrics" / "1-Time_dimension" / "4_time_metrics.json"
VU_04 = GOC_DA / "04_Simulator" / "ket_qua" / "that" / "vu"
BANG = Path(__file__).resolve().parents[2] / "du_lieu_bai_goc" / "manual-validation-events-table.md"


def test_moc_maxwell_trong_khoang_du_lieu():
    assert 52_335_504 < BLOCK_MAXWELL < 52_340_504


def test_giay_giua_theo_moc_nang_cap():
    assert giay_giua(BLOCK_MAXWELL - 1000, BLOCK_MAXWELL) == pytest.approx(1500)
    assert giay_giua(BLOCK_MAXWELL, BLOCK_MAXWELL + 1000) == pytest.approx(750)
    assert giay_giua(BLOCK_MAXWELL - 100, BLOCK_MAXWELL + 100) == pytest.approx(150 + 75)
    assert giay_giua(BLOCK_MAXWELL + 10, BLOCK_MAXWELL - 10) == pytest.approx(-(15 + 7.5))


def test_gio_giua_uu_tien_timestamp_that():
    moc = pd.DataFrame(dict(block=[100, 200, 300], ts=[1000, 1150, 1400]))
    assert gio_giua(120, 180, moc) == pytest.approx(90 / 3600)
    assert gio_giua(150, 250, moc) == pytest.approx((1275 - 1075) / 3600)
    assert ts_cua_block(200, moc) == pytest.approx(1150)


def test_gio_giua_ngoai_khoang_moc_ngoai_suy_theo_moc_nang_cap():
    b0 = BLOCK_MAXWELL + 10_000
    moc = pd.DataFrame(dict(block=[b0, b0 + 100], ts=[5000, 5075]))
    assert ts_cua_block(b0 + 1100, moc) == pytest.approx(5075 + 1000 * 0.75)
    assert ts_cua_block(b0 - 100, moc) == pytest.approx(5000 - 75)


def test_gio_giua_khong_moc_dung_moc_nang_cap():
    assert gio_giua(BLOCK_MAXWELL - 4800, BLOCK_MAXWELL) == pytest.approx(2.0)
    assert gio_giua(BLOCK_MAXWELL, BLOCK_MAXWELL + 4800) == pytest.approx(1.0)
    assert gio_giua(BLOCK_MAXWELL, BLOCK_MAXWELL + 4800, pd.DataFrame(columns=["block", "ts"])) == pytest.approx(1.0)


@pytest.mark.skipif(not (TIME_JSON.exists() and VU_04.exists()), reason="thiếu artifact hoặc moc.csv")
def test_khop_4_time_metrics_cua_bai_goc():
    from scenarios.tai_vu_that import doc_bang_vu
    v = doc_bang_vu(BANG)
    moc = pd.concat([pd.read_csv(f) for f in VU_04.glob("*/moc.csv")]).drop_duplicates("block")
    a = pd.DataFrame(json.loads(TIME_JSON.read_text(encoding="utf-8"))["events"])
    a["pool"] = a["pool"].str.lower()
    a["tick_lower"] = a["tick_key"].str.split("_").str[0].astype(int)
    x = v.merge(a, on=["pool", "tick_lower"], suffixes=("", "_art"))
    assert len(x) == 29
    h = np.array([gio_giua(r.t_m, r.t_b, moc) for r in x.itertuples()])
    h_art = ((pd.to_datetime(x["t_b_art"]) - pd.to_datetime(x["t_m_art"])).dt.total_seconds() / 3600).to_numpy()
    assert np.abs(h - h_art).max() < 5 / 3600
    assert np.median(h) == pytest.approx(58.08, abs=0.01) and (h >= 168).sum() == 7
    h_moc_nc = np.array([gio_giua(r.t_m, r.t_b) for r in x.itertuples()])
    assert np.abs(h_moc_nc - h_art).max() < 0.2


def test_block_cach_theo_moc_nang_cap():
    from metrics.thoi_gian_block import block_cach
    assert block_cach(BLOCK_MAXWELL + 10_000, 7200) == BLOCK_MAXWELL + 10_000 + 9600
    assert block_cach(BLOCK_MAXWELL - 20_000, 7200) == BLOCK_MAXWELL - 20_000 + 4800
    assert block_cach(BLOCK_MAXWELL - 20_000, -900) == BLOCK_MAXWELL - 20_000 - 600
    assert block_cach(BLOCK_MAXWELL - 1000, 1500 + 750) == BLOCK_MAXWELL + 1000
    assert block_cach(BLOCK_MAXWELL + 1000, -(750 + 1500)) == BLOCK_MAXWELL - 1000


def test_block_cach_dung_moc_neu_co():
    from metrics.thoi_gian_block import block_cach
    moc = pd.DataFrame(dict(block=[100, 200, 300], ts=[1000, 1150, 1400]))
    assert block_cach(100, 150, moc) == 200
    assert block_cach(200, 125, moc) == 250


def test_gio_tuong_doi_vector():
    from metrics.thoi_gian_block import gio_tuong_doi
    moc = pd.DataFrame(dict(block=[100, 200], ts=[0, 7200]))
    g = gio_tuong_doi(np.array([100, 150, 200]), 100, moc)
    assert np.allclose(g, [0, 1, 2])
    g2 = gio_tuong_doi(np.array([BLOCK_MAXWELL - 2400, BLOCK_MAXWELL + 4800]), BLOCK_MAXWELL)
    assert np.allclose(g2, [-1, 1])

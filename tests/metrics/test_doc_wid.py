"""Bảng đọc lưới phí theo độ rộng (E2): mức cắt ghép cặp theo (α, w0), dùng lại bootstrap cụm của metrics.e2_tdsc."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from metrics import e2_tdsc

F = Path(__file__).resolve().parents[2] / "ket_qua" / "gd2" / "doc_wid.py"


@pytest.fixture(scope="module")
def dw():
    s = importlib.util.spec_from_file_location("doc_wid", F)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def _bang():
    rng, ds = np.random.default_rng(0), []
    for kb in range(6):
        for sd in range(3):
            nen = 100 + 50 * kb + rng.random()
            for vt in ("adaptive", "omniscient"):
                for a, w0, he in ((0.0, 0, 1.0), (1.0, 50, 0.7), (1.5, 10, 2.5)):
                    for co in (0, 1):
                        ds.append(dict(scenario_id=f"L{kb}", seed=sd, victim_type=vt, bp="khong" if a == 0 else f"wid_a{a}_w{w0}", alpha=a, w0=w0,
                                       ke_tan_cong=co, dc_excess=co * nen * he, dc_farm_pnl=0.0, victim_loss_full=np.nan if kb == 0 else co * nen * he * 0.5,
                                       vol_farmer=1000 * (1 - 0.1 * a)))
    return pd.DataFrame(ds)


def test_muc_cat_dung_dau_va_khoang_chua_diem(dw):
    b = dw.bang(_bang(), B=200).set_index(["loai", "alpha", "w0"])
    r = b.loc[("adaptive", 1.0, 50)]
    assert r["cat"] == pytest.approx(30) and r.cat_lo <= r["cat"] <= r.cat_hi and r.thiet_hai == pytest.approx(30)
    t = b.loc[("adaptive", 1.5, 10)]
    assert t["cat"] == pytest.approx(-150) and t.kb_tang == 6 and r.kb_tang == 0
    assert t.vol_khong == pytest.approx(-15) and len(b) == 4


def test_trung_e2_tdsc_giam_ghep_cap(dw):
    d = _bang()
    d["lt"] = d.dc_excess + d.dc_farm_pnl
    mong = e2_tdsc.giam_ghep_cap(d, "lt", "wid_a1.5_w10", "omniscient", B=200)
    r = dw.bang(_bang(), B=200).set_index(["loai", "alpha", "w0"]).loc[("omniscient", 1.5, 10)]
    assert (r["cat"], r.cat_lo, r.cat_hi) == pytest.approx(tuple(100 * x for x in mong))


def test_thieu_luot_thi_bao_loi(dw):
    with pytest.raises(ValueError, match="thiếu cặp"):
        dw.bang(_bang().drop(index=9), B=10)

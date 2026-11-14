import numpy as np
import pandas as pd
import pytest

from metrics.tom_tat_vu_that import bien_phap, bien_phap_ci, cat_theo_vu, kiem_cau_cap05_warn40


def _bang(cat: dict[str, float], n_vu: int = 4, seeds: int = 5, nhieu: float = 0.0, ngoai: dict | None = None) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    hang = []
    for v in range(n_vu):
        for vt in ("omniscient", "adaptive"):
            for sd in range(seeds):
                hang.append(dict(scenario_id=f"V{v}", victim_type=vt, seed=sd, bp="khong", dc_excess=100.0))
                for bp, c in cat.items():
                    c = (ngoai or {}).get((v, vt, bp), c) + nhieu * rng.standard_normal()
                    hang.append(dict(scenario_id=f"V{v}", victim_type=vt, seed=sd, bp=bp, dc_excess=100.0 * (1 + c / 100)))
    return pd.DataFrame(hang)


def test_ci_bao_trung_vi_va_thu_hep_khi_nhieu_seed():
    d = _bang({"a": -60.0}, nhieu=5.0)
    r = bien_phap_ci(d, B=300).set_index(["victim_type", "bp"])
    x = r.loc[("omniscient", "a")]
    assert x.lo <= x.trung_vi <= x.hi and x.n_vu == 4 and x.n_seed_min == 5 and x.cat_tu_50 == 4
    assert x.trung_vi == pytest.approx(-60, abs=5)
    ref = bien_phap(d).set_index(["victim_type", "bp"]).loc[("omniscient", "a")]
    assert x.trung_vi == pytest.approx(ref.trung_vi)


def test_ci_bang_diem_khi_khong_nhieu():
    r = bien_phap_ci(_bang({"a": -30.0}), B=50)
    assert np.allclose(r.lo, r.hi) and np.allclose(r.lo, -30)


def test_kiem_cau_dung_khi_chi_hai_bien_phap_cat_du():
    d = _bang({"cap05": -90.0, "warn40": -80.0, "cap50": -40.0, "warn15": -20.0})
    _, kq = kiem_cau_cap05_warn40(d)
    assert kq["bp_du"] == ["cap05", "warn40"] and kq["dung"] and not kq["vu_yeu"]


def test_kiem_cau_sai_khi_mot_vu_hoac_mot_loai_khong_du_hoac_biện_phap_khac_cung_du():
    d = _bang({"cap05": -90.0, "warn40": -80.0, "cap50": -40.0}, ngoai={(2, "adaptive", "warn40"): -30.0})
    rong, kq = kiem_cau_cap05_warn40(d)
    assert not kq["dung"] and kq["bp_du"] == ["cap05"] and kq["vu_yeu"] == [("adaptive", "warn40", "V2", pytest.approx(-30))]
    assert rong.shape == (6, 4)
    d2 = _bang({"cap05": -90.0, "warn40": -80.0, "cap25": -70.0})
    assert kiem_cau_cap05_warn40(d2)[1]["bp_du"] == ["cap05", "cap25", "warn40"] and not kiem_cau_cap05_warn40(d2)[1]["dung"]


def test_cat_theo_vu_bo_vu_goc_khong_duong():
    d = _bang({"a": -50.0})
    d.loc[(d.scenario_id == "V0") & (d.bp == "khong"), "dc_excess"] = 0.0
    t = cat_theo_vu(d)
    assert "V0" not in set(t.scenario_id) and len(t) == 2 * 3

import hashlib
import warnings

import pytest

from agents.victim import VictimThichNghi
from scenarios.run import nap_config, run_frame
from tests.agents.test_victim_uoc import _log_hon_hop

BAM_CU = {"omniscient": "8c3255e9e2539a7fb13f", "adaptive": "2236686f4ca992ffb6e8"}


def _bam(cfg):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return run_frame(cfg, 0)


@pytest.mark.parametrize("loai", ["omniscient", "adaptive"])
def test_log_cu_giu_tung_bit(loai):
    cfg = nap_config("co_so")
    cfg["victim_type"] = loai
    df = _bam(cfg)
    assert hashlib.sha256(df.to_csv(index=False).encode()).hexdigest()[:20] == BAM_CU[loai]
    cfg["adaptive_rule"] = "cua_so24"
    assert hashlib.sha256(_bam(cfg).to_csv(index=False).encode()).hexdigest()[:20] == BAM_CU[loai]


def test_ewma_voi_luong_deu_gan_luat_cu():
    pool, _ = _log_hon_hop(30)
    cu = VictimThichNghi("victim:0", c_V=1e-9, window=24, H=24)
    ew = VictimThichNghi("victim:0", c_V=1e-9, window=24, H=24, luat="ewma72")
    for v in (cu, ew):
        v.quan_sat(30, pool)
    assert ew.uoc_V(30, pool) == pytest.approx(cu.uoc_V(30, pool), rel=1e-5)


def test_ewma_nho_lau_hon_cua_so():
    pool, _ = _log_hon_hop(30)
    pool.t = 30
    pool.swap("bg:0", zero_for_one=False, amount_in=50000.0)
    pool.t = 31
    cu = VictimThichNghi("victim:0", c_V=1e-9, window=24, H=24)
    ew = VictimThichNghi("victim:0", c_V=1e-9, window=24, H=24, luat="ewma72")
    for v in (cu, ew):
        v.quan_sat(31, pool)
    assert 0 < ew.uoc_V(31, pool) < cu.uoc_V(31, pool)


def test_ewma_chua_du_lich_su():
    pool, _ = _log_hon_hop(8)
    ew = VictimThichNghi("victim:0", c_V=1e-9, window=24, H=24, luat="ewma72")
    ew.quan_sat(8, pool)
    assert ew.uoc_V(8, pool) is None


def test_bo_arb_la_cach_uoc_bo_arb():
    v = VictimThichNghi("victim:0", c_V=1e-9, luat="bo_arb")
    assert v.cach_uoc == "bo_arb"
    pool, _ = _log_hon_hop(30)
    ref = VictimThichNghi("victim:0", c_V=1e-9, cach_uoc="bo_arb")
    for x in (v, ref):
        x.quan_sat(30, pool)
    assert v.uoc_V(30, pool) == ref.uoc_V(30, pool)


def test_luat_sai():
    with pytest.raises(ValueError):
        VictimThichNghi("victim:0", c_V=1e-9, luat="xyz")


def test_run_ewma_va_bo_arb_chay_duoc():
    for r in ("ewma72", "bo_arb"):
        cfg = nap_config("co_so")
        cfg.update(victim_type="adaptive", adaptive_rule=r)
        df = _bam(cfg)
        assert (df.owner == "victim:0").any()


def test_victim_mix_hai_nan_nhan():
    cfg = nap_config("co_so")
    cfg["victim_mix"] = {"omniscient": 1, "adaptive": 1}
    df = _bam(cfg)
    assert {"victim:0", "victim:1"} <= set(df.owner)
    assert df[df.owner == "victim:0"].t.min() < df[df.owner == "victim:1"].t.min()
    cfg["victim_mix"] = {"xyz": 1}
    with pytest.raises(ValueError):
        _bam(cfg)

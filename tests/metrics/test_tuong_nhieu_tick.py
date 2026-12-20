"""Lớp đo với tường rộng hơn một tick (kiểu né `rong` w=10 và `nhieu` n=5 của agents/evasion.py).

Định nghĩa vị thế ở tường: mint/burn nằm trong [lo, hi) và phủ tick tham chiếu wt (meta["wall_tick"] nếu
nằm trong [lo, hi), ngược lại lo). Nạn nhân: LP còn thanh khoản lúc te ở vị thế giao với [lo, hi), rộng không quá
max(w_max, hi - lo). Với tường một tick mọi số phải trùng tuyệt đối bản cũ (tuong_mot_tick_vang.json)."""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from metrics.indicators import pool_liquidity
from metrics.phases import phases
from metrics.pnl import _luong_vi_the, identify_roles, victim_loss, w_max_tu_meta

VANG = Path(__file__).with_name("tuong_mot_tick_vang.json")
Z0 = 1.0001 ** 52.5
COT = ["t", "seq", "kind", "owner", "role", "position_id", "tick_lower", "tick_upper", "liquidity", "amount0",
       "amount1", "fee0", "fee1", "sqrt_price_after", "tick_after", "liquidity_active_after", "external_price"]


def _dong(t, seq, kind, owner, pid=None, lo=None, hi=None, L=None, a0=0.0, a1=0.0, z=Z0, tick=105, La=1000.0):
    return dict(t=t, seq=seq, kind=kind, owner=owner, role=str(owner).split(":")[0], position_id=pid, tick_lower=lo,
                tick_upper=hi, liquidity=L, amount0=a0, amount1=a1, fee0=0.0, fee1=0.0, sqrt_price_after=z,
                tick_after=tick, liquidity_active_after=La, external_price=1.0)


def _log(tuong, nan_nhan, wall_range, wall_tick):
    """tuong: danh sách (lo, hi, L) của kẻ tấn công, mint ở t=1, burn ở t=4; nạn nhân mint ở t=2 và t=3."""
    r = [_dong(0, 0, "step", "platform"), _dong(0, 1, "mint", "bg:1", 1, -1000, 1000, 1e5, 5.0, 5.0)]
    seq, pid = 2, 2
    for lo, hi, L in tuong:
        r.append(_dong(1, seq, "mint", "attacker:0", pid, lo, hi, L, 0.0, 10.0))
        seq, pid = seq + 1, pid + 1
    r.append(_dong(1, seq, "step", "platform"))
    for t, u, L in nan_nhan:
        r.append(_dong(t, 0, "mint", u, pid, wall_tick, wall_tick + 1, L, 10.0, 10.0))
        pid += 1
    r.append(_dong(3, 5, "step", "platform"))
    for i, (lo, hi, L) in enumerate(tuong):
        r.append(_dong(4, i, "burn", "attacker:0", 2 + i, lo, hi, L, -1.0, -1.0))
    r.append(_dong(4, 9, "step", "platform", z=1.0, tick=0))
    r.append(_dong(5, 0, "swap", "attacker:0", a0=1000.0, a1=-800.0, z=0.9, tick=-1054))
    r.append(_dong(5, 1, "step", "platform", z=0.9, tick=-1054, La=1e5))
    r.append(_dong(6, 0, "step", "platform", z=0.9, tick=-1054, La=1e5))
    df = pd.DataFrame(r)[COT]
    for c in ("position_id", "tick_lower", "tick_upper"):
        df[c] = df[c].astype("Int64")
    df.attrs["meta"] = dict(wall_range=wall_range, wall_tick=wall_tick, fee=0.0001)
    return df


@pytest.fixture
def rong():
    return _log([(100, 110, 1000.0)], [(2, "victim:0", 500.0), (3, "victim:1", 300.0)], (100, 110), 105)


@pytest.fixture
def nhieu():
    tuong = [(100 + i, 101 + i, 200.0) for i in range(5)]
    return _log(tuong, [(2, "victim:0", 500.0), (3, "victim:1", 300.0)], (100, 105), 102)


def test_rong_moc_va_l_dinh(rong):
    ph = phases(rong)
    assert (ph["wall_tick_lower"], ph["wall_tick_upper"]) == (100, 110)
    assert ph["peak_liquidity"] == 1800.0
    assert (ph["t_m"], ph["t_50"], ph["t_peak"], ph["t_0"], ph["t_0_burn"]) == (1, 1, 3, 4, 4)
    assert ph["t_b"] == 5 and ph["breached"]


def test_rong_nan_nhan_va_ke_tan_cong(rong):
    ph = phases(rong)
    vai = identify_roles(rong, ph, w_max=1)
    assert vai["victims"] == {"victim:0", "victim:1"}
    assert vai["attackers"] == {"attacker:0"} and vai["main_attacker"] == "attacker:0"
    assert vai["wall_providers"] == {"attacker:0"}
    assert vai["wall_share"]["attacker:0"] == pytest.approx(1000.0 / 1800.0)
    assert "bg:1" not in vai["wall_share"].index


def test_rong_thiet_hai_nan_nhan_duong(rong):
    ph = phases(rong)
    vl = victim_loss(rong, ph)
    t = vl.loc["TOTAL"]
    x_back = sum(_luong_vi_the(L, 105, 106, 0.9)[0] for L in (500.0, 300.0))
    assert t["x_dep"] == pytest.approx(20.0) and t["x_back"] == pytest.approx(x_back)
    assert t["E_full"] == pytest.approx((20.0 + t["p_alpha"] * 20.0) - t["p_alpha"] * x_back)
    assert t["loss_full"] > 0.0


def test_rong_pool_liquidity(rong):
    pl = pool_liquidity(rong, phases(rong))
    assert pl["L_max"] == 1800.0 and pl["L_at_tb"] == 800.0
    assert pl["drop_at_tb"] == pytest.approx(1000.0 / 1800.0)


def test_nhieu_khong_nem_value_error(nhieu):
    ph = phases(nhieu)
    assert (ph["wall_tick_lower"], ph["wall_tick_upper"]) == (100, 105)
    assert ph["peak_liquidity"] == 1000.0
    assert (ph["t_m"], ph["t_50"], ph["t_peak"], ph["t_0"], ph["t_0_burn"]) == (1, 2, 3, 4, 4)
    assert ph["t_b"] == 5


def test_nhieu_nan_nhan_ke_tan_cong_va_thiet_hai(nhieu):
    ph = phases(nhieu)
    vai = identify_roles(nhieu, ph, w_max=1)
    assert vai["victims"] == {"victim:0", "victim:1"}
    assert vai["main_attacker"] == "attacker:0" and vai["wall_providers"] == {"attacker:0"}
    assert vai["wall_share"]["attacker:0"] == pytest.approx(200.0 / 1000.0)
    t = victim_loss(nhieu, ph).loc["TOTAL"]
    assert t["x_dep"] == pytest.approx(20.0) and t["loss_full"] > 0.0
    pl = pool_liquidity(nhieu, ph)
    assert pl["L_max"] == 1000.0 and pl["L_at_tb"] == 800.0 and pl["drop_at_tb"] == pytest.approx(0.2)


def test_khong_co_vi_the_nao_o_tuong_thi_value_error():
    df = _log([(100, 110, 1000.0)], [], (200, 210), 205)
    with pytest.raises(ValueError):
        phases(df)


def test_pool_liquidity_khong_nem_index_error_khi_khong_nan_nhan_va_tuong_rong():
    df = _log([(100, 110, 1000.0)], [], (100, 110), 105)
    ph = phases(df)
    pl = pool_liquidity(df, ph)
    assert pl["L_max"] == 1000.0 and pl["L_at_tb"] == 0.0 and pl["drop_at_tb"] == 1.0


def test_ph_do_nguoi_goi_dung_khong_co_khoa_moi():
    df = _log([(105, 106, 1000.0)], [(2, "victim:0", 500.0), (3, "victim:1", 300.0)], (105, 106), 105)
    ph = phases(df)
    ph.pop("wall_tick_ref", None)
    assert identify_roles(df, ph, w_max=1)["victims"] == {"victim:0", "victim:1"}
    assert pool_liquidity(df, ph)["L_max"] == 1800.0


_ne_cache: dict = {}


def _chay_ne(bp, ne=None, vt="adaptive"):
    from scenarios.quet_gd2 import danh_sach_viec, dong_ket_qua
    khoa = (bp, json.dumps(ne, sort_keys=True), vt)
    if khoa not in _ne_cache:
        vu, b, v, sd, fs, bang, ex = next(
            x for x in danh_sach_viec("tdsc", seeds=1, nhanh=True)
            if x[1] == bp and x[2] == vt and x[6]["cot"]["ke_tan_cong"] == 1)
        cfg = ex["cfg"] if ne is None else dict(ex["cfg"], _ne=ne)
        _ne_cache[khoa] = dong_ket_qua(vu, b, v, sd, fs, bang, "f001", cfg, ex["cot"])
    return _ne_cache[khoa]


@pytest.mark.parametrize("bp", ["khong", "pwr", "pwrd"])
def test_chay_that_nhieu_n5(bp):
    r = _chay_ne(bp, {"kieu": "nhieu", "n": 5})
    assert r["wall_tick_lower"] == r["wall_tick_lower"]
    if r["breached"]:
        assert not math.isnan(r["victim_loss_full"])
        if bp == "khong":
            assert r["victim_loss_full"] > 0.0
            assert r["n_victims"] > 0


@pytest.mark.parametrize("bp", ["khong", "pwrd"])
def test_chay_that_rong_w10(bp):
    r = _chay_ne(bp, {"kieu": "rong", "w": 10})
    if r["breached"]:
        assert not math.isnan(r["victim_loss_full"])
        if bp == "khong":
            assert r["victim_loss_full"] > 0.0


def _phang(x):
    if isinstance(x, pd.Series):
        return {str(k): _phang(v) for k, v in x.items()}
    if isinstance(x, dict):
        return {str(k): _phang(v) for k, v in x.items()}
    if isinstance(x, (set, frozenset)):
        return sorted(str(v) for v in x)
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, float, np.integer, np.floating)):
        return None if x != x else float(x)
    return None if x is None else str(x)


CA_VANG = [("tdsc", "khong", "omniscient"), ("tdsc", "khong", "adaptive"), ("tdsc", "cap50", "omniscient"),
           ("tdsc", "cap50", "adaptive"), ("tdsc", "pwrd", "adaptive"), ("tdsc_wid", "wid", "adaptive")]


def _viec(che_do, bp, vt):
    from scenarios.quet_gd2 import danh_sach_viec
    ds = danh_sach_viec(che_do, seeds=1, nhanh=True)
    if che_do == "tdsc_wid":
        return next(x for x in ds if x[1].startswith("wid_a2.0_w50") and x[2] == vt and x[6]["cot"]["ke_tan_cong"] == 1)
    return next(x for x in ds if x[1] == bp and x[2] == vt and x[6]["cot"]["ke_tan_cong"] == 1)


def chay_ca(che_do, bp, vt) -> dict:
    from metrics.report import summarize
    from scenarios.batch import cau_hinh_bien_the
    from scenarios.run import run_frame
    vu, b, v, sd, fs, bang, ex = _viec(che_do, bp, vt)
    cfg = cau_hinh_bien_the(vu, "f001")
    bp_cfg = dict(bang[b] or {})
    bp_cfg.pop("_cfg", None)
    cfg.update(defense=bp_cfg if bp_cfg.get("name") else None, victim_type=v, attacker_farm_share=0.0)
    cfg.update(ex["cfg"])
    df = run_frame(cfg, sd)
    ph = phases(df)
    vai = identify_roles(df, ph, w_max=w_max_tu_meta(df)) if ph["breached"] else {}
    return dict(w_max=w_max_tu_meta(df), summarize=_phang(summarize(df)), vai=_phang(vai))


@pytest.mark.parametrize("ca", CA_VANG, ids=lambda c: "-".join(c))
def test_tuong_mot_tick_khong_doi(ca):
    vang = json.loads(VANG.read_text(encoding="utf-8"))["|".join(ca)]
    moi = chay_ca(*ca)
    assert moi == vang

import warnings

import pandas as pd
import pytest

from agents.attacker import Attacker
from agents.base import tick_chua_gia
from agents.victim import VictimToanTri, VictimThichNghi, l_v_sao
from engine import Pool, sqrt_price_at_tick
from scenarios.quet_gd2 import phat_nan_nhan, von_gio_tuong
from scenarios.run import nap_config, run_frame


def _chay(cfg, seed=0):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return run_frame(cfg, seed)


def test_victim_he_so_phi_giam_muc_tieu():
    pool = Pool(0.0025, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    pool.mint("bg:1", -10, 10, 1e6)
    v1 = VictimToanTri("victim:0", V=1e5, c_V=1e-6, he_so_phi=1.0)
    v2 = VictimToanTri("victim:0", V=1e5, c_V=1e-6, he_so_phi=0.5)
    assert v1.he_so_phi == 1.0 and v2.he_so_phi == 0.5
    assert l_v_sao(pool.fee * 0.5, 1e5, 1e6, 1e-6) < l_v_sao(pool.fee, 1e5, 1e6, 1e-6)
    assert VictimThichNghi("victim:1", c_V=1e-6, he_so_phi=0.3).he_so_phi == 0.3


def _tuong_co_phi(phat: int, n_gio: int):
    pool = Pool(0.01, sqrt_price_at_tick(0) * 1.0001 ** 0.25, phat_rut_som=phat)
    pool.t = 0
    pool.mint("bg:1", -2000, 2000, 1e6)
    a = Attacker("attacker:0", L_A=1e9, t_m=0, kho_token0=0.0, c_A=0.5, t_0=n_gio, kappa_gio=0.0)
    from agents.base import Market

    class _TT(Market):
        def external_price(self, t):
            return 1.0
    a.act(0, pool, _TT())
    for t in range(1, n_gio):
        pool.t = t
        pool.swap("bg:0", zero_for_one=False, amount_in=2000.0)
        pool.swap("bg:0", zero_for_one=True, amount_in=2000.0)
    pool.t = n_gio
    return a, pool


def test_kappa_quyet_giu_theo_chi_phi_von():
    a, pool = _tuong_co_phi(phat=100, n_gio=40)
    them = a._ke_hoach_giu(40, pool)
    assert them == 60
    a.kappa_gio = 1e3
    assert a._ke_hoach_giu(40, pool) == 0
    a.kappa_gio = 0.0
    assert a._ke_hoach_giu(40, pool) == 60
    a2, pool2 = _tuong_co_phi(phat=30, n_gio=40)
    assert a2._ke_hoach_giu(40, pool2) == 0


def test_kappa_none_khong_doi_hanh_vi():
    cfg = nap_config("co_so")
    cfg["defense"] = {"name": "phat", "cua_so": 168}
    a = _chay(cfg).attrs["meta"]
    cfg["kappa"] = 1e9
    b = _chay(cfg).attrs["meta"]
    assert a["t_rut"] == b["t_rut"] == cfg["t_0"] and b["attacker_giu_them"] == 0
    cfg["kappa"] = 0.0
    c = _chay(dict(cfg, steps=cfg["t_0"] + 168 + 72)).attrs["meta"]
    assert c["attacker_giu_them"] > 0 and c["t_rut"] > cfg["t_0"]


def test_victim_bao_phat_vao_it_hon():
    cfg = nap_config("co_so")
    cfg["defense"] = {"name": "phat", "cua_so": 168}
    ko = _chay(cfg)
    co = _chay(dict(cfg, victim_bao_phat=True))
    L_ko = ko[(ko.kind == "mint") & ko.owner.str.startswith("victim:")].liquidity.sum()
    L_co = co[(co.kind == "mint") & co.owner.str.startswith("victim:")].liquidity.sum()
    assert L_co < L_ko
    assert ko.attrs["meta"]["victim_c_eff"] == co.attrs["meta"]["victim_c_eff"]


def test_moi_gio_trong_gioi_han():
    cfg = nap_config("co_so")
    df = _chay(dict(cfg, attacker_moi_gio=True))
    m = df.attrs["meta"]
    assert 96 <= m["t_rut"] <= 216
    assert 0.25 - 1e-9 <= m["attacker_mu_cuoi"] <= 4.0 + 1e-9
    assert (df[df.kind == "burn"].groupby("owner").size().get("attacker:0", 0)) >= 1


def test_moi_gio_tat_mac_dinh():
    cfg = nap_config("co_so")
    m = _chay(cfg).attrs["meta"]
    assert m["attacker_n_chinh"] == 0 and m["t_rut"] == cfg["t_0"] and m["attacker_mu_cuoi"] == 1.0


def test_von_gio_tuong_va_phat_nan_nhan():
    cfg = nap_config("co_so")
    df = _chay(cfg)
    assert von_gio_tuong(df) > 0
    assert phat_nan_nhan(df) == 0.0
    df2 = pd.DataFrame({"kind": ["donate"], "owner": ["victim:0"], "fee0": [0.0], "fee1": [3.0], "t": [1],
                        "sqrt_price_after": [1.0]})
    assert phat_nan_nhan(df2) == pytest.approx(3.0)

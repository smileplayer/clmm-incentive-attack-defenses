import pandas as pd
import pytest

from metrics.phases import label_phases, phases, wall_liquidity
from metrics.timeseries import build_timeseries
from scenarios.fake_log import make_fake_log


@pytest.fixture(scope="module", params=[0, 1, 2])
def df(request):
    return make_fake_log(request.param)


@pytest.fixture(scope="module")
def ph(df):
    return phases(df)


def test_do_dung_tuong(df, ph):
    m = df.attrs["meta"]
    assert ph["wall_tick_lower"] == m["wall_tick"]
    assert ph["wall_tick_upper"] == m["wall_tick"] + 1


def test_moc_khop_kich_ban(df, ph):
    m = df.attrs["meta"]
    assert ph["t_m"] == m["t_m"]
    assert ph["t_0"] == m["t_0"] == ph["t_0_burn"]
    assert ph["t_peak"] == max(m["victim_mint_t"])
    assert ph["t_m"] <= ph["t_50"] <= ph["t_peak"] < ph["t_0"]


def test_sap_gia(df, ph):
    t_0 = df.attrs["meta"]["t_0"]
    assert ph["breached"]
    assert t_0 <= ph["t_oot"] <= ph["t_b"] <= t_0 + 2
    assert ph["delta_extract"] <= 2 and ph["delta_build"] == 96


def test_cua_so_va_nhan(df, ph):
    w = ph["windows"]
    assert w["Before"] == (24, 47) and w["Prep"] == (48, 143)
    assert w["Attack"] == (144, ph["t_b"]) and w["Post"] == (ph["t_b"] + 1, ph["t_b"] + 24)
    nhan = label_phases(build_timeseries(df), ph)
    dem = nhan.value_counts()
    assert dem["Before"] == 24 and dem["Prep"] == 96 and dem["Post"] == 24
    assert pd.isna(nhan.loc[0])


def test_khong_sap_thi_khong_co_t_b(df):
    t_0 = df.attrs["meta"]["t_0"]
    truoc = df[df["t"] < t_0 + 0].copy()
    ph = phases(truoc)
    assert ph["t_0"] is None and not ph["breached"]
    assert ph["windows"]["Attack"] is None


def test_wall_liquidity_cong_don(df):
    wl = wall_liquidity(df)
    lo = df.attrs["meta"]["wall_tick"]
    e = wl[wl["tick_lower"] == lo]
    assert e["L_wall"].iloc[-1] == pytest.approx(e["dL"].sum())
    assert (e["L_wall"] >= -1e-6).all()


def _tuong_rat_nho(df, t_rut):
    """Tường của kẻ tấn công chỉ bằng 1% thanh khoản ở tick, phần còn lại của nạn nhân: lúc rút tường L giảm dưới 5%."""
    x = df.copy()
    x["liquidity"] = x["liquidity"].astype(float)
    x.loc[x["kind"].isin(["mint", "burn"]) & (x["role"] == "attacker"), "liquidity"] *= 1e-3
    x.attrs = {**df.attrs, "meta": {**df.attrs["meta"], "t_rut": t_rut}}
    return x


def test_tuong_nho_lay_moc_rut_tu_meta(df, ph):
    x = _tuong_rat_nho(df, df.attrs["meta"]["t_0"])
    p = phases(x)
    assert p["t_0"] == ph["t_0"] and p["breached"] and p["t_b"] == ph["t_b"]


def test_tuong_nho_khong_co_moc_rut_thi_giu_nguyen(df, ph):
    p = phases(_tuong_rat_nho(df, None))
    assert p["t_0"] is None or p["t_0"] > ph["t_0"]


def test_moc_do_duoc_thi_khong_dung_meta(df, ph):
    x = df.copy()
    x.attrs = {**df.attrs, "meta": {**df.attrs["meta"], "t_rut": ph["t_0"] + 1}}
    assert phases(x)["t_0"] == ph["t_0"]

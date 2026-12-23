"""Đặc tả G: nạn nhân nạp theo nhóm (G1), bảng VU_THAT (G2), arbitrageur kéo giá trước lượt bot (G3), cột
farm_truoc (G5)."""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from agents.victim import VictimThichNghi, VictimToanTri
from engine import Pool, sqrt_price_at_tick, tick_at_sqrt_price
from scenarios import quet_gd2
from scenarios import quet_tn_that as tn
from scenarios import run as R
from scenarios.batch import FILE_TO_HOP, cau_hinh_bien_the

GOC = Path(__file__).resolve().parents[2]
THU_MUC_DO = GOC / "ket_qua" / "that" / "phan_ung_lp"
DS = json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))
VU = {v["id"]: v for v in DS}
BT = "f001_sau045_that"
Z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25


def cfg_nhom(vu: dict, m: float = 1.0, **them) -> dict:
    """Kiểu nn10, nạn nhân toàn tri, cỡ tường m·L_A; c_V giữ theo tường gốc như khi quét lưới."""
    cfg = cau_hinh_bien_the(vu, BT)
    cfg.update(tn.cfg_kieu(vu, "nn10", BT), victim_type="omniscient")
    cfg["L_A"] *= m
    cfg.update(them)
    return cfg


def truoc_rut(df) -> pd.DataFrame:
    """Các dòng mint và burn đứng trước lần rút đầu của kẻ tấn công trong log."""
    df = df.reset_index(drop=True)
    i = df.index[(df.kind == "burn") & (df.owner == "attacker:0")][0]
    x = df.iloc[:i]
    return x[x.kind.isin(["mint", "burn"])]


def tong_L(x: pd.DataFrame) -> float:
    return float((np.where(x.kind == "mint", 1.0, -1.0) * x.liquidity.astype(float)).sum())


def L_nan_nhan(df) -> float:
    x = truoc_rut(df)
    return tong_L(x[x.role == "victim"])


def test_G1a_muoi_vi_chia_nhau_muc_cua_mot_nan_nhan():
    cfg = cfg_nhom(VU["L27_00"])
    assert cfg["victim_nhom"] is True and cfg["n_victims"] == 10
    df = R.run_frame(cfg, 0)
    assert df[(df.role == "victim") & (df.kind == "mint")].owner.nunique() == 10
    assert L_nan_nhan(df) == pytest.approx((1 / math.sqrt(cfg["k"]) - 1) * cfg["L_A"], rel=0.02)


def test_G1b_tuong_mong_thi_nan_nhan_nap_it_theo_lemma4():
    """k = 0,25, không bot: tổng L nạn nhân = √(f·V·E/c_V) − E với E là L không phải nạn nhân ở tick của họ."""
    vu = dict(VU["L27_00"], k=0.25)
    tong = {}
    for m in (1.0, 0.05):
        cfg = cfg_nhom(vu, m)
        assert cfg["k"] == 0.25 and "lp_bot" not in cfg
        df = R.run_frame(cfg, 0)
        x = truoc_rut(df)
        tick = int(x[x.role == "victim"].tick_lower.iloc[0])
        phu = x[(x.role != "victim") & (x.tick_lower <= tick) & (x.tick_upper > tick)]
        E = tong_L(phu)
        tong[m] = L_nan_nhan(df)
        mong = math.sqrt(cfg["fee"] * cfg["n_farmers"] * cfg["Q"] * E / cfg["c_V"]) - E
        assert tong[m] == pytest.approx(mong, rel=0.05), m
    assert tong[0.05] < 0.6 * tong[1.0]


def test_G1c_mac_dinh_tat():
    cfg = cfg_nhom(VU["L27_00"])
    del cfg["victim_nhom"]
    cu = R.run_frame(cfg, 0)
    pd.testing.assert_frame_equal(cu, R.run_frame(dict(cfg, victim_nhom=False), 0))
    assert L_nan_nhan(R.run_frame(dict(cfg, victim_nhom=True), 0)) < 0.9 * L_nan_nhan(cu)


@pytest.mark.parametrize("n", [1, 10])
def test_G1d_tong_muoi_vi_bang_mot_vi_khi_vao_cung_gio(monkeypatch, n):
    monkeypatch.setattr(R, "gio_vao_nan_nhan", lambda cfg, seed: [cfg["t_m"] + 2] * cfg["n_victims"])
    cfg = cfg_nhom(VU["L27_00"], n_victims=n, victim_vao_that=False)
    df = R.run_frame(cfg, 0)
    assert df[(df.role == "victim") & (df.kind == "mint")].owner.nunique() == n
    assert L_nan_nhan(df) == pytest.approx((1 / math.sqrt(cfg["k"]) - 1) * cfg["L_A"], rel=0.02)


@pytest.mark.parametrize("them", [{"victim_tran_lemma4": True}, {"c_V_von": 1e-4}], ids=["tran", "c_von"])
def test_G1_khong_di_cung_tran_hoac_c_von(them):
    with pytest.raises(ValueError):
        R.run_frame(cfg_nhom(VU["L27_00"], **them), 0)


V, C_V, PHI, HE_PHI = 72000.0, 1e-6, 0.0001, 0.8


def be_nhom(lop, L_bg: float, L_kia: float, khoang: tuple[int, int] = (0, 1)):
    """Bể có nền L_bg phủ tick 0 và ví nạn nhân thứ hai giữ L_kia trong `khoang`; trả (bể, ví đang xét)."""
    p = Pool(PHI, Z0)
    if L_bg:
        p.mint("bg:1", -200, 200, L_bg)
    them = {"V": V} if lop is VictimToanTri else {}
    a, b, c = (lop(f"victim:{k}", c_V=C_V, he_so_phi=HE_PHI, **them) for k in range(3))
    assert a.nhom is None
    if lop is VictimThichNghi:
        a.uoc_V = lambda t, pool: V
    b.tick_lower, b.tick_upper = khoang
    b.vi_the.append(p.mint(b.owner, *khoang, L_kia)[0])
    a.nhom = [a, b, c]
    return p, a


@pytest.mark.parametrize("lop", [VictimToanTri, VictimThichNghi])
@pytest.mark.parametrize("khoang", [(0, 1), (1000, 1004)], ids=["phu_tick", "ngoai_tick"])
def test_G1_muc_tieu_moi_vi(lop, khoang):
    """E chỉ gồm thanh khoản không của nạn nhân; chia cho 3 ví cấu hình, kể cả ví chưa vào."""
    p, a = be_nhom(lop, 1e6, 5e5, khoang)
    a.act(0, p, None)
    mong = (math.sqrt(PHI * HE_PHI * V * 1e6 / C_V) - 1e6) / 3
    assert a.L_hien_tai(p) == pytest.approx(mong, rel=1e-9)


@pytest.mark.parametrize("lop", [VictimToanTri, VictimThichNghi])
def test_G1_khong_con_thanh_khoan_ngoai_nhom_thi_muc_tieu_0(lop):
    p, a = be_nhom(lop, 0.0, 1e6)
    a.act(0, p, None)
    assert a.L_hien_tai(p) == 0


def bang_vu_that() -> list[tuple]:
    """13 bộ (vu, gio_giu, k_dinh, tre_xa) tính từ hai file đo, xếp theo số vụ."""
    k = pd.read_csv(THU_MUC_DO / "do_k_truoc_rut.csv")
    k = k[k.s_dinh > 1e-6].sort_values("vu")
    tre = pd.read_csv(THU_MUC_DO / "do_tre_xa_theo_vu.csv").set_index("vu")
    return [(int(v), int(round(g)), float(round(kd, 4)),
             int(round(tre.toot_rut_h[v])) if tre.tin_cay[v] else 1) for v, g, kd in zip(k.vu, k.gio_giu, k.k_dinh)]


def vi_tri_kich_ban() -> list[tuple[int, str]]:
    return [(j, DS[i]["id"]) for j, i in enumerate(np.random.default_rng(0).permutation(len(DS)))]


def test_G2_bang_khop_hai_file_do():
    mong = bang_vu_that()
    assert len(mong) == 13
    assert [tuple(x) for x in tn.VU_THAT] == mong
    assert not [t for t in ("GIO_GIU_THAT", "TRE_XA_THAT", "K_THAT") if hasattr(tn, t)]


def test_G2_moi_vu_duoc_2_hoac_3_kich_ban():
    mong = bang_vu_that()
    dem = {}
    for j, ma in vi_tri_kich_ban():
        x = tuple(tn.vu_that(ma))
        assert x == mong[j % 13], ma
        dem[x[0]] = dem.get(x[0], 0) + 1
    assert set(dem) == {x[0] for x in mong} and set(dem.values()) == {2, 3}
    with pytest.raises(ValueError):
        tn.vu_that("khong_co")


def test_G2_k_that_bu_vi_da_thoat():
    mong = bang_vu_that()
    for j, ma in vi_tri_kich_ban():
        _, _, k_dinh, tre = mong[j % 13]
        k = k_dinh if tre == 0 else 1 / (1 + (1 / math.sqrt(k_dinh) - 1) / 0.75) ** 2
        assert tn.k_that(ma) == pytest.approx(k, rel=1e-12), ma
        assert tn.k_that(ma) <= k_dinh
    with pytest.raises(ValueError):
        tn.k_that("khong_co")


def test_G2_lich_that():
    mong = bang_vu_that()
    for j, ma in vi_tri_kich_ban():
        _, giu, _, tre = mong[j % 13]
        x = tn.lich_that(ma, 48)
        assert x == {"wall_schedule": [[48, 0.6], [48 + max(1, round(0.2 * giu)), 0.4]], "t_0": 48 + giu,
                     "tre_xa": tre, "steps": 48 + giu + tre + 72}, ma
    with pytest.raises(ValueError):
        tn.lich_that("khong_co", 48)


@pytest.mark.parametrize("ma", ["L27_03", "L27_12"])
def test_G3_bot_phu_gia_ngoai_truoc_tuong(ma):
    cfg = cau_hinh_bien_the(VU[ma], BT)
    cfg.update(tn.cfg_kieu(VU[ma], "that", BT), victim_type="adaptive")
    df = R.run_frame(cfg, 0)
    t_m = cfg["t_m"]
    gia = df[df.kind == "step"].set_index("t").external_price
    theo_gio = df[(df.kind == "mint") & (df.owner == "lpbot:0")].groupby("t")[["tick_lower", "tick_upper"]]
    for ten, bot in (("lần đặt farmer thấy", theo_gio.first()), ("lần đặt cuối", theo_gio.last())):
        phu = [bot.tick_lower[t] <= tick_at_sqrt_price(math.sqrt(gia[t])) < bot.tick_upper[t] for t in range(t_m)]
        assert np.mean(phu) >= 0.9, f"{ten}: bot chỉ phủ giá ngoài ở {sum(phu)}/{t_m} giờ"


def test_G5_cot_farm_truoc(monkeypatch):
    goc, log = quet_gd2.run_frame, []

    def giu(cfg, seed, *a, **k):
        log.append(goc(cfg, seed, *a, **k))
        return log[-1]
    monkeypatch.setattr(quet_gd2, "run_frame", giu)
    r = tn.mot_luot(VU["L27_00"], "bot01", 1.0, "khong", 0, BT, 1.0)
    df = log[0]
    t_m = df.attrs["meta"]["t_m"]
    x = df[(df.role == "farmer") & (df.kind == "swap") & (df.t >= 24) & (df.t < t_m)]
    mong = float(x.amount1.clip(lower=0).sum()) / (t_m - 24)
    assert mong > 0
    assert r["farm_truoc"] == pytest.approx(mong, rel=1e-9)
    assert "lift_farm" in r

"""Kiểu tác nhân "that": bot trong phát lại (F1), lượt đối chứng (F2), nạn nhân sau khi tường rút (F3), độ sập tính trễ
xả (F4), trễ xả thật (F5), k thật (F6), danh sách kiểu và cỡ tường (F7)."""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import engine
from agents.base import tick_chua_gia
from scenarios import quet_gd2
from scenarios import quet_tn_that as tn
from scenarios.batch import FILE_TO_HOP, cau_hinh_bien_the
from scenarios.hieu_chinh import do_sap
from scenarios.run import run_frame

GOC = Path(__file__).resolve().parents[2]
THU_MUC_DO = GOC / "ket_qua" / "that" / "phan_ung_lp"
DS = json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))
VU = {v["id"]: v for v in DS}
BT = "f001_sau045_that"


def test_F1_bot_trong_phat_lai_dat_quanh_gia_cua_be_phat_lai(monkeypatch):
    cfg = cau_hinh_bien_the(VU["L27_00"], BT)
    cfg.update(tn.cfg_kieu(VU["L27_00"], "bot1", BT), victim_type="adaptive", tre_xa=3)
    df = run_frame(cfg, 0)
    goc_bot = df[(df.kind == "mint") & (df.owner == "lpbot:0")]
    w = set((goc_bot.tick_upper - goc_bot.tick_lower).astype(int))
    that, ghi = engine.be_phat_lai, []

    def be(*a, **k):
        pool = that(*a, **k)
        mint = pool.mint

        def ghi_mint(owner, lo, hi, L, *x, **y):
            if str(owner).startswith("lpbot:"):
                ghi.append((tick_chua_gia(pool), lo, hi, L))
            return mint(owner, lo, hi, L, *x, **y)
        pool.mint = ghi_mint
        return pool
    monkeypatch.setattr(engine, "be_phat_lai", be)
    assert quet_gd2.phat_lai_ban_thang(df) is not None
    assert ghi
    assert {hi - lo for _, lo, hi, _ in ghi} == w
    assert all(L == pytest.approx(cfg["lp_bot"]["L"]) for *_, L in ghi)
    ngoai = [(tick, lo, hi) for tick, lo, hi, _ in ghi if not lo <= tick < hi]
    assert not ngoai, f"{len(ngoai)}/{len(ghi)} lần mint của bot lệch giá, ví dụ {ngoai[:3]}"


def test_F2_loi_xa_tinh_tay():
    """Bán 100 và 50 token0 thu 90 và 40 token1, kho đầu 200, c_A 0,5: 130 + (200 − 150)·0,5 = 155."""
    df = pd.DataFrame([
        dict(kind="swap", owner="attacker:0", amount0=100.0, amount1=-90.0),
        dict(kind="swap", owner="attacker:0", amount0=50.0, amount1=-40.0),
        dict(kind="swap", owner="attacker:0", amount0=-30.0, amount1=33.0),
        dict(kind="swap", owner="farmer:0", amount0=10.0, amount1=-9.0),
        dict(kind="burn", owner="attacker:0", amount0=7.0, amount1=8.0),
    ])
    df.attrs["meta"] = {"attacker_inventory": 200.0, "c_A": 0.5}
    assert tn.loi_xa(df) == pytest.approx(155.0)


@pytest.mark.parametrize("ma", ["L27_00", "L27_01"])
def test_F2_excess_chay_gan_excess_phat_lai(ma):
    r = tn.mot_luot(VU[ma], "goc", 1.0, "khong", 0, BT, 1.0)
    lech = abs(r["dc_excess_chay"] - r["dc_excess"])
    assert lech < 20 or lech < 0.05 * abs(r["dc_excess"]), (r["dc_excess_chay"], r["dc_excess"])
    assert r["ban_doi_chung"] > 0


def test_F2_khong_nan_nhan_thi_excess_chay_bang_0(monkeypatch):
    monkeypatch.setitem(tn.KIEU, "thu_0_vi", {"n_victims": 0})
    r = tn.mot_luot(VU["L27_00"], "thu_0_vi", 1.0, "khong", 0, BT, 1.0)
    assert r["dc_excess_chay"] == 0
    assert r["ban_doi_chung"] > 0


def cfg_na(**them) -> dict:
    """Bể không lệnh nền, k = 0,3: ví nạn nhân đủ lớn để sau khi tường rút một bước giá vẫn còn trong khoảng của nó."""
    c = dict(cau_hinh_bien_the({"id": "NA", "k": 0.3}, "f001"), victim_type="omniscient", bg_rate=0, tre_xa=3)
    c.update(them)
    return c


def pu(p, d=0, **them) -> dict:
    return {"p": p, "d": d, **them}


def su_kien_sau(df) -> list[tuple[int, str, str]]:
    """(t, loại, ví) của mọi mint/burn nạn nhân sau bước rút tường."""
    v = df[(df.role == "victim") & df.kind.isin(["mint", "burn"]) & (df.t > df.attrs["meta"]["t_rut"])]
    return [(int(t), k, o) for t, k, o in zip(v.t, v.kind, v.owner)]


def vi_con_vi_the(df) -> set[str]:
    t_rut = df.attrs["meta"]["t_rut"]
    v = df[(df.role == "victim") & df.kind.isin(["mint", "burn"]) & (df.t <= t_rut)]
    L = (np.where(v.kind == "mint", 1.0, -1.0) * v.liquidity.astype(float)).groupby(v.owner).sum()
    return set(L[L > 1].index)


@pytest.mark.parametrize("vt", ["omniscient", "adaptive"])
def test_F3_khoa_tat_thi_log_nhu_cu(vt):
    a = run_frame(cfg_na(victim_type=vt, victim_phan_ung=pu(0.5)), 0)
    b = run_frame(cfg_na(victim_type=vt, victim_phan_ung=pu(0.5, dong_bang=False, trong_khoang=False)), 0)
    pd.testing.assert_frame_equal(a, b)


@pytest.mark.parametrize("vt,n", [("omniscient", 1), ("adaptive", 1), ("omniscient", 10)])
def test_F3_dong_bang_vi_khong_nhan_ra_dung_yen(vt, n):
    c = cfg_na(victim_type=vt, n_victims=n, victim_tran_lemma4=n > 1)
    assert su_kien_sau(run_frame(dict(c, victim_phan_ung=pu(0.0)), 0))
    df = run_frame(dict(c, victim_phan_ung=pu(0.0, dong_bang=True)), 0)
    assert vi_con_vi_the(df)
    assert su_kien_sau(df) == []


def test_F3_dong_bang_chi_vi_nhan_ra_moi_rut():
    """Seed 1: khi không đóng băng, hai ví không nhận ra vẫn mint sau khi tường rút."""
    c = cfg_na(n_victims=10, victim_tran_lemma4=True)
    cu = run_frame(dict(c, victim_phan_ung=pu(0.5)), 1)
    khong_thay = {x["owner"] for x in cu.attrs["meta"]["victim_phan_ung_kq"] if not x["thay"]}
    assert khong_thay & {o for _, _, o in su_kien_sau(cu)}
    df = run_frame(dict(c, victim_phan_ung=pu(0.5, dong_bang=True)), 1)
    thay = {x["owner"] for x in df.attrs["meta"]["victim_phan_ung_kq"] if x["thay"]}
    co = vi_con_vi_the(df)
    assert co & thay and co - thay
    t_rut = df.attrs["meta"]["t_rut"]
    ev = su_kien_sau(df)
    assert {(t, k) for t, k, _ in ev} == {(t_rut + 1, "burn")}
    assert {o for _, _, o in ev} == co & thay


@pytest.mark.parametrize("vt", ["omniscient", "adaptive"])
def test_F3_dong_bang_vi_nhan_ra_cho_toi_luc_phan_ung(vt):
    df = run_frame(cfg_na(victim_type=vt, victim_phan_ung=pu(1.0, 2, dong_bang=True)), 0)
    t_rut = df.attrs["meta"]["t_rut"]
    assert su_kien_sau(df) == [(t_rut + 3, "burn", "victim:0")]


@pytest.mark.parametrize("vt", ["omniscient", "adaptive"])
def test_F3_trong_khoang_gia_da_ra_thi_dung_yen(vt):
    """k = 0,8 (ví mỏng): xả ngay bước rút đẩy giá ra khỏi khoảng trước lượt phản ứng, nên không rút, không vào lại."""
    df = run_frame(cfg_na(k=0.8, c_V=cau_hinh_bien_the({"id": "NA", "k": 0.8}, "f001")["c_V"], victim_type=vt,
                          tre_xa=0, victim_phan_ung=pu(1.0, trong_khoang=True)), 0)
    assert vi_con_vi_the(df) == {"victim:0"}
    v = df[(df.role == "victim") & (df.kind == "mint")].iloc[0]
    t_rut = df.attrs["meta"]["t_rut"]
    tick = df[(df.kind == "step") & (df.t == t_rut)].tick_after.iloc[0]
    assert not v.tick_lower <= tick < v.tick_upper
    assert su_kien_sau(df) == []


@pytest.mark.parametrize("vt", ["omniscient", "adaptive"])
def test_F3_trong_khoang_gia_con_trong_thi_rut_het(vt):
    df = run_frame(cfg_na(victim_type=vt, victim_phan_ung=pu(1.0, trong_khoang=True)), 0)
    t_rut = df.attrs["meta"]["t_rut"]
    assert su_kien_sau(df) == [(t_rut + 1, "burn", "victim:0")]
    v = df[(df.role == "victim") & df.kind.isin(["mint", "burn"])]
    assert (np.where(v.kind == "mint", 1.0, -1.0) * v.liquidity.astype(float)).sum() == pytest.approx(0.0, abs=1e-6)


@pytest.mark.parametrize("la", [{"dongbang": True}, {"trong_khoan": True}, {"q": 1}])
def test_F3_khoa_la_bao_loi(la):
    with pytest.raises(ValueError):
        run_frame(cfg_na(victim_phan_ung=pu(0.5, **la)), 0)


def test_F3_hang_so_kieu_that():
    assert tn.PHAN_UNG_THAT == {"p": 0.25, "d": 0, "dong_bang": True, "trong_khoang": True}


@pytest.mark.parametrize("them,buoc_cuoi", [({}, 7), ({"tre_xa": None}, 7), ({"tre_xa": 0}, 7), ({"tre_xa": 4}, 11)])
def test_F4_do_sap_tinh_ca_tre_xa(them, buoc_cuoi):
    """t_rut = 5, xả 3 bước: bước cuối = 5 + tre_xa + 2. Căn giá ở bước t là 100 − t."""
    df = pd.DataFrame([dict(kind="step", t=t, sqrt_price_after=100.0 - t) for t in range(20)])
    df.attrs["meta"] = {"t_rut": 5, "dump_steps": 3, **them}
    assert do_sap(df) == pytest.approx((100.0 - buoc_cuoi) ** 2 / 96.0 ** 2 - 1)


def test_F5_tre_xa_that_khop_vu_tin_cay():
    d = pd.read_csv(THU_MUC_DO / "do_tre_xa_theo_vu.csv").set_index("vu")
    for vu, _, _, tre in tn.VU_THAT:
        assert tre == (round(d.toot_rut_h[vu]) if d.tin_cay[vu] else 1), vu


def test_F5_lich_that_chia_tre_xa():
    for v in DS:
        x = tn.lich_that(v["id"], 48)
        assert x["tre_xa"] == tn.vu_that(v["id"])[3]
        assert x["steps"] == x["t_0"] + x["tre_xa"] + 72


def test_F6_k_that_khop_file_do():
    d = pd.read_csv(THU_MUC_DO / "do_k_truoc_rut.csv")
    d = d[d.s_dinh > 1e-6]
    assert len(d) == 13
    assert {vu: k_dinh for vu, _, k_dinh, _ in tn.VU_THAT} == dict(zip(d.vu, d.k_dinh.round(4)))


def test_F6_k_that_chia_deu_30_kich_ban():
    for j, i in enumerate(np.random.default_rng(0).permutation(len(DS))):
        _, _, k_dinh, tre = tn.VU_THAT[j % len(tn.VU_THAT)]
        s = (1 / math.sqrt(k_dinh) - 1) / (0.75 if tre > 0 else 1.0)
        assert tn.k_that(DS[i]["id"]) == pytest.approx(1 / (1 + s) ** 2, rel=1e-12)


@pytest.mark.parametrize("kieu,r", [("that_13vu", 0.1)])
def test_F6_cfg_kieu_k_c_V_va_kho(kieu, r):
    tang = giu = 0
    for vu in DS:
        goc = cau_hinh_bien_the(vu, BT)
        k = tn.k_that(vu["id"])
        c = tn.cfg_kieu(vu, kieu, BT)
        assert c["k"] == k
        c_V = k * goc["fee"] * goc["n_farmers"] * goc["Q"] / goc["L_A"]
        assert c["c_V"] == pytest.approx(tn.c_V_voi_bot(dict(goc, k=k, c_V=c_V), r, 1), rel=1e-12)
        them = max(0.0, (1 / math.sqrt(k) - 1) - (1 / math.sqrt(goc["k"]) - 1)) * goc["L_A"] * (1 - 1.0001 ** -0.5)
        kho = c.get("attacker_inventory", goc["attacker_inventory"])
        assert kho == pytest.approx(goc["attacker_inventory"] + them, rel=1e-9)
        tang += k < goc["k"]
        giu += k >= goc["k"]
        assert tn.cfg_kieu(dict(vu, _m_LA=0.05), kieu, BT) == c
    assert tang and giu


def test_hieu_chinh_V_chay_duoc_o_moi_kich_ban_giu_tuong_ngan():
    """Tường đứng 5 hoặc 19 giờ (vụ thật): cửa sổ đo V lùi vào nửa thời gian giữ, không báo rỗng."""
    ngan = [v for v in DS if tn.lich_that(v["id"], 48)["t_0"] - 48 <= 24]
    assert len(ngan) == 4
    for vu in ngan:
        h = quet_gd2.ti_so_kich_ban(vu, BT, tn.cfg_kieu(vu, "that_13vu", BT))
        assert 0.5 < h < 10


def test_F6_k_goc_giu_nguyen():
    for vu in DS:
        goc = cau_hinh_bien_the(vu, BT)
        c = tn.cfg_kieu(vu, "that_k_goc", BT)
        assert "k" not in c and "attacker_inventory" not in c
        assert c["c_V"] == pytest.approx(tn.c_V_voi_bot(goc, 0.1, 1), rel=1e-12)


def test_F6_k_nho_nhat_van_sap():
    vu = min(DS, key=lambda v: tn.k_that(v["id"]))
    k = tn.k_that(vu["id"])
    cfg = cau_hinh_bien_the(vu, BT)
    cfg.update(tn.cfg_kieu(vu, "that_13vu", BT), victim_type="adaptive")
    assert cfg["k"] == k
    assert do_sap(run_frame(cfg, 0)) < -0.1


def test_F7_kieu_va_luoi():
    assert tuple(tn.M) == (0.01, 0.1, 0.25, 0.5, 1.0)
    assert tuple(tn.KIEU_MAC_DINH) == ("that", "that_giu_som", "that_bot1", "that_canh_tranh", "that_nen03", "that_tb")
    assert "nn10_lich" in tn.KIEU
    chung = {**tn.NN, "lich_that": True}
    assert tn.KIEU["that_13vu"] == {**chung, "lp_bot": "bot01", "k_that": True}
    assert tn.KIEU["that"] == {**tn.NN, "lp_bot": "bot01", "tuong_that": "duong"}
    assert tn.KIEU["that_giu_som"] == {**tn.NN, "lp_bot": "bot01", "tuong_that": "som"}
    assert tn.KIEU["that_bot1"] == {**tn.NN, "lp_bot": "bot1", "tuong_that": "duong"}
    assert tn.KIEU["that_k_goc"] == {**chung, "lp_bot": "bot01"}
    assert tn.KIEU["that_canh_tranh"] == {**tn.KIEU["that"], "victim_nhom": False}
    assert tn.NN["victim_nhom"] is True
    assert {"pwrd_cho1", "pwrd_cho1_15", "warn15"} <= set(tn.BP)


@pytest.mark.parametrize("vt", ["omniscient", "adaptive"])
def test_F9_arb_van_keo_gia_trong_luc_cho_xa(vt):
    """k = 0,8 (ví mỏng), trễ xả 3 bước: farmer đẩy giá khỏi tick ở bể đã mất tường, arbitrageur kéo về trước lượt nạn nhân."""
    c = cfg_na(k=0.8, c_V=cau_hinh_bien_the({"id": "NA", "k": 0.8}, "f001")["c_V"], victim_type=vt, arb_truoc_nn=True,
               victim_phan_ung=pu(1.0, trong_khoang=True))
    df = run_frame(c, 0)
    t_rut = df.attrs["meta"]["t_rut"]
    assert su_kien_sau(df) == [(t_rut + 1, "burn", "victim:0")]
    v = df[(df.role == "victim") & df.kind.isin(["mint", "burn"])]
    assert (np.where(v.kind == "mint", 1.0, -1.0) * v.liquidity.astype(float)).sum() == pytest.approx(0.0, abs=1e-6)

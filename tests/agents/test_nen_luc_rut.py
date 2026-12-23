"""Nền và khối lượng của 8 vụ thật đo ở lúc tường rút (ket_qua/that/phan_ung_lp/do_nen_luc_rut.py), và ba khóa simulator cần để
dùng chúng: vị thế nền có giờ rút và giờ nạp (phần tử thứ tư, thứ năm của bg_vi_the), khối lượng không nhạy thưởng (V_nen), trễ xả đi
cùng dòng giao dịch sau sập."""
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import scenarios.quet_vu_that as q
from agents.victim import l_v_sao
from metrics.tham_so_vu import ho_so_nen
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

DAY = Path(q.FILE_MANH).parent
_spec = importlib.util.spec_from_file_location("do_nen_luc_rut", DAY / "do_nen_luc_rut.py")
dn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dn)

GIO = 3600


def goc(**k):
    return dict(cau_hinh_bien_the({"id": "NEN", "k": 0.8}, "f001"), **k)


def vi_the(ds):
    return pd.DataFrame(ds, columns=["ts", "id", "d", "tickLower", "tickUpper"]).sort_values("ts", kind="stable")


@pytest.mark.parametrize("huong", [-1, 1])
def test_ho_so_nen_chia_min_giu_dung_vi_the_hai_tick(huong):
    """Vị thế hai tick gồm tick tường và tick kế bên phía xả: đúng L ở dải 1 tick đầu của hai phía, 0 ở mọi dải khác."""
    lo = 99 if huong < 0 else 100
    mep, L = np.array([lo, lo + 2], float), np.array([7.0, 0.0])
    xa, kia = ho_so_nen(mep, L, 100, huong, mep_dung=True, cac_mep=[0, 1, 2, 5, 30])
    assert xa == pytest.approx([7, 0, 0, 0]) and kia == pytest.approx([7, 0, 0, 0])


def test_nen_ngoai_tick_tuong_tach_phan_con_dung_va_phan_rut_cung_tuong():
    """Vị thế không phủ tick tường là nền tĩnh; vị thế phủ tick tường đi vào manh_nen nên không tính ở đây."""
    d = vi_the([(10, "tuong", 100, 50, 51), (12, "phu", 20, 49, 51), (13, "rut", 40, 48, 50), (14, "duoi", 2, 40, 50), (14, "tren", 3, 51, 53),
                (900, "rut", -40, 48, 50), (980, "muon", 6, 49, 50)])
    r = dn.nen_quanh_tuong(d, tl=50, huong=-1, t_do=800, t_oot=1000, L_tuong=100.0)
    xa, kia, rut_xa, rut_kia = (r[k] for k in ("nen_xa", "nen_kia", "rut_xa", "rut_kia"))
    assert r["mep"][:4] == [0, 1, 2, 3]
    assert kia[:4] == pytest.approx([0, 0.03, 0.03, 0]) and xa[:2] == pytest.approx([0.08, 0.02])
    assert rut_xa[:3] == pytest.approx([0.34, 0.40, 0]) and rut_kia == pytest.approx([0] * len(rut_kia))


@pytest.mark.parametrize("huong", [-1, 1])
def test_manh_nen_theo_gio_that(huong):
    """Vị thế phủ tick tường, trừ lô một tick ở đó: khoảng theo trục mô phỏng (tường [0, 1), giá sập đi xuống), giờ nạp và giờ rút tính từ lúc
    tường rút. Lô còn ở t_do mà rút trước khi giá rời tick thì rút từ giờ 0; lô còn tới lúc giá rời tick thì không có giờ rút."""
    t, T = 1000 * GIO, 100.0
    k = lambda lo, hi: (50 + lo, 50 + hi) if huong < 0 else (51 - hi, 51 - lo)
    d = vi_the([(0, "tuong", 100, 50, 51), (t - 30.5 * GIO, "o_lai", 20, *k(-1, 1)), (t - 90 * GIO, "ngan", 30, *k(0, 3)),
                (t - 80 * GIO, "ngan", -30, *k(0, 3)), (t - 20 * GIO, "cung_rut", 40, *k(-1, 1)), (t - 60, "cung_rut", -40, *k(-1, 1)),
                (t - 500 * GIO, "gia", 5, *k(-4, 6)), (t - 5 * GIO, "mot_gio", 9, *k(-1, 1)), (t - 4.5 * GIO, "mot_gio", -9, *k(-1, 1)),
                (t - 400 * GIO, "qua_som", 7, *k(-1, 1)), (t - 200 * GIO, "qua_som", -7, *k(-1, 1)), (t - 9 * GIO, "ngoai", 50, *k(-3, 0)),
                (t - 9 * GIO, "bui", 0.05, *k(-1, 1))])
    ra = dn.manh_nen(d, 50, huong, t, t - 1800, t + 3 * GIO, T, giu=100)
    x = {tuple(m[:4]): m[4] for m in ra}
    assert x == {(-1, 1, -31, None): 0.2, (0, 3, -90, -80): 0.3, (-1, 1, -20, 0): 0.4, (-4, 6, -500, None): 0.05}


def test_manh_nen_rut_trong_luc_cho_xa():
    t = 1000 * GIO
    d = vi_the([(t - 10 * GIO, "a", 20, 49, 51), (t + 30.2 * GIO, "a", -20, 49, 51), (t + 40 * GIO, "b", 10, 49, 51)])
    assert dn.manh_nen(d, 50, -1, t, t - 60, t + 87 * GIO, 100.0, giu=100) == [[-1, 1, -10, 30, 0.2], [-1, 1, 40, None, 0.1]]


@pytest.mark.parametrize("huong", [-1, 1])
def test_khoi_luong_tach_vi_cay_va_phan_khac(huong):
    """Ví cày: mua và bán khớp ≥ 90% trong 24 giờ, hoặc mua bán hai chiều mà lệch không quá một lệnh (cửa sổ 24 giờ cắt giữa một vòng). Chỉ cộng
    giao dịch ở tick tường. Đơn vị: khối lượng khứ hồi (quote / 2) trên L_tuong·√P, như farm_24h của tham_so_vu."""
    t = 100 * GIO
    ds = [(t - 5, "cay", 100, 50, 7), (t - 4, "cay", -95, -47.5, 7), (t - 3, "mua", 60, 30, 7), (t - 2, "mua", 40, 20, 8),
          (t - 9, "cat", 10, 5, 7), (t - 8, "cat", -10, -5, 7), (t - 7, "cat", 10, 5, 7),
          (t - 9, "lech", 10, 5, 7), (t - 8, "lech", 10, 5, 7), (t - 7, "lech", 10, 5, 7), (t - 6, "lech", -10, -5, 7),
          (t - 25 * GIO, "cu", 500, 1, 7), (t + 1, "sau", 500, 1, 7)]
    s = pd.DataFrame(ds, columns=["ts", "origin", "quote", "alpha", "tick"])
    s["amount1" if huong < 0 else "amount0"], s["amount0" if huong < 0 else "amount1"] = s.quote, -s.alpha
    r = dn.khoi_luong(s, tl=7, huong=huong, t=t, L_tuong=1e18)
    z = 1.0001 ** (7 / 2) if huong < 0 else 1.0001 ** (-8 / 2)
    assert r == {"farm_24h": pytest.approx(225 / 2 / z), "khac_24h": pytest.approx(100 / 2 / z), "mot_chieu_24h": pytest.approx(60 / 2 / z)}


def test_phan_gio_co_tuong():
    """Có tường khi các lô một tick ở tick tường còn từ 1/5 tường lúc rút. Vị thế rộng hơn không tính là tường."""
    t = 100 * GIO
    d = vi_the([(0, "a", 100, 50, 51), (t - 18 * GIO, "a", -85, 50, 51), (t - 6 * GIO, "a", 5, 50, 51), (0, "rong", 500, 49, 51)])
    assert dn.phan_gio_co_tuong(d, 50, t, 100.0) == pytest.approx(0.5, abs=0.002)
    assert dn.phan_gio_co_tuong(d, 50, t, 75.0) == pytest.approx(1.0)


def test_khoi_luong_nen_ngung_khi_vang_tuong():
    """Trên chuỗi 98,5% khối lượng ở tick tường của vụ 16 rơi vào 37% thời gian có tường."""
    from agents.base import ThiTruongCoDinh
    from agents.khoi_luong_nen import KhoiLuongNen
    from engine import Pool, sqrt_price_at_tick
    p = Pool(0.0001, sqrt_price_at_tick(0) * 1.00002)
    p.mint("bg:1", -10, 10, 19.0)
    a = KhoiLuongNen(1e-6, L_min=20.0)
    a.act(0, p, ThiTruongCoDinh(p.sqrt_price ** 2))
    assert not len(p.log.to_frame().query("kind == 'swap'"))
    p.mint("bg:1", -10, 10, 2.0)
    a.act(0, p, ThiTruongCoDinh(p.sqrt_price ** 2))
    assert len(p.log.to_frame().query("kind == 'swap'")) == 1


def test_file_nen_khop_so_do_tren_chuoi():
    """Thanh khoản khác ở tick tường so với tường, đo độc lập bằng script khác; file bỏ các lô dưới 1/1000
    tường. Vụ 7: 1,14 lúc rút. Vụ 8: 1,77 trong giờ cuối, rút cùng tường, còn
    0,027 lúc giá rời tick. Vụ 23: 0,04 lúc bắt đầu, 1,45 từ 26 giờ trước lúc rút."""
    d = json.loads((DAY / "nen_luc_rut.json").read_text(encoding="utf-8"))
    m = pd.read_csv(q.FILE_MANH).drop_duplicates("vu").set_index("vu").vu_id
    assert set(d) == {x["vu_id"] for x in q.vu_con_tuong()}

    def L(v, gio):
        return sum(x for *_, vao, ra, x in d[m[v]]["manh"] if vao <= gio and (ra is None or ra > gio))
    con = {v: sum(x for *_, ra, x in d[m[v]]["manh"] if ra is None) for v in (7, 8, 23)}
    assert L(7, -1) == pytest.approx(1.141, abs=0.01) and con[7] == pytest.approx(1.141, abs=0.01)
    assert L(8, -1) == pytest.approx(1.766, abs=0.03) and con[8] == pytest.approx(0.027, abs=0.006)
    assert L(23, -102) == pytest.approx(0.042, abs=0.005) and L(23, -51) == pytest.approx(0.631, abs=0.01) and L(23, -1) == pytest.approx(1.454, abs=0.01)
    assert L(8, -184) == pytest.approx(0.12, abs=0.01) and all(L(v, -1) < 0.01 for v in (4, 16, 20, 21))
    assert d[m[16]]["gio_co_tuong"] == pytest.approx(0.37, abs=0.01) and all(d[m[v]]["gio_co_tuong"] == 1 for v in (4, 7, 8, 20, 21, 22, 23))
    for r in d.values():
        assert len(r["mep"]) - 1 == len(r["nen_xa"]) == len(r["nen_kia"]) == len(r["rut_xa"]) == len(r["rut_kia"])
        assert r["nen_kia"][0] == r["rut_kia"][0] == 0 and r["farm_24h"] > 0 and 0 < r["mot_chieu_24h"] <= r["khac_24h"]


def test_vi_the_nen_co_gio_nap_va_gio_rut():
    c = goc(victim_type="adaptive")
    c.update(bg_vi_the=[[-3000, 3000, 5.0 * c["L_bg"]], [-1, 1, 0.7 * c["L_A"], c["t_0"]], [-1, 1, 0.2 * c["L_A"], 100, 60], [-2, 1, 0.1 * c["L_A"], None, 90],
                        [-2, 1, 0.1 * c["L_A"], None, -30]])
    df = run_frame(c, 0).reset_index(drop=True)
    lenh = df[df.kind.isin(["mint", "burn"]) & (df.role == "bg")]
    x = {o: [(k, int(t), pytest.approx(float(l) / c["L_A"])) for k, t, l in zip(g.kind, g.t, g.liquidity)] for o, g in lenh.groupby("owner")}
    assert x["bg:2"] == [("mint", 0, 0.7), ("burn", c["t_0"], 0.7)] and x["bg:3"] == [("mint", 60, 0.2), ("burn", 100, 0.2)]
    assert x["bg:4"] == [("mint", 90, 0.1)] and x["bg:5"] == [("mint", 0, 0.1)] and len(x["bg:1"]) == 1
    xa = df.index[(df.kind == "swap") & (df.owner == "attacker:0") & (df.amount0 > 0)]
    assert df.index[(df.kind == "burn") & (df.owner == "bg:2")][0] < xa[0]


def test_tuoi_that_cua_vi_the_nen():
    """Lô nạp trước lúc mô phỏng bắt đầu giữ tuổi thật (phần tử thứ năm âm); lô không ghi giờ nạp lấy bg_tuoi_dau."""
    from engine import Pool, sqrt_price_at_tick
    from scenarios.run import dung_nen
    p = Pool(0.0001, sqrt_price_at_tick(0) * 1.00001)
    nap, rut = dung_nen(p, dict(bg_vi_the=[[-9, 9, 1e6], [-1, 1, 1e6, 80, -30], [-1, 1, 1e6, None, 50]], bg_tuoi_dau=720), p.sqrt_price)
    tuoi = {st.pos.owner: st.t_mint for st in p._positions.values()}
    assert tuoi == {"bg:1": -720, "bg:2": -30}
    assert nap == {50: [("bg:3", -1, 1, 1e6, None)]} and list(rut) == [80] and len(rut[80]) == 1


def test_nen_o_dung_tick_tuong_khong_phai_tuong_hay_nan_nhan():
    """Dải nền [0, 1) trùng khoảng tường. Gộp nó vào tường thì t_m thành 0 và nền bị đếm là nạn nhân (thiệt hại vụ 23 gấp đôi)."""
    from metrics.phases import phases
    from metrics.pnl import ban_thang, identify_roles
    c = dict(cau_hinh_bien_the({"id": "NEN", "k": 0.2}, "f001"), victim_type="omniscient")
    c.update(bg_vi_the=[[-3000, 3000, 0.3 * c["L_bg"]], [0, 1, 0.5 * c["L_A"]]])
    df = run_frame(c, 0)
    ph = phases(df)
    assert ph["wall_tick_lower"] == 0 and ph["t_m"] == c["t_m"] and identify_roles(df, ph)["victims"] == {"victim:0"}
    assert ban_thang(df, ph, 1.0, bo_owner={"attacker:0", "victim:0"})["L_nen"] == pytest.approx(0.3 * c["L_bg"] + 0.5 * c["L_A"], rel=1e-9)


def test_farmer_khong_bo_cay_vi_lam_tron():
    """Engine số nguyên làm tròn lượng vào, lệnh dò cỡ 1e-9 lần trần hụt vài phần nghìn tỉ; đó không phải bể cạn."""
    from agents.farmer import Farmer
    from engine import sqrt_price_at_tick, tao_pool
    p = tao_pool("int_nhanh", 0.0001, sqrt_price_at_tick(0) * 1.0001 ** 0.25)
    p.mint("bg:1", -100, 100, 4e8)
    v = [Farmer("farmer:0", lambda x: 4e-4 * x, None, v_tran=x).ke_hoach(p, p.sqrt_price ** 2)[0] / x for x in np.geomspace(20, 2000, 60)]
    assert v == pytest.approx([1.0] * 60)


def test_khoi_luong_nen_du_muc_khong_ra_khoi_tick_va_khong_phu_thuoc_thuong():
    c = goc(victim_type="adaptive", arb_truoc_nn=True, bg_size=1e-6)
    c.update(V_nen=0.4 * c["n_farmers"] * c["Q"], buoc_con=20)
    kl = {}
    for ten, d in (("khong", None), ("tat", {"name": "cap", "ty_le": 0.0})):
        df = run_frame(dict(c, defense=d), 0)
        s = df[(df.kind == "swap") & (df.owner == "bg:khoi_luong")]
        dung = s[(s.t > c["t_m"]) & (s.t < c["t_0"])]
        kl[ten] = dung.amount1.sum() / (c["t_0"] - c["t_m"] - 1) * 24
        ngoai = df[df.kind == "step"].set_index("t").external_price
        assert (dung.sqrt_price_after ** 2 / dung.t.map(ngoai) < 1.0001 * (1 + 1e-9)).all()
        assert not len(df[(df.kind == "subsidy") & (df.owner == "bg:khoi_luong")])
    assert kl["khong"] == pytest.approx(c["V_nen"], rel=1e-6) and kl["tat"] == pytest.approx(c["V_nen"], rel=1e-6)


def test_toan_tri_tinh_ca_khoi_luong_nen():
    """Không biện pháp: mức nạp vẫn đúng k. Tắt thưởng: nạn nhân không về 0 mà theo Lemma 4 với phần khối lượng còn lại."""
    c = dict(cau_hinh_bien_the({"id": "NEN", "k": 0.3}, "f001"), victim_type="omniscient", bg_size=1e-6, buoc_con=20, arb_truoc_nn=True)
    c.update(V_nen=3 * c["n_farmers"] * c["Q"])

    def L_V(cfg):
        df = run_frame(cfg, 0)
        v = df[(df.role == "victim") & (df.t < cfg["t_0"]) & df.kind.isin(["mint", "burn"])]
        return float((v.liquidity * np.where(v.kind == "mint", 1, -1)).sum())
    kh = {k: x for k, x in c.items() if k != "V_nen"}
    assert L_V(c) == pytest.approx(L_V(kh), rel=1e-6)
    L_khac = c["L_A"] + c["L_bg"] * (1 + c.get("bg_tail", 0))
    tat = L_V(dict(c, defense={"name": "cap", "ty_le": 0.0}))
    assert tat == pytest.approx(l_v_sao(c["fee"], c["V_nen"], L_khac, c["c_V"] * 4), rel=0.02)


@pytest.mark.parametrize("bp", [{"name": "delay", "D": 168, "chiet_khau": 0.98}, {"name": "pwr"}])
def test_toan_tri_khi_farmer_nghi_van_con_khoi_luong_nen(bp):
    from agents.victim import VictimToanTri
    from defenses.pwr import PWR
    v = VictimToanTri("victim:0", V=10.0, c_V=1.0, V_nen=4.0, sigma_bien=2e-4, chiet_khau_thuong=0.1)
    be = type("B", (), {"fee": 1e-4})()
    assert v.uoc_V(0, be) == 4.0


def test_V_nen_khong_dung_cung_tran_lemma4():
    with pytest.raises(ValueError):
        run_frame(goc(V_nen=1.0, victim_tran_lemma4=True), 0)


@pytest.mark.parametrize("tre", [0, 5])
def test_dong_sau_sap_phat_lai_sau_lenh_xa(tre):
    c = goc(victim_type="adaptive", het_thanh_khoan="toi_gioi_han", gioi_han_gia=0.05, dong_sau_sap=[[0.8, 1e-4]], tre_xa=tre)
    df = run_frame(c, 0)
    xa = df[(df.kind == "swap") & (df.owner == "attacker:0") & (df.amount0 > 0)].t
    sau = df[(df.kind == "swap") & (df.owner == "bg:sau_sap")].t
    assert set(xa) <= set(range(c["t_0"] + tre, c["t_0"] + tre + c["dump_steps"])) and set(sau) == {c["t_0"] + tre + 1}


def test_tuong_that_dung_nen_do_luc_rut():
    d = json.loads((DAY / "nen_luc_rut.json").read_text(encoding="utf-8"))
    con = {x["vu_id"]: x for x in q.vu_con_tuong()}
    ds = q.danh_sach_vu(1.01, True, tham_so="swap", tuong_that=True)
    assert len(ds) == 8
    for c in ds:
        ma, L_A = c["id"][3:], c["L_A"]
        r, x, t_0 = d[ma], con[ma], c["t_0"]
        phu = [v for v in c["bg_vi_the"] if v[0] <= 0 < v[1]]
        assert sorted((v[0], v[1], v[4] - t_0, v[2] / L_A) for v in phu) == [pytest.approx(y) for y in sorted((a, b, vao, z) for a, b, vao, _, z in r["manh"])]
        assert {v[3] for v in phu} == {None if ra is None else t_0 + ra for *_, ra, _ in r["manh"]}
        assert {v[3] for v in c["bg_vi_the"] if len(v) == 4} <= {t_0}
        assert c["tre_xa"] == x["tre"] and c["steps"] == c["t_0"] + x["tre"] + 72
        assert 3 * c["Q"] / L_A == pytest.approx(r["farm_24h"], rel=1e-9) and c["farm_phu"] == 1
        nen = cau_hinh_bien_the(c, "f001")["bg_rate"] * 24 * c["bg_size"] * math.exp(0.125) / 2
        assert (c["V_nen"] + nen) / L_A == pytest.approx(r["khac_24h"], rel=1e-9) and c["V_nen"] >= 0
        assert (3 * c["Q"] + c["V_nen"]) / 24 / c["buoc_con"] <= 3 * q.SUC_CHUA_VONG * L_A * (1 + 1e-9)
        b0, lv = sum(z for *_, vao, ra, z in r["manh"] if vao < 0 and (ra is None or ra >= 0)), x["s"]
        assert c["k"] == pytest.approx((1 + b0) / (lv + 1 + b0) ** 2)
        g = q.cfg_chung(c, "int_nhanh", True, True, True, True)
        assert "bg_tre_hep" not in g and g["victim_phan_ung"] == {"p": 0.0, "d": 0, "dong_bang": True}


@pytest.mark.parametrize("so", [7, 8, 16, 22])
def test_luot_vu_that_khop_khoi_luong_nen_va_muc_nan_nhan(so):
    """Chạy thật vụ có lớp hai tick dày, vụ lớp đó rút cùng tường, vụ tường vắng 63% ngày cuối, vụ xả trễ 87 giờ: nhịp khối lượng trong
    các giờ có tường của ngày cuối khớp số đo."""
    vu = next(x["vu_id"] for x in q.vu_con_tuong() if x["vu"] == so)
    r = json.loads((DAY / "nen_luc_rut.json").read_text(encoding="utf-8"))[vu]
    c = next(v for v in q.danh_sach_vu(1.01, True, tham_so="swap", tuong_that=True) if v["id"] == f"VU_{vu}")
    cfg = dict(cau_hinh_bien_the(c, "f001"), **{k: v for k, v in q.cfg_chung(c, "int_nhanh", True, True, True, True).items() if k[0] != "_"},
               victim_type="omniscient")
    df = run_frame(cfg, 0).reset_index(drop=True)
    t0 = c["t_0"]
    ke = df[(df.owner == "attacker:0") & df.kind.isin(["mint", "burn"])]
    tuong = (ke.liquidity.astype(float) * np.where(ke.kind == "mint", 1, -1)).groupby(ke.t).sum().reindex(range(t0), fill_value=0.0).cumsum()
    gio = {t for t in range(t0 - 24, t0) if so != 16 or tuong[t - 1] >= c["L_A"] / 5}
    assert len(gio) == 24 or 6 <= len(gio) <= 14
    s = df[(df.kind == "swap") & df.t.isin(gio) & (df.amount1 > 0)]
    nhip = lambda x: x.amount1.sum() / c["L_A"] * 24 / len(gio)
    assert nhip(s[s.role == "farmer"]) == pytest.approx(r["farm_24h"], rel=0.05)
    assert nhip(s) == pytest.approx(r["farm_24h"] + r["khac_24h"], rel=0.05)
    i = df.index[(df.kind == "burn") & (df.owner == "attacker:0") & (df.t == t0)][0]
    v = df.iloc[:i]
    v = v[(v.role == "victim") & v.kind.isin(["mint", "burn"])]
    L_V = (v.liquidity.astype(float) * np.where(v.kind == "mint", 1, -1)).sum() / c["L_A"]
    assert L_V == pytest.approx(next(x["s"] for x in q.vu_con_tuong() if x["vu"] == so), rel=0.05)
    sau = df[(df.role == "victim") & df.kind.isin(["mint", "burn"]) & (df.t > t0)]
    assert not len(sau)


def test_coi_moi_vi_hai_chieu_la_cay():
    """Cận kia của phân loại ví: chỉ ví một chiều là không nhạy thưởng. Tổng khối lượng không đổi."""
    a, b = (q.danh_sach_vu(1.01, True, tham_so="swap", tuong_that=True, khac=k) for k in ("mac_dinh", "mot_chieu"))
    d = q.nen_luc_rut()
    moi = lambda c: 12 * cau_hinh_bien_the(c, "f001")["bg_rate"] * math.exp(0.125) * c["bg_size"]
    for x, y in zip(a, b):
        r = d[x["id"][3:]]
        assert 3 * x["Q"] + x["V_nen"] + moi(x) == pytest.approx(3 * y["Q"] + y["V_nen"] + moi(y), rel=1e-9)
        assert (y["V_nen"] + moi(y)) / y["L_A"] == pytest.approx(r["mot_chieu_24h"], rel=1e-9) and x["k"] == y["k"]
    with pytest.raises(ValueError):
        q.danh_sach_vu(1.01, True, tham_so="swap", tuong_that=True, khac="la")


@pytest.mark.parametrize("mot_gio", [False, True])
def test_thiet_hai_theo_lo(mot_gio):
    """Mỗi lô đã rút tính theo giá lúc rút, kể cả lô rút trong giờ tường rút nhưng trước lệnh xả; chỉ phần còn kẹt tính theo giá sau sập
    (ngay sau xả, hoặc trung bình một giờ từ lệnh sập như Lu). Tính lại bằng tay từng lô."""
    import scenarios.quet_tn_that as tn
    from metrics.phases import phases
    from metrics.pnl import gia_mot_gio
    c = goc(victim_type="omniscient")
    c.update(tuong_quay_vong=[[60, 80, 0.6], [100, 130, 0.5]])
    df = run_frame(c, 0)
    ph, t_rut = phases(df), df.attrs["meta"]["t_rut"]
    a = df[(df.role == "victim") & df.kind.isin(["mint", "burn"])]
    con = a[(a.kind == "mint") & ~a.position_id.isin(a[a.kind == "burn"].position_id)].iloc[-1]
    som = con.copy()
    som["kind"], som["t"], som["seq"], som["liquidity"] = "burn", t_rut, -1, con.liquidity / 2
    som["amount0"], som["amount1"] = -1.5 * con.amount0 / 2, -0.5 * con.amount1 / 2
    d = pd.concat([df, som.to_frame().T], ignore_index=True).sort_values(["t", "seq"]).reset_index(drop=True)
    d.attrs = df.attrs
    a = d[(d.role == "victim") & d.kind.isin(["mint", "burn"]) & (d.t <= ph["t_b"])]
    assert ph["breached"] and ((a.kind == "burn") & (a.t < t_rut)).any()
    p = gia_mot_gio(d, ph, ph["t_b"]) if mot_gio else tn.gia_sau_xa(d)
    z = float(d[d.kind == "step"].sort_values(["t", "seq"]).groupby("t").last().loc[ph["t_b"], "sqrt_price_after"])
    tong = 0.0
    for _, lo in a.groupby("position_id"):
        nap = lo[lo.kind == "mint"]
        L, x0, y0 = (float(nap[k].sum()) for k in ("liquidity", "amount0", "amount1"))
        for r in lo[lo.kind == "burn"].itertuples():
            f = float(r.liquidity) / L
            tong += f * y0 + float(r.amount1) + float(r.sqrt_price_after) ** 2 * (f * x0 + float(r.amount0))
            x0, y0, L = x0 * (1 - f), y0 * (1 - f), L - float(r.liquidity)
        if L > 1e-3:
            duoi, tren = (1.0001 ** (int(nap[k].iloc[0]) / 2) for k in ("tick_lower", "tick_upper"))
            zc = max(duoi, min(z, tren))
            tong += y0 - L * (zc - duoi) + p * (x0 - L * (1 / zc - 1 / tren))
    assert tong > 0
    assert tn.thiet_hai_theo_lo(d, mot_gio) == pytest.approx(tong, rel=1e-6)


def test_gia_sau_xa_khi_be_can():
    """Lệnh xả cuối chạy trong bể rỗng: không đổi được đồng nào nhưng vẫn đẩy giá tới giới hạn. Thiệt hại phải tính ở giá đó."""
    import scenarios.quet_tn_that as tn
    from metrics.phases import phases
    from metrics.pnl import victim_loss
    df = run_frame(goc(victim_type="omniscient"), 0)
    xa = df[(df.kind == "swap") & (df.owner == "attacker:0") & (df.amount0 > 0)].sort_values(["t", "seq"]).iloc[-1]
    rong = xa.copy()
    rong["amount0"], rong["amount1"], rong["sqrt_price_after"], rong["seq"] = 0.0, -0.0, 0.2 ** 0.5, xa.seq + 0.5
    d = pd.concat([df, rong.to_frame().T.astype(df.dtypes.to_dict(), errors="ignore")], ignore_index=True)
    d.attrs = df.attrs
    v = victim_loss(d, phases(d)).drop(index="TOTAL")
    can = float((v.y_dep - v.y_back + 0.2 * (v.x_dep - v.x_back)).clip(lower=0).sum())
    assert can > 0 and can != pytest.approx(tn.thiet_hai_sau_xa(df), rel=1e-3)
    assert tn.thiet_hai_sau_xa(d) == pytest.approx(can)
    assert tn.gia_sau_xa(d) == pytest.approx(0.2) and tn.gia_sau_xa(df) == pytest.approx(float(xa.sqrt_price_after) ** 2)

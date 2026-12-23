"""Đường tường thật (nạp, rút rồi nạp lại từng mảnh), k đo ngay trước lúc rút, và thiệt hại định giá sau khi xả xong."""
import importlib.util
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from metrics.phases import phases
from agents.attacker import Attacker
from engine import Pool
from metrics.pnl import victim_loss
from scenarios import quet_gd2
from scenarios import quet_tn_that as tn
from scenarios.batch import FILE_TO_HOP, cau_hinh_bien_the
from scenarios.hieu_chinh_V import _ti_so_mot_seed
from scenarios.quet_vu_that import tuong_theo_manh
from scenarios.run import run_frame

GOC = Path(__file__).resolve().parents[2]
DO = GOC / "ket_qua" / "that" / "phan_ung_lp"
DS = json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))
VU = {v["id"]: v for v in DS}
BT = "f001_sau045_that"
MANH = pd.read_csv(DO / "manh_tuong.csv")
CON_TUONG = [4, 7, 8, 16, 20, 21, 22, 23]


def mo_dun():
    s = importlib.util.spec_from_file_location("do_manh_tuong", DO / "do_manh_tuong.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def _ev(*ds):
    return pd.DataFrame(ds, columns=["ts", "id", "d"])


def test_rut_chi_tru_dung_vi_the_va_lo_tre_nhat_cua_no():
    ev = _ev((0, "1", 10), (5, "1", 4), (6, "2", 7), (8, "1", -6), (9, "2", -7), (10, "1", 1))
    assert sorted(mo_dun().cat_manh(ev), key=str) == sorted([
        ("1", 5, 8, 4), ("1", 0, 8, 2), ("2", 6, 9, 7), ("1", 0, None, 8), ("1", 10, None, 1)], key=str)


def test_doi_L_sau_moi_lan_thanh_buoc_nhay():
    """positionSnapshots ghi L sau mỗi lần đổi của từng vị thế; lần chỉ lấy phí không đổi L thì bỏ."""
    d = pd.DataFrame(dict(id=["1", "2", "1", "1", "2"], ts=[1, 2, 3, 4, 5], block=[1, 2, 3, 4, 5], tx=list("abcde"), owner=list("xyxxy"),
                          tickLower=0, tickUpper=1, L=["10", "5", "10", "4", "0"]))
    r = mo_dun().buoc_nhay(d)
    assert list(zip(r.ts, r.id, r.d)) == [(1, "1", 10), (2, "2", 5), (4, "1", -6), (5, "2", -5)]


def test_gom_bo_manh_nho_va_chuan_hoa_theo_phan_con_dung():
    gom = mo_dun().gom
    assert gom([(9, 0, 6.0), (9, 0, 2.0), (3, 0, 2.0), (5, 5, 50.0), (7, 2, 5.0), (6, 1, 0.01), (10, 8, 0.001)], 10) == [
        (10, 8, pytest.approx(1e-4)), (9, 0, pytest.approx(0.8)), (7, 2, pytest.approx(0.5)), (3, 0, pytest.approx(0.2))]


@pytest.mark.parametrize("ts,L,t_oot,mong", [
    ([0, 100, 200], [10, 9, 1], 300, 200),
    ([0, 100, 200, 250, 280], [10, 1, 8, 5, 0], 300, 280),
    ([0, 100, 200, 400, 500], [10, 1, 0, 9, 0], 300, 100),
    ([0, 100], [10, 6], 300, 300),
])
def test_moc_rut_la_lan_cuoi_xuong_duoi_mot_phan_nam_truoc_khi_gia_roi_tick(ts, L, t_oot, mong):
    """t_0 của Lu là lần rút đầu (đỉnh giảm 5%). Tường đứng tiếp hoặc nạp lại thì mốc rút là lần xuống dưới 1/5 cuối cùng;
    nạp lại sau khi giá đã rời tick không tính; chưa rút khi giá rời tick thì lấy lúc đó."""
    assert mo_dun().moc_rut(ts, L, 50, t_oot) == mong


def test_do_ngay_truoc_moc_rut():
    """Trạng thái lấy ở lúc tường dày nhất trong giờ cuối trước mốc rút: phần rút sau đó vẫn là tường, phần nạp sau đó thì không."""
    G = 3600
    ev = _ev((0, "T", 100), (2 * G, "v", 30), (9 * G + 1800, "T", -60), (9 * G + 2000, "U", 50), (10 * G, "T", -40), (10 * G, "U", -50))
    r = mo_dun().do_vu(ev, set(), t_m=0, t_0=9 * G + 1800, t_oot=13 * G)
    assert (r["gio_giu"], r["tre_xa"], r["s_rut"], r["L_tuong"]) == (10, 3, pytest.approx(0.3), pytest.approx(100))
    assert r["manh"] == [(10, 0, pytest.approx(1.0))]


def test_do_tuong_chi_dung_trong_gio_cuoi():
    G = 3600
    ev = _ev((0, "T", 20), (2 * G, "v", 50), (9 * G + 1200, "T", 80), (9 * G + 2400, "T", -95))
    r = mo_dun().do_vu(ev, {"T"}, t_m=0, t_0=9 * G + 2400, t_oot=9 * G + 2400)
    assert (r["s_rut"], r["L_tuong"]) == (pytest.approx(0.5), pytest.approx(100))
    assert r["manh"] == [(10, 0, pytest.approx(0.2)), (1, 0, pytest.approx(0.8))]


def test_nan_nhan_la_lo_con_dung_khi_gia_roi_tick():
    """Lô rút kịp không phải nạn nhân; lô của kẻ tấn công rút sau khi giá rời tick vẫn là tường."""
    G = 3600
    ev = _ev((0, "T", 100), (0, "K", 10), (G, "kip", 40), (G, "ket", 22), (8 * G, "kip", -40), (10 * G, "T", -100), (12 * G, "K", -10))
    r = mo_dun().do_vu(ev, {"T", "K"}, t_m=0, t_0=10 * G, t_oot=11 * G)
    assert (r["s_rut"], r["L_tuong"]) == (pytest.approx(0.2), pytest.approx(110))
    assert r["manh"] == [(10, 0, pytest.approx(1.0)), (9, 2, pytest.approx(40 / 110))]
    assert r["phan_tuong"] == pytest.approx(110 / 132)


def test_moc_t_b_lo_rut_truoc_khi_gia_thung_la_tuong():
    """Lu có hai mốc chốt nạn nhân: lúc giá rời tick (victims_oot) và lúc giá thủng (victims_tb). Lô rời đi giữa hai mốc chỉ là
    nạn nhân ở mốc đầu. Lệnh nạp sau khi giá rời tick không tính; lệnh rút đúng block t_b thì vẫn là nạn nhân."""
    G = 3600
    ev = _ev((0, "T", 100), (G, "som", 40), (G, "ket", 22), (10 * G, "T", -100), (11 * G + 40, "som", -40), (11 * G + 50, "moi", 500),
             (11 * G + 60, "ket", -22)).assign(block=[1, 2, 2, 10, 20, 21, 30])
    a = mo_dun().do_vu(ev, {"T"}, t_m=0, t_0=10 * G, t_oot=11 * G)
    assert (a["s_rut"], a["L_tuong"], a["tre_xa"]) == (pytest.approx(0.62), pytest.approx(100), 1)
    b = mo_dun().do_vu(ev, {"T"}, t_m=0, t_0=10 * G, t_oot=11 * G, block_b=30)
    assert (b["s_rut"], b["L_tuong"], b["tre_xa"]) == (pytest.approx(22 / 40), pytest.approx(40), 0)
    assert mo_dun().do_vu(ev, {"T"}, t_m=0, t_0=10 * G, t_oot=11 * G, block_b=20)["s_rut"] == pytest.approx(0.62)


def test_hai_file_do_tuong_khac_nhau_o_vu_co_nguoi_rut_giua_hai_moc():
    """Vụ 7 cũng có lô rời đi giữa hai mốc, nhưng nạp sau lúc tường rút nên không nằm trong s ở cả hai cách."""
    tb = pd.read_csv(DO / "manh_tuong_tb.csv")
    s, s_tb = MANH.groupby("vu").s_rut.first(), tb.groupby("vu").s_rut.first()
    assert [v for v in CON_TUONG if s_tb[v] < s[v]] == [16, 21, 22]
    assert s_tb[16] == pytest.approx(0.322, abs=0.01) and s_tb[22] > 0.98 * s[22]
    for v in (4, 7, 8, 20, 23):
        x, y = (d[d.vu == v].reset_index(drop=True) for d in (MANH, tb))
        pd.testing.assert_frame_equal(x, y)


def test_kieu_that_tb_cung_vu_chi_doi_so_do():
    doi = set()
    for vu in DS:
        x, y = tn.vu_con_tuong(vu["id"]), tn.vu_con_tuong(vu["id"], "_tb")
        assert x["vu"] == y["vu"] == tn.vu_goc(vu["id"], "that_tb")
        a, b = tn.cfg_kieu(vu, "that", BT), tn.cfg_kieu(vu, "that_tb", BT)
        assert set(a) == set(b) and "moc_nn" not in b
        assert b["k"] == pytest.approx(1 / (1 + y["s"] / (0.75 if y["tre"] else 1.0)) ** 2, rel=1e-12)
        assert {k: b[k] for k in ("wall_schedule", "tuong_quay_vong")} == tuong_theo_manh(y["manh"], y["giu"], 48)
        if a != b:
            doi.add(x["vu"])
    assert doi == {16, 21, 22}


def test_file_do_tuong():
    for vu, g in MANH.groupby("vu"):
        assert g[g.tuoi_rut == 0].ti_le.sum() == pytest.approx(1.0, abs=1e-9)
        assert (g.tuoi_nap > g.tuoi_rut).all() and g.tuoi_nap.max() <= g.gio_giu.iloc[0]


def duong_do(vu: int) -> dict:
    """L tường / L lúc rút ở mỗi giờ sau lần nạp đầu, tính thẳng từ file đo."""
    g = MANH[MANH.vu == vu]
    giu = int(g.gio_giu.iloc[0])
    return {giu - h: g.ti_le[(g.tuoi_nap >= h) & (g.tuoi_rut < h)].sum() for h in range(giu, 0, -1)}


def test_tuong_theo_manh():
    r = tuong_theo_manh([(9, 0, 0.8), (7, 2, 0.5), (3, 0, 0.2)], 10, 48)
    assert r == {"wall_schedule": [[49, 0.8], [55, 0.2]], "tuong_quay_vong": [[48, 49, 0.01], [51, 56, 0.5]]}
    r = tuong_theo_manh([(10, 8, 0.1), (10, 0, 0.6), (3, 0, 0.4)], 10, 0)
    assert r == {"wall_schedule": [[0, 0.6], [7, 0.4]], "tuong_quay_vong": [[0, 2, 0.1]]}


def test_chi_lay_vu_con_tuong_luc_rut_va_can_theo_muc_tro_cap():
    """Vụ 2: ngay trước lúc rút, tường dưới 1/5 thanh khoản ở tick. Vụ 6, 14, 15, 27 không ai kẹt. Vụ 26 không có tường.
    Mỗi mức σ gặp đủ 8 vụ, hai kịch bản dư của các mức rơi vào các vụ khác nhau, để ảnh hưởng của σ không lẫn với vụ."""
    dem = []
    for v in DS:
        x = tn.vu_con_tuong(v["id"])
        dem.append((x["vu"], v["sigma"]))
        g = MANH[MANH.vu == x["vu"]]
        assert x["s"] == g.s_rut.iloc[0] and x["giu"] == g.gio_giu.iloc[0] and x["tre"] == g.tre_xa.iloc[0]
        assert list(x["manh"]) == list(zip(g.tuoi_nap, g.tuoi_rut, g.ti_le))
    lan = {(vu, sg): dem.count((vu, sg)) for vu in CON_TUONG for sg in (0.005, 0.01, 0.02)}
    assert len(dem) == sum(lan.values()) == 30 and set(lan.values()) == {1, 2}
    assert {sum(lan[vu, sg] for sg in (0.005, 0.01, 0.02)) for vu in CON_TUONG} == {3, 4}
    with pytest.raises(ValueError):
        tn.vu_con_tuong("khong_co")


@pytest.mark.parametrize("kieu,som,r,nhom", [("that", False, 0.1, True), ("that_giu_som", True, 0.1, True),
                                             ("that_bot1", False, 1.0, True), ("that_canh_tranh", False, 0.1, False)])
def test_cfg_kieu_theo_duong_that(kieu, som, r, nhom):
    for vu in DS:
        x, goc = tn.vu_con_tuong(vu["id"]), cau_hinh_bien_the(vu, BT)
        c = tn.cfg_kieu(vu, kieu, BT)
        t_0 = 48 + x["giu"]
        assert (c["t_0"], c["tre_xa"], c["steps"]) == (t_0, x["tre"], t_0 + x["tre"] + 72)
        if som:
            assert c["wall_schedule"] == [[48, 0.6], [48 + max(1, round(0.2 * x["giu"])), 0.4]] and "tuong_quay_vong" not in c
        else:
            assert {k: c[k] for k in ("wall_schedule", "tuong_quay_vong")} == tuong_theo_manh(x["manh"], x["giu"], 48)
        s = x["s"] / (0.75 if x["tre"] else 1.0)
        assert c["k"] == pytest.approx(1 / (1 + s) ** 2, rel=1e-12)
        c_V = c["k"] * goc["fee"] * goc["n_farmers"] * goc["Q"] / goc["L_A"]
        assert c["c_V"] == pytest.approx(tn.c_V_voi_bot(dict(goc, k=c["k"], c_V=c_V), r, 1 if nhom else 10), rel=1e-12)
        assert c["victim_nhom"] is nhom and c["do_V_luc_rut"] is True


def test_kieu_nen_thap_chi_doi_co_lenh_nen():
    """Ngoài đời khối lượng nền bằng 0,6 tới 1,0 lần farm (trung vị), lưới chính cao hơn; kiểu này giảm cỡ lệnh nền còn 0,3."""
    for vu in DS[:3]:
        a, b = tn.cfg_kieu(vu, "that", BT), tn.cfg_kieu(vu, "that_nen03", BT)
        assert b.pop("bg_size") == pytest.approx(0.3 * cau_hinh_bien_the(vu, BT)["bg_size"], rel=1e-12)
        assert "bg_size" not in a and a == b


def test_kieu_mac_dinh_va_ban_13_vu():
    assert tuple(tn.KIEU_MAC_DINH) == ("that", "that_giu_som", "that_bot1", "that_canh_tranh", "that_nen03", "that_tb")
    for vu in DS:
        c = tn.cfg_kieu(vu, "that_13vu", BT)
        assert c["k"] == tn.k_that(vu["id"])
        assert {k: c[k] for k in ("wall_schedule", "t_0", "tre_xa", "steps")} == tn.lich_that(vu["id"], 48)


def L_theo_gio(df, vai: str, L_A: float) -> pd.Series:
    x = df[(df.role == vai) & df.kind.isin(["mint", "burn"])]
    return (np.where(x.kind == "mint", 1.0, -1.0) * x.liquidity.astype(float) / L_A * pd.Series(1.0, x.index)).groupby(x.t).sum()


@pytest.mark.parametrize("so", CON_TUONG)
def test_luot_chay_theo_dung_duong_tuong_va_muc_nan_nhan(so):
    """Lượt chạy thật: L tường mỗi giờ và tuổi các lô lúc rút đúng như file đo; tổng L nạn nhân toàn tri (từng seed) và thích
    nghi (trung vị ba seed) ngay trước lúc kẻ tấn công rút bằng s'·L_A; t_0 của phases là giờ rút thật, không phải lần rút của lô quay vòng."""
    ma = next(v["id"] for v in DS if tn.vu_con_tuong(v["id"])["vu"] == so)
    x, goc = tn.vu_con_tuong(ma), cau_hinh_bien_the(VU[ma], BT)
    goc.update(tn.cfg_kieu(VU[ma], "that", BT))
    h = quet_gd2.ti_so_kich_ban(VU[ma], BT, tn.cfg_kieu(VU[ma], "that", BT))
    muc = 1 / math.sqrt(goc["k"]) - 1
    do_duoc = []
    for loai, sd in (("omniscient", 0), ("adaptive", 0), ("adaptive", 1), ("adaptive", 2)):
        cfg = dict(goc, victim_type=loai, **({} if loai == "omniscient" else {"he_so_c_V_thich_nghi": h}))
        df = run_frame(cfg, sd).reset_index(drop=True)
        t_0 = 48 + x["giu"]
        assert df.attrs["meta"]["t_rut"] == t_0 == phases(df)["t_0"]
        L = L_theo_gio(df, "attacker", cfg["L_A"]).reindex(range(48, t_0), fill_value=0.0).cumsum()
        do = duong_do(so)
        moi = max(MANH[MANH.vu == so].tuoi_nap)
        assert {t - 48: v for t, v in L.items() if t >= t_0 - moi} == {g: pytest.approx(v, abs=1e-6) for g, v in do.items() if g >= x["giu"] - moi}
        i = df.index[(df.kind == "burn") & (df.owner == "attacker:0") & (df.t == t_0)][0]
        v = df.iloc[:i]
        v = v[(v.role == "victim") & v.kind.isin(["mint", "burn"])]
        do_duoc.append(float((np.where(v.kind == "mint", 1.0, -1.0) * v.liquidity.astype(float)).sum()) / cfg["L_A"])
    assert do_duoc[0] == pytest.approx(muc, rel=0.05)
    assert float(np.median(do_duoc[1:])) == pytest.approx(muc, rel=0.12)


def test_do_he_so_truoc_roi_cac_phan_cung_doc(monkeypatch, tmp_path):
    """--do_h đo mỗi (kịch bản, kiểu) một lần và ghi file; `chay` đọc lại, không đo nữa."""
    out = tmp_path / "a.csv"
    a, b = [next(v["id"] for v in DS if tn.vu_con_tuong(v["id"])["vu"] == vu) for vu in (21, 23)]
    monkeypatch.setattr(tn, "kich_ban", lambda: [VU[a], VU[b]])
    tn.main(["--kieu", "that", "--do_h", "2", "--out", str(out)])
    h = json.loads((tmp_path / "a_h.json").read_text(encoding="utf-8"))
    assert set(h) == {f"that|{a}", f"that|{b}"}
    assert h[f"that|{a}"] == quet_gd2.ti_so_kich_ban(VU[a], BT, tn.cfg_kieu(VU[a], "that", BT))
    monkeypatch.setattr(tn, "ti_so_kich_ban", lambda *a, **k: pytest.fail("đo lại"))
    tn.main(["--kieu", "that", "--bp", "khong", "--m", "0.1", "--seeds", "1", "--out", str(out)])
    d = pd.read_csv(out).set_index("scenario_id")
    assert d.he_so_c_V_thich_nghi.to_dict() == {k.split("|")[1]: pytest.approx(v) for k, v in h.items()}


def test_lo_tuoi_luc_rut_cua_tuong_quay_vong():
    be = Pool(fee=1e-4, sqrt_price=1.0001 ** 0.25)
    a = Attacker("attacker:0", L_A=100.0, t_m=0, kho_token0=0.0, c_A=0.0, t_0=6, dung_tuong=[(1, 0.7), (4, 0.3)],
                 quay_vong=[(0, 2, 0.5), (3, 5, 0.2)])
    tuoi = {}
    for t in range(6):
        be.t = t
        a.act(t, be, None)
        tuoi[t] = sorted((t - a._t_mint[p.id], round(p.liquidity, 6)) for p in be.positions("attacker:0"))
    assert tuoi == {0: [(0, 50.0)], 1: [(0, 70.0), (1, 50.0)], 2: [(1, 70.0)], 3: [(0, 20.0), (2, 70.0)],
                    4: [(0, 30.0), (1, 20.0), (3, 70.0)], 5: [(1, 30.0), (4, 70.0)]}
    be.t = 6
    a.act(6, be, None)
    assert a.t_rut == 6 and not be.positions("attacker:0") and len(a.tuong) == 2


def test_do_V_luc_rut_dung_cua_so_cua_nan_nhan():
    """Hệ số c_V đo bằng đúng cửa sổ 24 giờ mà nạn nhân thích nghi nhìn ở giờ kẻ tấn công rút."""
    ma = next(v["id"] for v in DS if tn.vu_con_tuong(v["id"])["vu"] == 7)
    cfg = cau_hinh_bien_the(VU[ma], BT)
    cfg.update(tn.cfg_kieu(VU[ma], "that", BT), victim_type="adaptive", he_so_c_V_thich_nghi=1.0, defense=None)
    df = run_frame(cfg, 0)
    t = df.attrs["meta"]["t_rut"]
    x = df[(df.kind == "swap") & (df.t >= t - 24) & (df.t < t)]
    V = (x.fee1 + x.fee0 * x.sqrt_price_after.astype(float) ** 2).sum() / cfg["fee"]
    assert _ti_so_mot_seed(cfg, 0) == pytest.approx(V / (cfg["n_farmers"] * cfg["Q"]), rel=1e-9)


@pytest.fixture(scope="module")
def luot():
    log, goc = [], quet_gd2.run_frame
    quet_gd2.run_frame = lambda c, s: (log.append(goc(c, s)), log[-1])[1]
    try:
        r = tn.mot_luot(VU["L27_00"], "that_13vu", 1.0, "khong", 0, BT, 1.0)
    finally:
        quet_gd2.run_frame = goc
    return r, log[-2]


def test_thiet_hai_sau_xa_dinh_gia_sau_lenh_xa_cuoi(luot):
    """Vị thế kẹt có toàn token0, nên đổi giá định giá thì thiệt hại đổi theo P0 − p."""
    r, df = luot
    x = df[(df.kind == "swap") & (df.owner == "attacker:0") & (df.amount0 > 0)]
    p = float(x.sort_values(["t", "seq"]).sqrt_price_after.iloc[-1]) ** 2
    v = victim_loss(df, phases(df)).drop(index="TOTAL")
    tay = sum(max(0.0, (a.y_dep - a.y_back) + p * (a.x_dep - a.x_back)) for a in v.itertuples())
    assert tay > 0
    assert r["loss_sau_xa"] == pytest.approx(tay, rel=1e-12)
    P0 = 1.0001 ** (df.attrs["meta"]["wall_tick"] + 0.5)
    assert r["loss_sau_xa"] == pytest.approx(r["victim_loss_full"] * (P0 - p) / (P0 - v.p_alpha.iloc[0]), rel=0.02)
    assert r["vu_goc"] == tn.vu_that("L27_00")[0]


def test_thiet_hai_sau_xa_trong_khi_khong_sap(monkeypatch, luot):
    monkeypatch.setattr(tn, "phases", lambda df: {"breached": False})
    assert math.isnan(tn.thiet_hai_sau_xa(luot[1]))


def test_vu_goc_theo_kieu():
    assert tn.vu_goc("L27_00", "that") == tn.vu_con_tuong("L27_00")["vu"]
    assert tn.vu_goc("L27_00", "that_giu_som") == tn.vu_con_tuong("L27_00")["vu"]
    assert tn.vu_goc("L27_00", "that_13vu") == tn.vu_that("L27_00")[0]
    assert math.isnan(tn.vu_goc("L27_00", "nn10"))


def doc():
    s = importlib.util.spec_from_file_location("doc_tn_that", GOC / "ket_qua" / "gd2" / "doc_tn_that.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def test_bo_doc_ktc_theo_vu():
    """6 kịch bản thuộc 2 vụ, trong mỗi vụ giống hệt nhau (cắt 0% và 100%): lấy mẫu theo vụ thì cận chạm 0 và 100."""
    t = pd.DataFrame([dict(scenario_id=f"s{i}", bp=b, vu_goc=i // 3, lt=(100.0 if b == "khong" or i < 3 else 0.0))
                      for i in range(6) for b in ("khong", "pwr")])
    c, lo, hi = doc().cat_theo_vu(t, "lt", np.random.default_rng(0))["pwr"]
    assert (c, lo, hi) == (pytest.approx(50), pytest.approx(0), pytest.approx(100))


def test_bo_doc_dung_loss_sau_xa(tmp_path, capsys):
    ds = [dict(scenario_id=f"s{i}", kieu_tn="that", m_LA=1.0, bp=b, seed=sd, dc_excess_chay=10.0, dc_farm_pnl=0.0,
               victim_loss_full=1.0, loss_sau_xa=(200.0 if b == "khong" else 50.0), vu_goc=i, lift_farm=1.0,
               gio_bot_bao_dong_truoc=0.0, pwr_giu_bot=0.0, vol_farmer=1.0)
          for i in range(4) for b in ("khong", "pwr") for sd in range(2)]
    f = tmp_path / "a.csv"
    pd.DataFrame(ds).to_csv(f, index=False)
    doc().main(str(f))
    ra = capsys.readouterr().out
    assert "thiệt hại 200" in ra
    assert next(d for d in ra.splitlines() if d.startswith("pwr")).split("|")[1].strip().startswith("75")


def test_bo_doc_tach_theo_gio_giu():
    t = pd.DataFrame([("a", "khong", 100.0), ("a", "pwr", 20.0), ("b", "khong", 300.0), ("b", "pwr", 100.0),
                      ("c", "khong", 50.0), ("c", "pwr", 40.0)], columns=["scenario_id", "bp", "lt"])
    gio = pd.Series({"a": 5, "b": 168, "c": 169})
    b = doc().cat_theo_gio_giu(t, "lt", gio)
    assert b.loc["pwr"].to_dict() == {"≤ 168": pytest.approx(70.0), "> 168": pytest.approx(20.0)}
    assert "khong" not in b.index


def test_bo_doc_hieu_hai_bien_phap():
    t = pd.DataFrame([(s, b, v, vu) for s, vu, *x in (("a", 1, 100.0, 40.0, 30.0), ("b", 2, 100.0, 60.0, 50.0))
                      for b, v in zip(("khong", "cap05", "pwr"), x)], columns=["scenario_id", "bp", "lt", "vu_goc"])
    v, lo, hi = doc().hieu_cat(t, "lt", "pwr", "cap05", np.random.default_rng(0))
    assert (v, lo, hi) == (pytest.approx(10.0), pytest.approx(10.0), pytest.approx(10.0))


def test_bo_doc_tach_theo_muc_tro_cap():
    t = pd.DataFrame([("a", "khong", 100.0), ("a", "pwr", 20.0), ("b", "khong", 300.0), ("b", "pwr", 100.0),
                      ("c", "khong", 50.0), ("c", "pwr", 40.0)], columns=["scenario_id", "bp", "lt"])
    b = doc().cat_theo_muc(t, "lt", pd.Series({"a": 2, "b": 2, "c": 8}))
    assert b.loc["pwr"].to_dict() == {2: pytest.approx(70.0), 8: pytest.approx(20.0)}

"""Tỉ lệ vốn LP nghe cảnh báo (`nghe_canh_bao`), ví to nhỏ (`victim_ti_trong`) và chi phí vốn cố định khi nuôi tường.

s là phần vốn nghe. Ví nghe nạp theo a·T(h), ví không nghe theo a·T(1); T là mục tiêu cả nhóm theo Lemma 4 hoặc đường cung."""
import csv
import json
import statistics
from types import SimpleNamespace

import pytest

from agents.nghe import phan_vi, von_nghe
from agents.victim import VictimToanTri, l_cung, l_v_sao
from scenarios import quet_gd2, quet_tn_that as tn
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

G, BT = "that_v2_2chieu_gx", "f001_sau045_that"
VU = {v["id"]: v for v in tn.kich_ban()}
VI = [0.5, 0.2, 0.1, 0.1, 0.05, 0.05, 0.0, 0.0, 0.0, 0.0]


def cfg_luot(s="L27_04", kieu=G, bp="khong", **them):
    d = tn.BANG[bp] if isinstance(bp, str) else bp
    return {**cau_hinh_bien_the(VU[s], BT), **tn.cfg_kieu(VU[s], kieu, BT), "defense": d if d and d.get("name") else None,
            "victim_type": "adaptive", **them}


def chay(sd=2, **kw):
    return run_frame(cfg_luot(**kw), sd)


def trung(a, b):
    return a.reset_index(drop=True).equals(b.reset_index(drop=True))


def vi_nap(df):
    x = df[(df.role == "victim") & (df.kind == "mint")]
    return set(x.owner)


@pytest.mark.parametrize("bp", ["pwrd", "tat_w40"])
def test_moi_vi_nghe_thi_trung_ban_khong_khai_bao(bp):
    assert trung(chay(bp=bp), chay(bp=bp, nghe_canh_bao={"p": 1.0}))


@pytest.mark.parametrize("bp,moc", [("tat_w40", "tat_thuong"), ("pwrd", "pwr"), ("warn40", "khong")])
def test_khong_vi_nao_nghe_thi_nhu_khong_co_canh_bao(bp, moc):
    a, b = chay(s="L27_05", bp=bp, nghe_canh_bao={"p": 0.0}), chay(s="L27_05", bp=moc)
    assert len(vi_nap(b)) > 0 and not trung(chay(s="L27_05", bp=bp), b)
    assert trung(a, b)


def test_khong_co_canh_bao_thi_ti_le_nghe_khong_lam_doi_gi():
    moc = chay(bp="tat_thuong")
    assert all(trung(moc, chay(bp="tat_thuong", nghe_canh_bao={"p": p})) for p in (0.0, 0.5, 0.8))


def test_canh_bao_rat_manh_thi_chi_vi_khong_nghe_con_nap():
    """Hệ số 10^6 làm mục tiêu Lemma 4 của ví nghe bằng 0, nên tập ví nạp cho biết đúng ví nào nghe."""
    cfg = cfg_luot(s="L27_05", bp={"name": "cap", "ty_le": 0.0, "canh_bao": 1e6}, nghe_canh_bao={"p": 0.5})
    df = run_frame(cfg, 2)
    khong_nghe = {f"victim:{k}" for k, (_, n) in enumerate(phan_vi(cfg, 2)) if not n}
    assert len(khong_nghe) == 5 and vi_nap(df) and vi_nap(df) <= khong_nghe
    assert df.attrs["meta"]["von_nghe"] == pytest.approx(0.5)


def test_co_pwrd_cung_chi_tac_dong_len_vi_nghe():
    bp = dict(tn.BANG["pwrd"], he_so=1e6)
    cfg = cfg_luot(s="L27_05", bp=bp, nghe_canh_bao={"p": 0.5})
    df = run_frame(cfg, 2)
    L = df[(df.role == "victim") & (df.kind == "mint")].groupby("owner").liquidity.sum()
    nghe = {f"victim:{k}" for k, (_, n) in enumerate(phan_vi(cfg, 2)) if n}
    assert L[[o for o in L.index if o not in nghe]].sum() > 10 * L[[o for o in L.index if o in nghe]].sum()


def test_vi_bang_nhau_nghe_dung_ti_le_va_long_nhau():
    bo = {}
    for p in (0.1, 0.5, 0.8, 1.0):
        x = phan_vi({"n_victims": 10, "scenario_id": "L27_05", "victim_nhom": True, "nghe_canh_bao": {"p": p}}, 3)
        assert [a for a, _ in x] == [None] * 10
        bo[p] = {k for k, (_, n) in enumerate(x) if n}
        assert len(bo[p]) == round(10 * p)
    assert bo[0.1] < bo[0.5] < bo[0.8] < bo[1.0]


@pytest.mark.parametrize("vi", [None, VI])
def test_cung_tap_vi_nghe_o_moi_bien_phap_co_tuong_va_kieu(vi):
    them = {"nghe_canh_bao": {"p": 0.5}, **({"victim_ti_trong": vi} if vi else {})}
    goc = phan_vi(cfg_luot(**them), 1)
    khac = [cfg_luot(bp="pwrd", **them), cfg_luot(kieu=G + "_e1_nenduoi", **them), cfg_luot(kieu=G + "_nuoi400", **them),
            dict(cfg_luot(**them), L_A=1.0)]
    assert all(phan_vi(c, 1) == goc for c in khac)
    assert any(phan_vi(cfg_luot(s=s, **them), 1) != goc for s in ("L27_05", "L27_06", "L27_07"))
    assert phan_vi(cfg_luot(**them), 2) != goc


def test_vi_to_nho_hai_seed_bu_nhau_o_mot_nua():
    for s in VU:
        P = [von_nghe({"n_victims": 10, "scenario_id": s, "victim_nhom": True, "nghe_canh_bao": {"p": 0.5}, "victim_ti_trong": VI}, sd) for sd in range(4)]
        assert P[0] + P[1] == pytest.approx(1, abs=1e-12) and P[2] + P[3] == pytest.approx(1, abs=1e-12)


def test_so_ngau_nhien_cua_bon_seed_lech_nhau_dung_mot_phan_tu():
    """Suy u của từng ví từ các mức p nó bắt đầu nghe: seed 1, 2, 3 lệch seed 0 đúng 1/2, 1/4, 3/4."""
    vi = [0.4, 0.2, 0.1, 0.08, 0.07, 0.05, 0.04, 0.03, 0.02, 0.01]

    def u(sd):
        lo = dict.fromkeys(vi, 0.0)
        for b in range(1, 11):
            for a in vi:
                p = lo[a] + 0.5 ** b
                if not dict(phan_vi({"n_victims": 10, "scenario_id": "L27_05", "victim_nhom": True, "nghe_canh_bao": {"p": p}, "victim_ti_trong": vi}, sd))[a]:
                    lo[a] = p
        return lo
    U = [u(sd) for sd in range(4)]
    for sd, lech in ((1, 0.5), (2, 0.25), (3, 0.75)):
        assert all(abs((U[sd][a] - U[0][a] - lech + 0.5) % 1 - 0.5) < 3e-3 for a in vi)


def test_vi_to_nho_khong_nap_theo_thu_tu_co():
    vt = [max(range(10), key=lambda k: x[k][0]) for x in (phan_vi({"n_victims": 10, "scenario_id": s, "victim_nhom": True, "victim_ti_trong": VI}, sd)
                                                         for s in VU for sd in range(4))]
    assert set(vt) == set(range(10)) and 0.03 < vt.count(0) / len(vt) < 0.2


def test_ti_trong_di_cung_vi_khi_hoan_vi():
    """u gắn với ví: cùng một ví (cùng tỉ trọng riêng) nghe hay không là như nhau ở mọi thứ tự vào của cùng seed."""
    vi = [0.4, 0.2, 0.1, 0.08, 0.07, 0.05, 0.04, 0.03, 0.02, 0.01]
    c = {"n_victims": 10, "scenario_id": "L27_05", "victim_nhom": True, "nghe_canh_bao": {"p": 0.5}, "victim_ti_trong": vi}
    a, b = dict(phan_vi(c, 0)), dict(phan_vi(c, 1))
    assert sorted(a) == sorted(vi) and all(a[x] != b[x] for x in vi)


def test_moi_vi_to_nho_co_so_ngau_nhien_rieng():
    """Không cặp ví nào luôn nghe hoặc luôn không nghe cùng nhau."""
    vi = [0.4, 0.2, 0.1, 0.08, 0.07, 0.05, 0.04, 0.03, 0.02, 0.01]
    nghe = [[dict(phan_vi({"n_victims": 10, "scenario_id": s, "victim_nhom": True, "nghe_canh_bao": {"p": 0.5}, "victim_ti_trong": vi}, sd))[a] for a in vi]
            for s in VU for sd in (0, 2)]
    assert all(len({x[i] == x[j] for x in nghe}) == 2 for i in range(10) for j in range(i))


def test_muc_tieu_nhom_chia_theo_ti_trong():
    be = SimpleNamespace(fee=1e-4)
    vs = [VictimToanTri(f"victim:{k}", V=3e7, c_V=7.0) for k in range(3)]
    T = vs[0].muc_tieu_L(be, 3e7, 40.0, 1.0, 1)
    for v, a in zip(vs, (0.7, 0.3, 0.0)):
        v.ti_trong = a
    assert [v.muc_tieu_L(be, 3e7, 40.0, 1.0, 3) for v in vs] == pytest.approx([0.7 * T, 0.3 * T, 0.0])
    vs[0].ti_trong = None
    assert vs[0].muc_tieu_L(be, 3e7, 40.0, 1.0, 3) == T / 3


def test_mot_vi_giu_het_von_thi_chi_vi_do_nap():
    cfg = cfg_luot(s="L27_05", victim_ti_trong=[1.0] + [0.0] * 9)
    lon = [f"victim:{k}" for k, (a, _) in enumerate(phan_vi(cfg, 2)) if a == 1.0]
    assert vi_nap(run_frame(cfg, 2)) == set(lon)


@pytest.mark.parametrize("p,bp,sd,m", [(None, "tat_w40", 2, 1.0), (0.5, "tat_w40", 2, 1.0), (0.5, "pwrd", 1, 0.01)])
def test_muoi_ti_trong_bang_nhau_nhu_khong_khai_bao(p, bp, sd, m):
    cfg = cfg_luot(bp=bp, **({} if p is None else {"nghe_canh_bao": {"p": p}}))
    cfg["L_A"] *= m
    assert trung(run_frame(cfg, sd), run_frame(dict(cfg, victim_ti_trong=[0.1] * 10), sd))


@pytest.mark.parametrize("kieu", [G, G + "_e1"])
@pytest.mark.parametrize("bp", ["tat_w40", "pwrd"])
def test_muc_tieu_tung_vi_dung_ti_trong_va_he_so(monkeypatch, kieu, bp):
    """Trong lượt chạy thật, mục tiêu của ví i là a_i lần nghiệm Lemma 4 hoặc đường cung, với chi phí vốn nhân 4 chỉ khi ví nghe và có cảnh báo."""
    ghi = []
    goc = VictimToanTri.muc_tieu_L

    def bat(self, pool, V, L_khac, he, n):
        x = goc(self, pool, V, L_khac, he, n)
        ghi.append((self.owner, pool.fee, V, L_khac, self.c_V, he, self.cung, x))
        return x
    monkeypatch.setattr(VictimToanTri, "muc_tieu_L", bat)
    cfg = cfg_luot(s="L27_05", kieu=kieu, bp=bp, nghe_canh_bao={"p": 0.5}, victim_ti_trong=VI)
    df = run_frame(cfg, 0)
    vi = {f"victim:{k}": x for k, x in enumerate(phan_vi(cfg, 0))}
    thay = set()
    for o, f, V, L_khac, c_V, he, cung, x in ghi:
        a, nghe = vi[o]
        nhan = he * c_V / cfg["c_V"]
        assert nhan == pytest.approx(1.0) if not nghe else nhan in (pytest.approx(1.0), pytest.approx(4.0))
        assert (cung is not None) == kieu.endswith("_e1")
        T = l_v_sao(f, V, L_khac, cfg["c_V"] * nhan) if cung is None else l_cung(f, V, L_khac, cfg["c_V"] * nhan, *cung)
        assert x == pytest.approx(a * T, rel=1e-12)
        thay.add((nghe, round(nhan)))
    assert {(True, 4), (False, 1)} <= thay and 0 < df.attrs["meta"]["von_nghe"] < 1


def test_thieu_ten_kich_ban_thi_bao_loi():
    """`cfg_kieu` không có scenario_id; tính lại tập ví nghe từ đó sẽ ra luồng ngẫu nhiên khác lượt chạy thật."""
    vu = VU["L27_19"]
    them = tn.cfg_kieu(vu, G + "_vi_nghe50", BT)
    with pytest.raises(ValueError, match="scenario_id"):
        von_nghe(them, 1)
    cfg = {**cau_hinh_bien_the(vu, BT), **them, "victim_type": "adaptive", "defense": tn.BANG["pwrd"]}
    assert von_nghe(cfg, 1) == run_frame(cfg, 1).attrs["meta"]["von_nghe"] == pytest.approx(1.01e-4, rel=0.01)


def test_dem_dung_so_nan_nhan_khi_tron_loai():
    cfg = dict(cau_hinh_bien_the(VU["L27_10"], BT), n_victims=1, victim_mix={"omniscient": 1, "adaptive": 1})
    assert trung(run_frame(dict(cfg, nghe_canh_bao={"p": 1.0}), 0), run_frame(cfg, 0))


@pytest.mark.parametrize("them,loi", [
    ({"nghe_canh_bao": {"p": 0.5, "la": 1}}, "nghe_canh_bao"), ({"nghe_canh_bao": 0.5}, "nghe_canh_bao"),
    ({"nghe_canh_bao": {"p": 1.2}}, "nghe_canh_bao"), ({"nghe_canh_bao": {"p": -0.1}}, "nghe_canh_bao"),
    ({"nghe_canh_bao": {"p": float("nan")}}, "nghe_canh_bao"), ({"nghe_canh_bao": {"p": True}}, "nghe_canh_bao"),
    ({"nghe_canh_bao": {"p": 0.55}}, "nguyên"),
    ({"nghe_canh_bao": {"p": 0.5}, "victim_nhom": False}, "victim_nhom"),
    ({"nghe_canh_bao": {"p": 0.5}, "c_V_von": 1e-8}, "c_V_von"),
    ({"victim_ti_trong": VI, "victim_nhom": False}, "victim_nhom"), ({"victim_ti_trong": VI, "c_V_von": 1e-8}, "c_V_von"),
    ({"victim_ti_trong": VI[:9]}, "victim_ti_trong"), ({"victim_ti_trong": [0.6] + VI[1:]}, "victim_ti_trong"),
    ({"victim_ti_trong": [1.1, -0.1] + [0.0] * 8}, "victim_ti_trong")])
def test_khai_bao_sai_thi_bao_loi(them, loi):
    with pytest.raises(ValueError, match=loi):
        run_frame(cfg_luot(**them), 0)


def test_vi_to_nho_chi_co_bon_seed():
    with pytest.raises(ValueError, match="seed"):
        phan_vi(cfg_luot(nghe_canh_bao={"p": 0.5}, victim_ti_trong=VI), 4)


def test_ti_trong_that_du_tam_vu():
    x = tn.ti_trong_vi()
    assert set(x) == {4, 7, 8, 16, 20, 21, 22, 23} == {int(tn.vu_goc(s, G)) for s in VU}
    assert all(len(a) == 10 and abs(sum(a) - 1) < 1e-9 and min(a) >= 0 for a in x.values())
    lon = {v: max(a) for v, a in x.items()}
    assert statistics.median(lon.values()) == pytest.approx(0.5316, abs=1e-3) and lon[21] > 0.999 and lon[22] == pytest.approx(0.34, abs=0.01)


NUOI = [f"{G}{a}{b}" for a in ("", "_e1") for b in ("", "_nentren", "_nenduoi")] + [f"that_bot1_v2_2chieu_gx{a}" for a in ("", "_e1")]


@pytest.mark.parametrize("goc", NUOI)
def test_nuoi_tuong_giu_chi_phi_von_cua_lich_that(goc):
    """Kẻ tấn công đổi lịch tường thì LP vẫn là LP cũ: hệ số chi phí vốn đo ở lịch thật."""
    vu = VU["L27_21"]
    assert tn.KIEU[goc + "_nuoi400"] == tn.KIEU[goc + "_gia400"]
    assert tn.cfg_do_h(vu, goc + "_nuoi400", BT) == tn.cfg_kieu(vu, goc, BT)
    assert tn.cfg_do_h(vu, goc + "_gia400", BT) == tn.cfg_kieu(vu, goc + "_gia400", BT) != tn.cfg_kieu(vu, goc, BT)


def test_luoi_va_lenh_do_h_deu_dung_chi_phi_von_lich_that(monkeypatch, tmp_path):
    goi, viec = [], {}
    monkeypatch.setattr(tn, "kich_ban", lambda: [VU["L27_21"]])
    monkeypatch.setattr(tn, "ti_so_kich_ban", lambda vu, bt, cfg: goi.append(cfg) or 1.5)
    monkeypatch.setattr(tn, "mot_luot", lambda vu, k, co, b, sd, bt, h: dict.fromkeys(tn.KHOA, h))
    monkeypatch.setattr(tn, "ghi_h", lambda out, v, n: viec.update(v))
    lenh = ["--kieu", G + "_nenduoi_tq1_nuoi400_nghe50", "--bp", "pwrd", "--m", "1.0", "--seeds", "1", "--out", str(tmp_path / "x.csv")]
    tn.main(lenh)
    tn.main([*lenh, "--do_h", "1"])
    moc = tn.cfg_kieu(VU["L27_21"], G + "_nenduoi", BT)
    assert goi == [moc] and [v[2] for v in viec.values()] == [moc]


@pytest.mark.parametrize("ten,goc,them", [
    ("_nghe80", "", {"nghe_canh_bao": {"p": 0.8}}), ("_e1_nentren_nghe50", "_e1_nentren", {"nghe_canh_bao": {"p": 0.5}}),
    ("_nuoi400_nghe50", "_gia400", {"nghe_canh_bao": {"p": 0.5}}), ("_tq1_24g_nghe50", "_tq1_24g", {"nghe_canh_bao": {"p": 0.5}}),
    ("_e1_tq1_nuoi400_nghe50", "_e1_gia400", {"nghe_canh_bao": {"p": 0.5}, "att_tu_quay": 1.0}),
    ("_nenduoi_tq1_24g_nuoi400", "_nenduoi_gia400", {"att_tu_quay": 1.0, "tu_quay_gio_cuoi": 24}),
    ("_e1_nentren_tq1_24g_nuoi400_nghe80", "_e1_nentren_gia400", {"nghe_canh_bao": {"p": 0.8}, "att_tu_quay": 1.0, "tu_quay_gio_cuoi": 24}),
    ("_nenduoi_tq1", "_nenduoi", {"att_tu_quay": 1.0})])
def test_kieu_ghep_dung_bang_cac_kieu_goc_cong_lai(ten, goc, them):
    vu = VU["L27_08"]
    assert tn.cfg_kieu(vu, G + ten, BT) == {**tn.cfg_kieu(vu, G + goc, BT), **them}


@pytest.mark.parametrize("ten,goc", [("_vi", ""), ("_e1_nuoi400_vi", "_e1_gia400")])
def test_kieu_vi_to_nho_lay_ti_trong_cua_vu(ten, goc):
    vu = VU["L27_08"]
    a, b = tn.cfg_kieu(vu, G + goc, BT), tn.cfg_kieu(vu, G + ten, BT)
    assert b.pop("victim_ti_trong") == tn.ti_trong_vi()[int(tn.vu_goc(vu["id"], G))] and a == b
    assert tn.cfg_do_h(vu, G + ten, BT) == tn.cfg_kieu(vu, G + ("_e1" if "_e1" in ten else ""), BT)


def test_moi_kieu_can_cho_luoi_deu_co_va_moc_chi_phi_von_la_kieu_cu():
    can = [f"{G}{a}{b}{c}" for a in ("", "_e1") for b in ("", "_nentren", "_nenduoi") for c in ("_nghe80", "_nghe50", "_nuoi400", "_nuoi400_nghe80", "_nuoi400_nghe50")]
    can += [f"{G}{a}{b}{q}{c}" for a in ("", "_e1") for b in ("", "_nentren", "_nenduoi") for q in ("_tq1", "_tq1_24g") for c in ("", "_nghe80", "_nghe50", "_nuoi400", "_nuoi400_nghe80", "_nuoi400_nghe50")]
    can += [f"{G}{a}{n}_vi{p}" for a in ("", "_e1") for n in ("", "_nuoi400") for p in ("", "_nghe50")]
    assert not [k for k in can if k not in tn.KIEU]
    goc = {G + a + b for a in ("", "_e1") for b in ("", "_nentren", "_nenduoi")} | {f"that_bot1_v2_2chieu_gx{a}" for a in ("", "_e1")}
    assert set(tn.KIEU_H.values()) == goc and not set(tn.KIEU_H) & goc


def test_goc_do_chi_phi_von_cua_tung_kieu():
    """Bỏ hậu tố nuôi tường, tự mua, nghe, ví to nhỏ; giữ mô hình LP và mức giao dịch không vì thưởng."""
    for k, goc in tn.KIEU_H.items():
        phan = [x for x in k.split("_") if x not in ("nuoi400", "nghe80", "nghe50", "vi", "tq1", "24g")]
        assert "_".join(phan) == goc


def test_he_so_100():
    assert tn.BANG["pwrd1000"] == dict(quet_gd2.BIEN_PHAP_TDSC["pwrd"], he_so=100.0) == quet_gd2.bien_phap_he_so([100])["pwrd1000"]
    assert "pwrd1000" not in tn.BP_MAC_DINH and tn.BP_MAC_DINH == tn.BP[:tn.BP.index("pwrd1000")] and tn.BP_MAC_DINH[-1] == "pwrd15"


def test_chay_qua_dong_lenh_ca_luot_doi_chung(monkeypatch, tmp_path):
    """Lượt đối chứng không có nạn nhân nên phải bỏ hai khóa mới; `pwrd1000` phải nằm cả trong BP lẫn BANG."""
    monkeypatch.setattr(tn, "kich_ban", lambda: [VU["L27_04"]])
    out, k = tmp_path / "x.csv", G + "_e1_vi_nghe50"
    out.with_name("x_h.json").write_text(json.dumps({f"{k}|L27_04": 2.1}), encoding="utf-8")
    tn.main(["--kieu", k, "--bp", "pwrd1000", "--m", "1.0", "--seeds", "1", "--out", str(out)])
    r = list(csv.DictReader(out.open(encoding="utf-8")))
    assert len(r) == 1 and r[0]["kieu_tn"] == k and float(r[0]["dc_excess_chay"]) == float(r[0]["dc_excess_chay"])

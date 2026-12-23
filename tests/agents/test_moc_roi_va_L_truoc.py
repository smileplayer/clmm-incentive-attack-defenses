"""E7 bản v2: mốc giá rời hẳn khỏi tick tường (lần rời kéo dài từ 10 phút) thay cho lần rời đầu của Lu, và thanh khoản thật của bể trong
48 giờ trước khi dựng tường. Hai bản đo cũ (manh_tuong.csv, nen_luc_rut.json) giữ nguyên, bản mới ở file đuôi _v2."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import scenarios.quet_vu_that as q
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

DAY = Path(q.FILE_MANH).parent
CON_TUONG = [4, 7, 8, 16, 20, 21, 22, 23]
GIU_NGUYEN, DOI = [4, 8, 16, 20, 23], [7, 21, 22]
KE_CA_KHAC = dict(tham_so="swap", tuong_that=True)


def mo_dun(ten):
    s = importlib.util.spec_from_file_location(ten, DAY / f"{ten}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def giay(s):
    return int(pd.Timestamp(s, tz="UTC").timestamp())


@pytest.mark.parametrize("huong", [-1, 1])
def test_moc_roi_bo_lan_nhich_ngan(huong):
    """Lần rời đầu 5 giây, lần sau 9 phút 59 giây, lần thứ ba 10 phút. Rời về phía ngược chiều sập không tính."""
    ts = [0, 100, 105, 200, 799, 900, 1500, 1600, 5000]
    tick = [7, 7 + huong, 7, 7 + huong, 7, 7 + 3 * huong, 7, 7 - huong, 7]
    roi = mo_dun("do_moc_roi").moc_roi
    assert roi(ts, tick, 7, huong, t_oot=100) == (900, 600)
    assert roi(ts, tick, 7, huong, t_oot=100, toi_thieu=599) == (200, 599)
    assert roi(ts, tick, 7, -huong, t_oot=100) == (1600, 3400)


def test_moc_roi_nhan_lan_dang_roi_luc_t_oot_va_bo_lan_da_xong_truoc_do():
    """t_oot của Lu làm tròn theo block nên có thể trễ hơn swap rời tick một giây (vụ 4). Lần rời dài đã xong trước t_oot thì không phải."""
    roi = mo_dun("do_moc_roi").moc_roi
    ts, tick = [0, 1000, 3000, 4000, 9000], [7, 8, 7, 8, 8]
    assert roi(ts, tick, 7, 1, t_oot=4001) == (4000, 5000)
    assert roi(ts, tick, 7, 1, t_oot=2000) == (1000, 2000)
    assert roi(ts[:3], tick[:3], 7, 1, t_oot=3001) is None


def test_file_moc_giu_t_oot_goc_o_cot_rieng():
    d = pd.read_csv(DAY / "moc_roi_gia.csv").set_index("vu")
    assert list(d.index) == CON_TUONG
    assert d.t_roi[7] == giay("2025-09-01 20:39:19") and d.t_roi[22] == giay("2025-09-03 23:45:14")
    assert d.t_oot_lu[7] == giay("2025-09-01 00:18:52") and d.t_oot_lu[22] == giay("2025-08-24 19:37:29")
    con = d.drop([7, 22])
    assert ((con.t_roi - con.t_oot_lu).between(-1, 120)).all() and (d.keo_dai >= 600).all()


def test_manh_tuong_v2_chi_doi_vu_co_so_do_doi():
    """Vụ 21: mốc chỉ trễ 3 giây nhưng một LP (2% tường) rút trong 3 giây đó nên phần nạn nhân đổi 17%."""
    cu, moi = pd.read_csv(DAY / "manh_tuong.csv"), pd.read_csv(DAY / "manh_tuong_v2.csv")
    assert sorted(moi.vu.unique()) == CON_TUONG
    for v in GIU_NGUYEN:
        x, y = (d[d.vu == v].reset_index(drop=True) for d in (cu, moi))
        pd.testing.assert_frame_equal(x, y[x.columns], check_exact=True)
    a, b = (d.drop_duplicates("vu").set_index("vu") for d in (cu, moi))
    assert (b.gio_giu[7], b.tre_xa[7]) == (334, 0) and b.t_rut[7] == giay("2025-09-01 20:37:57") and b.s_rut[7] == pytest.approx(0.1402, abs=2e-4)
    assert (b.gio_giu[22], b.tre_xa[22], b.t_rut[22]) == (1018, 331, a.t_rut[22]) and b.s_rut[22] == pytest.approx(1.0148, abs=5e-4)
    assert b.s_rut[21] == pytest.approx(0.1205, abs=2e-4) and (b.gio_giu[21], b.tre_xa[21], b.t_rut[21]) == (93, 0, a.t_rut[21])
    moc = pd.read_csv(DAY / "moc_roi_gia.csv").set_index("vu")
    assert (b.t_oot_lu == moc.t_oot_lu).all() and (b.t_roi == moc.t_roi).all()
    for _, g in moi.groupby("vu"):
        assert g[g.tuoi_rut == 0].ti_le.sum() == pytest.approx(1.0, abs=1e-9) and (g.tuoi_nap > g.tuoi_rut).all()


def test_nen_v2_chi_doi_vu_co_so_do_doi():
    cu, moi = (json.loads((DAY / f).read_text(encoding="utf-8")) for f in ("nen_luc_rut.json", "nen_luc_rut_v2.json"))
    vu = pd.read_csv(DAY / "manh_tuong_v2.csv").drop_duplicates("vu").set_index("vu").vu_id
    assert set(moi) == set(cu) == set(vu)
    assert all(moi[vu[v]] == cu[vu[v]] for v in GIU_NGUYEN) and all(moi[vu[v]] != cu[vu[v]] for v in DOI)
    assert moi[vu[7]]["farm_24h"] == pytest.approx(0.01345, abs=2e-5) and moi[vu[7]]["khac_24h"] == pytest.approx(0.00636, abs=2e-5)


def test_doi_qua_nguong():
    """Giữ số cũ khi mọi số đo lệch không quá 0,5%."""
    lech = mo_dun("do_manh_tuong").lech_lon_nhat
    a = dict(s_rut=1.0, L_tuong=100.0, gio_giu=10, tre_xa=0, manh=[(10, 0, 0.6), (3, 0, 0.4)])
    assert lech(a, a) == 0
    assert lech(a, dict(a, L_tuong=100.4)) == pytest.approx(0.004, rel=1e-2)
    assert lech(a, dict(a, tre_xa=1)) == float("inf") and lech(a, dict(a, gio_giu=11)) == float("inf")
    assert lech(a, dict(a, manh=[(10, 0, 0.6), (3, 1, 0.4)])) == pytest.approx(0.4)
    assert lech(a, dict(a, manh=[(10, 0, 0.603), (3, 0, 0.397)])) == pytest.approx(0.003)


def _ds(**k):
    return {v["id"]: v for v in q.danh_sach_vu(1.01, True, **KE_CA_KHAC, **k)}


def test_moc_ben_chi_doi_ba_vu():
    vu = pd.read_csv(DAY / "manh_tuong_v2.csv").drop_duplicates("vu").set_index("vu")
    cu, moi = _ds(), _ds(moc_ben=True)
    assert list(cu) == list(moi)
    for v in GIU_NGUYEN:
        assert moi[f"VU_{vu.vu_id[v]}"] == cu[f"VU_{vu.vu_id[v]}"]
    for v in DOI:
        c, r = moi[f"VU_{vu.vu_id[v]}"], vu.loc[v]
        assert (c["t_0"], c["tre_xa"], c["steps"]) == (48 + r.gio_giu, r.tre_xa, 48 + r.gio_giu + r.tre_xa + 72)
        assert c["k_that"] == pytest.approx(1 / (1 + (r.s_roi if r.tre_xa else r.s_rut)) ** 2, rel=1e-12)
        assert c["c_A_ty_le"] == cu[c["id"]]["c_A_ty_le"]
        L_A = pd.read_csv(q.GOC / "tham_so_vu_swap.csv").set_index("vu_id").L_A[r.vu_id]
        assert c["ti_L_A"] == pytest.approx(L_A / r.L_tuong, rel=1e-12)


def test_file_L_truoc_tuong():
    """L ở tick giá hiện tại trong 48 giờ trước t_m, chia tường lúc rút: trung vị khớp số đo lại độc lập từ swap ở phiên chính (kiem_L.py), và
    hai cách đo trong file khớp nhau ở từng giờ."""
    d = json.loads((DAY / "L_truoc_tuong.json").read_text(encoding="utf-8"))
    vu = pd.read_csv(DAY / "manh_tuong_v2.csv").drop_duplicates("vu").set_index("vu").vu_id
    assert set(d) == set(vu)
    for v, tu_swap in {4: 1.68, 7: 6.97, 8: 0.46, 16: 1.83, 20: 0.74, 21: 1.42, 22: 0.0, 23: 0.0}.items():
        r = d[vu[v]]
        assert len(r["vi_the"]) == len(r["swap"]) == len(r["tick"]) == 48 and min(r["vi_the"]) >= 0
        co = [x for x in r["swap"] if x is not None]
        assert np.median(r["vi_the"]) == pytest.approx(tu_swap, rel=0.2, abs=0.01)
        assert np.median(co) == pytest.approx(tu_swap, rel=0.05, abs=0.01)


def test_lop_truoc_tuong_lap_day_tung_gio_roi_het():
    """Tổng L phủ tick tường cuối mỗi giờ trước t_m bằng số đo; phần nền sẵn có trừ ra, dày hơn số đo thì giữ. Từ t_m không còn lớp nào."""
    vt = [[-500, -1, 9.0], [-3, 5, 1.0], [0, 2, 0.5, 3, None], [0, 1, 4.0, None, 6], [0, 1, 7.0, 4, 2]]
    do = [2.0, 1.2, 8.0, 0.0, 3.0]
    them = q.lop_truoc_tuong(vt, do, 5, L_A=10.0)

    def L(ds, t):
        return sum(x for lo, hi, x, *g in ds if lo <= 0 < hi and ((g + [None, None])[1] or 0) <= t and ((g + [None])[0] is None or g[0] > t))
    san_co = [L(vt, t) for t in range(9)]
    assert san_co == [1.5, 1.5, 8.5, 8.0, 1.0, 1.0, 5.0, 5.0, 5.0]
    assert [L(vt + them, t) for t in range(9)] == pytest.approx([max(10 * x, s) for x, s in zip(do, san_co)] + san_co[5:])
    assert all((lo, hi) == (0, 1) and ra <= 5 for lo, hi, _, ra, _ in them)


def test_nen_truoc_chi_them_lop_truoc_t_m():
    d = json.loads((DAY / "L_truoc_tuong.json").read_text(encoding="utf-8"))
    cu, moi = _ds(moc_ben=True), _ds(moc_ben=True, nen_truoc=True)
    for ma, c in moi.items():
        g, n = cu[ma], len(cu[ma]["bg_vi_the"])
        assert c["bg_vi_the"][:n] == g["bg_vi_the"] and {k: x for k, x in c.items() if k != "bg_vi_the"} == {k: x for k, x in g.items() if k != "bg_vi_the"}
        them = {v[4]: v[2] / c["L_A"] for v in c["bg_vi_the"][n:] if v[3] <= c["t_m"]}
        if max(d[ma[3:]]["vi_the"]) > 0.05:
            assert np.median([them.get(h, 0.0) for h in range(48)]) == pytest.approx(np.median(d[ma[3:]]["vi_the"]), rel=0.05)


@pytest.mark.parametrize("dau", [0.0, 2.0])
def test_dyncap_khong_bao_khi_be_da_day_truoc_tuong(dau):
    """Bể trống thì trần động báo ngay giờ dựng tường; bể trước đó dày gấp hai tường thì không báo lúc đó. Giá ngoài đứng yên như ở các vụ
    thật mô phỏng (vol_pre = 0), vì giá rời tick thì lớp một tick không còn ở tick hiện tại."""
    c = dict(cau_hinh_bien_the({"id": "DYN", "k": 0.6}, "f001"), victim_type="adaptive", vol_pre=0.0, defense={"name": "dyncap", "ty_le": 0.25})
    c["bg_vi_the"] = [[-3000, 3000, 0.01 * c["L_A"]]]
    c["bg_vi_the"] += q.lop_truoc_tuong(c["bg_vi_the"], [dau] * 48, c["t_m"], c["L_A"])
    df = run_frame(c, 0)
    L = df[df.kind == "step"].set_index("t").liquidity_active_after.astype(float) / c["L_A"]
    assert L.loc[0:47].tolist() == pytest.approx([max(dau, 0.01)] * 48, rel=1e-9)
    assert (df.attrs["meta"]["dyncap_t_bao_dau"] == c["t_m"]) == (dau == 0.0)


def test_ten_file_va_cot_ban_v2(monkeypatch, tmp_path):
    goc = dict(min_=True, tham_so="swap", c_V_gop=True, theo_lu=True, dong_sau=True, pwr=True, tuong_that=True)
    ten = q.ten_file(**goc)
    assert ten == "kich_ban_vu_min_swap_cVgop_lu_dong_pwr_tuong.csv"
    assert q.ten_file(**goc, moc_ben=True, nen_truoc=True) == ten.replace(".csv", "_v2.csv")
    assert q.ten_file(**goc, moc_ben=True) == ten.replace(".csv", "_ben.csv")
    assert q.ten_file(**goc, nen_truoc=True) == ten.replace(".csv", "_truoc.csv")
    assert q.ten_file(**goc, moc_ben=True, nen_truoc=True, hai_chieu=True) == ten.replace(".csv", "_v2_2chieu.csv")
    for k in ("moc_ben", "nen_truoc"):
        with pytest.raises(ValueError, match="tuong_that"):
            q.danh_sach_vu(1.01, True, tham_so="swap", **{k: True})


def test_khong_noi_tiep_file_khac_ban(monkeypatch, tmp_path):
    vu = [{"id": "A", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.5}]
    monkeypatch.setattr(q, "danh_sach_vu", lambda *a, **k: vu)
    bat = []

    def gia(v, bp, vt, sd, *a, cfg_them=None, cot_them=None, **k):
        bat.append(dict(cfg_them or {}))
        return {"scenario_id": v["id"], "bp": bp, "victim_type": vt, "seed": sd, "x": sd, **(cot_them or {})}
    monkeypatch.setattr(q, "dong_ket_qua", gia)
    import scenarios.quet_tn_that as tn
    monkeypatch.setattr(tn, "luot_kem_doi_chung", lambda *a, **k: (gia(*a, **k), None))
    co = dict(min_=True, tham_so="swap", tuong_that=True, bp=["khong"])
    for i, k in enumerate(("moc_ben", "nen_truoc", "hai_chieu")):
        out = tmp_path / f"{i}.csv"
        bat.clear()
        q.chay(1, out, **co, **{k: True})
        assert all(c.get("farmer_hai_chieu", False) is (k == "hai_chieu") for c in bat)
        cot = {"moc_ben": "moc_ben", "nen_truoc": "nen_truoc", "hai_chieu": "farmer_hai_chieu"}
        d = pd.read_csv(out)
        assert (d[cot[k]] == 1).all() and not {c for n, c in cot.items() if n != k} & set(d.columns)
        q.chay(2, out, **co, **{k: True})
        d = pd.read_csv(out)
        assert len(d) == 4 and not d.duplicated(["scenario_id", "bp", "victim_type", "seed"]).any() and sorted(d.seed.unique()) == [0, 1]
        with pytest.raises(ValueError, match=cot[k]):
            q.chay(1, out, **co)
        cu = tmp_path / f"cu{i}.csv"
        q.chay(1, cu, **co)
        with pytest.raises(ValueError, match=cot[k]):
            q.chay(1, cu, **co, **{k: True})


def test_gio_giu_cua_bang_doc_theo_ban_v2():
    from metrics.quy_mo_vu import tham_so_tuong_that
    ts = pd.read_csv(q.GOC / "tham_so_vu_swap.csv")
    a, b = (tham_so_tuong_that(ts, moc_ben=m).set_index("vu_id").gio_giu for m in (False, True))
    assert a["0x430d_58118"] == 312 and b["0x430d_58118"] == 334 and a["0x380a_26369"] == b["0x380a_26369"] == 302


@pytest.mark.parametrize("so", DOI)
def test_luot_v2_khop_muc_nan_nhan_va_gio_xa(so):
    x = next(v for v in q.vu_con_tuong("_v2") if v["vu"] == so)
    c = _ds(moc_ben=True, nen_truoc=True)[f"VU_{x['vu_id']}"]
    cfg = dict(cau_hinh_bien_the(c, "f001"), **{k: v for k, v in q.cfg_chung(c, "int_nhanh", True, True, True, True).items() if k[0] != "_"},
               victim_type="omniscient")
    df = run_frame(cfg, 0).reset_index(drop=True)
    L = df[df.kind == "step"].set_index("t").liquidity_active_after.astype(float) / c["L_A"]
    do = json.loads((DAY / "L_truoc_tuong.json").read_text(encoding="utf-8"))[x["vu_id"]]["vi_the"]
    assert (L.loc[0:47].to_numpy() >= np.array(do) - 1e-9).all() and np.median(L.loc[0:47]) == pytest.approx(np.median(do), abs=0.02)
    i = df.index[(df.kind == "burn") & (df.owner == "attacker:0") & (df.t == c["t_0"])][0]
    v = df.iloc[:i]
    v = v[(v.role == "victim") & v.kind.isin(["mint", "burn"])]
    assert (v.liquidity.astype(float) * np.where(v.kind == "mint", 1, -1)).sum() / c["L_A"] == pytest.approx(x["s"], rel=0.05)
    xa = df[(df.kind == "swap") & (df.owner == "attacker:0") & (df.amount0 > 0)].t
    assert set(xa) == {c["t_0"] + x["tre"]}

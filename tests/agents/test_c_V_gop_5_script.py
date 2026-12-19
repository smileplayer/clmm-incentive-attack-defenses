"""V12: cờ --c_V_gop cho năm script ngoài quet_gd2.

Luật chung: tắt cờ thì file ra như cũ, không thêm cột; bật cờ thì nạn nhân toàn tri giữ nguyên từng số, nạn nhân
thích nghi chạy với c_V nhân một tỉ số đo ở kịch bản gốc (không biện pháp), tỉ số không đổi theo biện pháp hay theo lựa
chọn của kẻ tấn công.
"""
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from scenarios import quet_gd2, quet_gd3, quet_nhieu_nan_nhan, quet_san_ngoai, quet_vu_that, tim_kiem_tan_cong
from scenarios.batch import cau_hinh, cau_hinh_bien_the, to_hop_rq1
from scenarios.hieu_chinh import LV_chia_LA
from scenarios.hieu_chinh_V import ti_so_V_gop
from scenarios.run import run_frame

GOC = Path(__file__).resolve().parents[2]
KHOA = "he_so_c_V_thich_nghi"
VU = {v["id"]: v for v in to_hop_rq1()}
V12 = VU["L27_12"]
AD, OM = "adaptive", "omniscient"
MODULE = {"gd3": quet_gd3, "san": quet_san_ngoai, "nhieu": quet_nhieu_nan_nhan, "vu_that": quet_vu_that,
          "tim": tim_kiem_tan_cong}


@pytest.fixture(autouse=True)
def moi_truong_goc(monkeypatch):
    monkeypatch.delenv("MP_BIEN_THE", raising=False)


def cap(chay, tmp, **kw):
    """Chạy cùng danh sách việc hai lần, tắt và bật cờ; trả (cũ, mới)."""
    ra = []
    for bat in (False, True):
        p = tmp / f"ra_{int(bat)}.csv"
        chay(p, **({"c_V_gop": True} if bat else {}), **kw)
        ra.append(pd.read_csv(p))
    cu, moi = ra
    assert KHOA not in cu.columns
    assert list(moi.columns.drop(KHOA)) == list(cu.columns) and len(cu) == len(moi)
    ct = "victim_type"
    a, b = (x[x[ct] == OM].reset_index(drop=True) for x in (cu, moi))
    assert len(a) and set(b[KHOA]) == {1.0}
    pd.testing.assert_frame_equal(a, b.drop(columns=KHOA))
    return cu[cu[ct] == AD].reset_index(drop=True), moi[moi[ct] == AD].reset_index(drop=True)


def test_gd3_mot_ti_so_cho_moi_phi_do_rong_va_lam(tmp_path, monkeypatch):
    monkeypatch.setattr(quet_gd3, "BIEN_THE_GD3", "f001")
    viec = [(V12, a, w0, vt, 0, None) for a, w0 in ((0.0, 0), (2.0, 50)) for vt in (OM, AD)]
    monkeypatch.setattr(quet_gd3, "danh_sach_viec", lambda *a, **k: viec)
    cu, moi = cap(lambda p, **k: quet_gd3.chay(1, p, **k), tmp_path)
    h = ti_so_V_gop(quet_gd3.cau_hinh_gd3(V12, 0.0, 0, AD))
    assert h > 1.5 and list(moi[KHOA]) == pytest.approx([h, h], rel=1e-9)
    for i, (a, w0) in enumerate(((0.0, 0), (2.0, 50))):
        can = run_frame({**quet_gd3.cau_hinh_gd3(V12, a, w0, AD), KHOA: h}, 0)
        assert moi.LV_chia_LA[i] == pytest.approx(LV_chia_LA(can), rel=1e-9)
    assert (moi.LV_chia_LA < cu.LV_chia_LA).all()


def test_gd3_w_A_va_rui_ro_dung_chung_ti_so(tmp_path, monkeypatch):
    """Tường nới rộng hay nạn nhân sợ rủi ro không đổi chi phí vốn của nạn nhân."""
    monkeypatch.setattr(quet_gd3, "BIEN_THE_GD3", "f001")
    h = ti_so_V_gop(quet_gd3.cau_hinh_gd3(V12, 0.0, 0, AD))
    for ten, co, viec in (("wa", {"w_A": True}, [(V12, 2.0, 50, AD, 0, w) for w in (1, 50)]),
                          ("rr", {"rui_ro": True}, [(V12, 2.0, 50, AD, 0, None, 1.0)])):
        monkeypatch.setattr(quet_gd3, "danh_sach_viec", lambda *a, viec=viec, **k: viec)
        quet_gd3.chay(1, tmp_path / f"{ten}.csv", c_V_gop=True, **co)
        d = pd.read_csv(tmp_path / f"{ten}.csv")
        assert list(d[KHOA]) == pytest.approx([h] * len(viec), rel=1e-9)


def test_san_ti_so_theo_moi_truong_khong_theo_bien_phap(tmp_path, monkeypatch):
    for k, v in {"to_hop_rq1": lambda: [V12], "DO_SAU": [None, 1e4], "BG_NHAN": [1.0, 0.1],
                 "BP": ["khong", "cap05"]}.items():
        monkeypatch.setattr(quet_san_ngoai, k, v)
    cu, moi = cap(lambda p, **k: quet_san_ngoai.chay(1, p, **k), tmp_path)
    khoa = ["do_sau", "bg_nhan"]
    assert len(moi) == 8 and (moi.groupby(khoa)[KHOA].nunique() == 1).all()
    for (sau, bg), g in moi.groupby(khoa):
        c = cau_hinh(V12)
        c["bg_size"] *= bg
        if sau != "ghim":
            c["san_ngoai"] = {"do_sau": float(sau), "vol_prep": 0.0}
        h = ti_so_V_gop(c)
        assert g[KHOA].iloc[0] == pytest.approx(h, rel=1e-9)
        can = LV_chia_LA(run_frame({**c, "victim_type": AD, "defense": None, KHOA: h}, 0))
        assert g[g.bp == "khong"].LV_chia_LA.iloc[0] == pytest.approx(can, rel=1e-9)
    assert moi[KHOA].nunique() == 4


def test_san_khong_co_thi_khong_noi_tiep_file_co_co(tmp_path, monkeypatch):
    for k, v in {"to_hop_rq1": lambda: [V12], "DO_SAU": [None], "BG_NHAN": [1.0], "BP": ["khong"]}.items():
        monkeypatch.setattr(quet_san_ngoai, k, v)
    p = tmp_path / "x.csv"
    quet_san_ngoai.chay(1, p, c_V_gop=True)
    truoc = p.read_bytes()
    quet_san_ngoai.chay(1, p, c_V_gop=True)
    assert p.read_bytes() == truoc
    with pytest.raises(ValueError, match="c_V_gop"):
        quet_san_ngoai.chay(2, p)
    assert p.read_bytes() == truoc


def test_nhieu_nn_mot_ti_so_cho_moi_n_va_bien_phap(tmp_path, monkeypatch):
    viec = [(V12, n, bp, vt, 0) for n in (1, 4) for bp in ("khong", "cap05") for vt in (OM, AD)]
    monkeypatch.setattr(quet_nhieu_nan_nhan, "danh_sach_viec", lambda *a, **k: viec)
    cu, moi = cap(lambda p, **k: quet_nhieu_nan_nhan.chay(1, p, **k), tmp_path)
    h = ti_so_V_gop(cau_hinh(V12))
    assert list(moi[KHOA]) == pytest.approx([h] * 4, rel=1e-9)
    x = moi[(moi.n_victims_cfg == 4) & (moi.bp == "khong")].iloc[0]
    can = run_frame({**cau_hinh(V12), "victim_type": AD, "defense": None, "n_victims": 4,
                     "victim_delay": quet_nhieu_nan_nhan.do_tre_vao(4), KHOA: h}, 0)
    assert x.LV_chia_LA == pytest.approx(LV_chia_LA(can), rel=1e-9)


def test_vu_that_ti_so_tung_vu(tmp_path, monkeypatch):
    ds = quet_vu_that.danh_sach_vu(0.99)
    vu = next(v for v in ds if v["id"].endswith("58118"))
    monkeypatch.setattr(quet_vu_that, "danh_sach_vu", lambda *a, **k: [vu])
    monkeypatch.setattr(quet_vu_that, "BP_VU", {k: quet_vu_that.BP_VU[k] for k in ("khong", "cap05")})
    cu, moi = cap(lambda p, **k: quet_vu_that.chay(1, p, **k), tmp_path)
    h = ti_so_V_gop(dict(cau_hinh_bien_the(vu, "f001"), engine="int_nhanh"))
    assert h > 1.5 and list(moi[KHOA]) == pytest.approx([h, h], rel=1e-9)
    can = run_frame(dict(cau_hinh_bien_the(vu, "f001"), engine="int_nhanh", victim_type=AD, defense=None, **{KHOA: h}), 0)
    assert moi[moi.bp == "khong"].LV_chia_LA.iloc[0] == pytest.approx(LV_chia_LA(can), rel=1e-9)


def test_tim_kiem_chi_phi_von_khong_theo_theta(tmp_path, monkeypatch):
    """Kẻ tấn công đổi θ (cỡ tường, t_0…) không được làm đổi chi phí vốn của nạn nhân: tỉ số đo ở θ gốc, dùng cho cả lúc
    tìm lẫn lúc kiểm."""
    da_chay = []
    goc = tim_kiem_tan_cong.run_frame
    monkeypatch.setattr(tim_kiem_tan_cong, "run_frame",
                        lambda cfg, seed: da_chay.append((cfg["victim_type"], cfg.get(KHOA, 1.0), cfg["L_A"])) or goc(cfg, seed))

    def chay(p, **k):
        tm = p.with_suffix("")
        tim_kiem_tan_cong.chay(3, tm, "", None, ["cap05"], None, [0], [10], ds_vu=[V12], **k)
        pd.read_csv(tm / "kiem.csv").to_csv(p, index=False)
    cu, moi = cap(chay, tmp_path)
    h = ti_so_V_gop(cau_hinh(V12))
    assert set(moi.kieu) == {"goc", "tim"} and list(moi[KHOA]) == pytest.approx([h, h], rel=1e-9)
    tn = [(x, L) for vt, x, L in da_chay if vt == AD]
    assert sorted({x for x, _ in tn}) == pytest.approx([1.0, h], rel=1e-9) and len({L for x, L in tn if x != 1.0}) > 1
    assert {x for vt, x, _ in da_chay if vt == OM} == {1.0}
    can = LV_chia_LA(run_frame({**tim_kiem_tan_cong.cau_hinh_luot(V12, "cap05", AD, tim_kiem_tan_cong.THETA_GOC), KHOA: h}, 10))
    assert moi[moi.kieu == "goc"].LV_chia_LA.iloc[0] == pytest.approx(can, rel=1e-9)


@pytest.mark.parametrize("mo_dun, co, ten", [
    ("quet_gd3", ["--seeds", "0", "--bien_the", "f001"], "ket_qua/gd3/tomtat_f001"),
    ("quet_gd3", ["--seeds", "0", "--w_A"], "ket_qua/gd3/tomtat_wA"),
    ("quet_nhieu_nan_nhan", ["--seeds", "0"], "ket_qua/gd2/tomtat_nhieu_nn"),
    ("quet_vu_that", ["--seeds", "0", "--min", "--tham_so", "swap"], "ket_qua/that/kich_ban_vu_min_swap"),
    ("tim_kiem_tan_cong", ["--vu", "KHONG_CO"], "ket_qua/gd2/tim_kiem/kiem"),
    ("quet_san_ngoai", ["--tom_tat"], "ket_qua/gd2/tomtat_san"),
])
def test_ten_file_mac_dinh_them_duoi_cVgop(mo_dun, co, ten, tmp_path):
    """Chạy ở thư mục tạm, 0 lượt: bật cờ thì ghi file đuôi _cVgop, tắt cờ thì tên cũ."""
    (tmp_path / "ket_qua" / "that").mkdir(parents=True)
    for f in (GOC / "ket_qua" / "that").glob("tham_so_vu*"):
        (tmp_path / "ket_qua" / "that" / f.name).write_bytes(f.read_bytes())
    if mo_dun == "quet_san_ngoai":
        dong = {"do_sau": "ghim", "bg_nhan": 1.0, "victim_type": AD, "vu": "x", "seed": 0, "ty_trong_tuong": 1,
                "vol_farmer": 1, "LV_chia_LA": 1, "loi_tang_them": 5, "do_sap": 0}
        (tmp_path / "ket_qua" / "gd2").mkdir()
        for d in ("", "_cVgop"):
            pd.DataFrame([{**dong, "bp": b} for b in ("khong", "cap05")]).to_csv(tmp_path / f"{ten}{d}.csv", index=False)
    mt = {**os.environ, "PYTHONPATH": str(GOC), "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    for them, duoi in (([], ""), (["--c_V_gop"], "_cVgop")):
        p = subprocess.run([sys.executable, "-W", "ignore", "-m", f"scenarios.{mo_dun}", *co, *them], cwd=tmp_path,
                           env=mt, capture_output=True, text=True, encoding="utf-8", timeout=120)
        assert p.returncode == 0, p.stderr[-1500:]
        assert f"{ten}{duoi}.csv" in p.stdout.replace("\\", "/"), p.stdout[-600:]


@pytest.mark.parametrize("ten", ["gd3", "nhieu", "vu_that"])
def test_khong_noi_tiep_hai_cach_dat(ten, tmp_path, monkeypatch):
    m = MODULE[ten]
    cot = ["scenario_id", "alpha", "w0", "n_victims_cfg", "bp", "victim_type", "seed"]
    if ten == "vu_that":
        monkeypatch.setattr(m, "danh_sach_vu", lambda *a, **k: [])
    for co_cot, bat in ((True, False), (False, True)):
        p = tmp_path / f"{ten}{co_cot}.csv"
        pd.DataFrame([{c: 0 for c in cot + [KHOA] * co_cot}]).to_csv(p, index=False)
        with pytest.raises(ValueError, match="c_V_gop"):
            m.chay(0, p, c_V_gop=bat)


def test_khong_noi_tiep_tim_kiem(tmp_path):
    pd.DataFrame([{c: 0 for c in tim_kiem_tan_cong.KHOA_KIEM}]).to_csv(tmp_path / "kiem.csv", index=False)
    with pytest.raises(ValueError, match="c_V_gop"):
        tim_kiem_tan_cong.chay(3, tmp_path, ds_vu=[], c_V_gop=True)


def test_tim_kiem_bang_tom_tat_khong_tron_hai_cach_dat(tmp_path):
    """tom_tat gom mọi file kiem*.csv trong thư mục: file _cVgop phải tách riêng, không để drop_duplicates nuốt lặng."""
    for duoi, loi in (("", 10.0), ("_a", 10.0), ("_a_cVgop", 2.0)):
        k = [{"scenario_id": "x" + duoi[:2], "bp": bp, "victim_type": AD, "kieu": kieu, "seed": 10,
              "dc_excess": loi * (1 if bp == "khong" else 0.5), "dc_farm_pnl": 0.0} for bp in ("khong", "cap05")
             for kieu in ("goc", "tim")]
        t = [{"scenario_id": "x" + duoi[:2], "bp": bp, "victim_type": AD, "obj_tot": 1, "obj_goc": 1,
              **tim_kiem_tan_cong.THETA_GOC} for bp in ("khong", "cap05")]
        pd.DataFrame(k).to_csv(tmp_path / f"kiem{duoi}.csv", index=False)
        pd.DataFrame(t).to_csv(tmp_path / f"tham_so{duoi}.csv", index=False)
    cu, moi = tim_kiem_tan_cong.tom_tat(tmp_path), tim_kiem_tan_cong.tom_tat(tmp_path, c_V_gop=True)
    assert list(cu.n_cap) == [2, 2] and list(cu.goc_tv) == [10.0, 5.0]
    assert list(moi.n_cap) == [1, 1] and list(moi.goc_tv) == [2.0, 1.0]


def test_vu_that_chan_ca_file_phan(tmp_path, monkeypatch):
    """--chia ghi <out>_phan<i>.csv: file phần đo khác cách đặt cũng phải bị chặn."""
    monkeypatch.setattr(quet_vu_that, "danh_sach_vu", lambda *a, **k: [])
    out = tmp_path / "x.csv"
    pd.DataFrame([{c: 0 for c in quet_vu_that.KHOA}]).to_csv(quet_vu_that.file_phan(out, 0), index=False)
    with pytest.raises(ValueError, match="c_V_gop"):
        quet_vu_that.chay(0, out, phan=(0, 2), c_V_gop=True)


def test_luoi_F_mot_ti_so_cho_moi_do_day_tuong(tmp_path, monkeypatch):
    """Lưới F đổi L_A mà giữ c_V: tỉ số phải đo ở tường gốc (m = 1), nếu không chi phí vốn đổi theo lựa chọn của kẻ tấn công."""
    bang = {"khong": None}
    viec = [({**V12, "_m_LA": m}, "khong", vt, 0, None, bang) for m in (0.25, 1.0, 4.0) for vt in (OM, AD)]
    monkeypatch.setattr(quet_gd2, "danh_sach_viec", lambda *a, **k: viec)
    cu, moi = cap(lambda p, **k: quet_gd2.chay(1, p, F=True, bien_the="f001", **k), tmp_path)
    h = ti_so_V_gop(cau_hinh_bien_the(V12, "f001"))
    assert list(moi.m_LA) == [0.25, 1.0, 4.0] and list(moi[KHOA]) == pytest.approx([h] * 3, rel=1e-9)


def test_F_chon_co_tuong_qua_dong_lenh(tmp_path):
    """--m_LA thay lưới cỡ tường mặc định của --F (thử tường nhỏ hơn 0,25 lần)."""
    import subprocess
    import sys

    import pandas as pd
    out = tmp_path / "f.csv"
    kq = subprocess.run([sys.executable, "-W", "ignore", "-m", "scenarios.quet_gd2", "--F", "--nhanh", "--bien_the", "f001",
                         "--c_V_gop", "--m_LA", "0.1", "--out", str(out)], capture_output=True, text=True, encoding="utf-8")
    assert kq.returncode == 0, kq.stderr[-500:]
    assert set(pd.read_csv(out).m_LA) == {0.1}
    kq = subprocess.run([sys.executable, "-W", "ignore", "-m", "scenarios.quet_gd2", "--phat", "--nhanh", "--m_LA", "0.1"],
                        capture_output=True, text=True, encoding="utf-8")
    assert kq.returncode != 0 and "--F" in kq.stderr

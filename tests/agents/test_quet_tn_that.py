"""Lưới "tác nhân giống thật" (scenarios/quet_tn_that.py) và script đọc ket_qua/gd2/doc_tn_that.py."""
import csv
import importlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from defenses.pwrd import PWRD
from scenarios import quet_gd2
from scenarios.batch import FILE_TO_HOP, cau_hinh_bien_the
from scenarios.run import run_frame

GOC = Path(__file__).resolve().parents[2]
DS = json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))
VU = {v["id"]: v for v in DS}
BT = "f001_sau045_that"
KHOA = ["scenario_id", "kieu_tn", "m_LA", "bp", "victim_type", "seed"]
COT_MOI = ["lift_farm", "pwr_giu_bot", "pld_bot", "gio_bot_bao_dong_truoc"]
BOT = {"bot01": (0.1, 4), "bot1": (1.0, 4), "bot1_rong": (1.0, 20)}
NN = {"n_victims": 10, "victim_vao_that": True, "victim_tran_lemma4": False, "victim_nhom": True,
      "victim_phan_ung": {"p": 0.25, "d": 0, "dong_bang": True, "trong_khoang": True}}
CHUNG = {"khong_ke_tan_cong": False, "bg_tuoi_dau": 720, "pwr_bong": True, "arb_truoc_nn": True}
KIEU = {"goc": (False, None), "nn10": (True, None), "bot01": (False, "bot01"), "bot1": (False, "bot1"),
        "bot1_rong": (False, "bot1_rong"), "nn10_bot1": (True, "bot1"), "nn10_bot01": (True, "bot01")}
KIEU_LICH = {"nn10_lich": None, "that_13vu": "bot01", "that_k_goc": "bot01"}
KIEU_LO = {"that", "that_giu_som", "that_bot1", "that_canh_tranh", "that_nen03", "that_tb"}
KIEU_V2 = {"that_bot1_v2_2chieu_gx_e1", *(f"that_bot1_v2_2chieu_gx{a}_gia400" for a in ("", "_e1")), *(f"that_v2_2chieu_gx{a}_tq{b}" for a in ("", "_e1") for b in ("1", "4", "0.25_24g", "1_24g", "4_24g", "0.25_72g")), *(f"that_v2_2chieu_gx{a}{b}_gia400" for a in ("", "_e1") for b in ("", "_nentren", "_nenduoi")), *(f"that_v2_2chieu_gx{a}_{b}" for a in ("", "_kh", "_kh_ap", "_e1") for b in ("nentren", "nenduoi")), "that_v2_2chieu_gx_kh", "that_v2_2chieu_gx_ap", "that_v2_2chieu_gx_kh_ap", "that_giu_som_v2_2chieu_gx", "that_bot1_v2_2chieu_gx", "that_canh_tranh_v2_2chieu_gx", "that_nen03_v2_2chieu_gx", "that_v2_2chieu_gx_s3", "that_v2_2chieu_gx_s8", "that_v2_2chieu_gx_ds", "that_v2_2chieu_gx_ds_e1", "that_v2_2chieu_gx_ds_e2", "that_v2_2chieu_gx_cn", "that_v2_2chieu_gx_e05", "that_v2_2chieu_gx_e1", "that_v2_2chieu_gx_e2", "that_v2", "that_giu_som_v2", "that_bot1_v2", "that_canh_tranh_v2", "that_nen03_v2", "that_v2_2chieu", "that_v2_gx", "that_v2_2chieu_gx"}


def tn():
    return importlib.import_module("scenarios.quet_tn_that")


def test_hang_so():
    m = tn()
    assert m.PHAN_UNG_THAT == NN["victim_phan_ung"]
    assert m.BOT == BOT and m.NN == NN
    G, cung, nghe = "that_v2_2chieu_gx", ("", "_e1"), ("_nghe80", "_nghe50")
    nen = {f"{G}{a}{b}" for a in cung for b in ("", "_nentren", "_nenduoi")}
    quay = {f"{G}{a}{b}{q}" for a in cung for b in ("", "_nentren", "_nenduoi") for q in ("_tq1", "_tq1_24g")}
    vi = {f"{G}{a}{n}_vi" for a in cung for n in ("", "_nuoi400")}
    nuoi = {f"{k}_nuoi400" for k in nen | quay}
    moi = quay | nuoi | vi | {f"{k}{p}" for k in nen | quay | nuoi | vi for p in nghe} | {f"that_bot1_v2_2chieu_gx{a}_nuoi400" for a in cung}
    assert set(m.KIEU) == set(KIEU) | set(KIEU_LICH) | KIEU_LO | KIEU_V2 | moi
    assert tuple(m.KIEU_MAC_DINH) == ("that", "that_giu_som", "that_bot1", "that_canh_tranh", "that_nen03", "that_tb")
    assert tuple(m.BP) == ("khong", "cap50", "cap05", "delay168", "warn15", "warn40", "dyncap", "pwr", "pwrd",
                           "pwrd_cho1", "pwrd_cho1_15", "tat_thuong", "tat_w40", "tat_w15", "pwrd15", "pwrd1000",
                           "pwrc10", "pwrc30", "pwrc100", "pwrc300", "pwr_luon")
    assert m.BANG["tat_thuong"] == {"name": "cap", "ty_le": 0.0}
    assert m.BANG["warn15"] == quet_gd2.BIEN_PHAP["warn15"]
    assert m.BANG["pwrd_cho1_15"] == dict(quet_gd2.BIEN_PHAP_TDSC["pwrd"], cho=1, he_so=1.5)
    bao = PWRD.tu_defense(m.BANG["pwrd_cho1_15"])
    assert (bao.he_so, bao.cho) == (1.5, 1)
    assert m.BANG["pwrd_cho1"] == dict(quet_gd2.BIEN_PHAP_TDSC["pwrd"], cho=1)
    assert tuple(m.M) == (0.01, 0.1, 0.25, 0.5, 1.0)
    assert list(m.KHOA) == KHOA
    assert m.kich_ban() == DS


@pytest.mark.parametrize("k", [0.64, 0.8, 0.95])
@pytest.mark.parametrize("r", [0.1, 1.0, 4.0])
def test_c_V_voi_bot_giu_nguyen_L_V(k, r):
    m = tn()
    from agents.victim import l_v_sao
    f, V, L_A = 0.0001, 72000.0, 4e8
    cfg = {"fee": f, "k": k, "L_A": L_A, "c_V": k * f * V / L_A, "n_farmers": 3, "Q": 24000}
    s = 1 / math.sqrt(k) - 1
    c = m.c_V_voi_bot(cfg, r)
    assert c == pytest.approx(cfg["c_V"] * (1 + r) / (k * (1 + r + s) ** 2), rel=1e-12)
    assert l_v_sao(f, V, (1 + r) * L_A, c) == pytest.approx(s * L_A, rel=1e-9)
    for n in (2, 10):
        c = m.c_V_voi_bot(cfg, r, n)
        khac = (1 + r) * L_A + (n - 1) * s * L_A / n
        assert l_v_sao(f, V, khac, c) == pytest.approx(s * L_A / n, rel=1e-9)


@pytest.mark.parametrize("k", [0.64, 0.8, 0.95])
def test_c_V_voi_bot_r_0(k):
    m = tn()
    cfg = {"fee": 0.0001, "k": k, "L_A": 4e8, "c_V": 1.7e-8, "n_farmers": 3, "Q": 24000}
    assert m.c_V_voi_bot(cfg, 0.0) == pytest.approx(1.7e-8, rel=1e-12)


@pytest.mark.parametrize("kieu", list(KIEU))
def test_cfg_kieu(kieu):
    m = tn()
    co_nn, bot = KIEU[kieu]
    for ma in ("L27_00", "L27_05"):
        vu, goc = VU[ma], cau_hinh_bien_the(VU[ma], BT)
        mong = dict(CHUNG, **(NN if co_nn else {}))
        n = 1
        ra = m.cfg_kieu(vu, kieu, BT)
        if bot:
            r, w = BOT[bot]
            assert ra["lp_bot"]["w"] == w and set(ra["lp_bot"]) == {"L", "w"}
            assert ra["lp_bot"]["L"] == pytest.approx(r * goc["L_A"])
            assert ra["c_V"] == pytest.approx(m.c_V_voi_bot(goc, r, n), rel=1e-12)
            assert set(ra) == set(mong) | {"lp_bot", "c_V"}
        elif co_nn:
            assert ra["c_V"] == pytest.approx(m.c_V_voi_bot(goc, 0.0, n), rel=1e-12)
            assert set(ra) == set(mong) | {"c_V"}
        else:
            assert set(ra) == set(mong)
        assert {k: ra[k] for k in mong} == mong
        assert m.cfg_kieu(dict(vu, _m_LA=0.1), kieu, BT) == ra


def test_c_V_moi_giu_L_V_khi_chay_that():
    """Cỡ tường gốc, một nạn nhân toàn tri, bot bằng L_A: lượt nạp đầu vẫn là s·L_A."""
    m = tn()
    vu = VU["L27_00"]
    cfg = cau_hinh_bien_the(vu, BT)
    cfg.update(m.cfg_kieu(vu, "bot1", BT), victim_type="omniscient")
    df = run_frame(cfg, 0)
    nap = df[(df.role == "victim") & (df.kind == "mint")].liquidity.iloc[0]
    assert nap == pytest.approx((1 / math.sqrt(cfg["k"]) - 1) * cfg["L_A"], rel=2e-2)


@pytest.fixture
def hai_vu(monkeypatch):
    m = tn()
    ds = [VU["L27_00"], VU["L27_01"]]
    monkeypatch.setattr(m, "kich_ban", lambda: ds)
    return ds


def test_danh_sach_viec(hai_vu):
    m = tn()
    viec = m.danh_sach_viec(["nn10", "bot01"], ["khong", "cap50", "pwrd"], [0.1, 1.0], 3)
    assert len(viec) == 2 * 2 * 3 * 2 * 3
    khoa = {(v["id"], kieu, co, bp, sd) for v, kieu, co, bp, sd in viec}
    assert len(khoa) == len(viec)
    assert khoa == {(v["id"], k, co, bp, sd) for v in hai_vu for k in ("nn10", "bot01")
                    for co in (0.1, 1.0) for bp in ("khong", "cap50", "pwrd") for sd in range(3)}


@pytest.mark.parametrize("kieu,bp", [(["la"], ["khong"]), (["nn10"], ["la"]), (["nn10", "la"], ["khong"]),
                                     (["nn10"], ["cap25"])])
def test_danh_sach_viec_ten_la(hai_vu, kieu, bp):
    m = tn()
    with pytest.raises(ValueError):
        m.danh_sach_viec(kieu, bp, [1.0], 1)


def ghi_log(monkeypatch) -> list:
    """Bọc quet_gd2.run_frame để giữ lại mọi log mà mot_luot chạy."""
    ds = []

    def f(cfg, seed, *a, **k):
        df = run_frame(cfg, seed, *a, **k)
        ds.append((dict(cfg), df, dict(df.attrs["meta"])))
        return df
    monkeypatch.setattr(quet_gd2, "run_frame", f)
    return ds


def lift(df, m) -> float:
    x = df[(df.role == "farmer") & (df.kind == "swap")]

    def tb(a, b):
        return float(x[(x.t >= a) & (x.t < b)].amount1.clip(lower=0).sum()) / (b - a)
    mau = tb(24, m["t_m"])
    return tb(m["t_m"] + 24, m["t_rut"]) / mau if mau else math.nan


@pytest.mark.parametrize("kieu,bp", [("goc", "pwrd"), ("bot01", "khong"), ("bot01", "pwrd"), ("nn10_bot01", "pwr")])
def test_mot_luot(monkeypatch, kieu, bp):
    m = tn()
    log = ghi_log(monkeypatch)
    boc = quet_gd2.run_frame
    r = m.mot_luot(VU["L27_00"], kieu, 0.5, bp, 0, BT, 1.3)
    assert quet_gd2.run_frame is boc
    assert len(log) == 2
    cfg, df, meta = log[0]
    cfg_dc, df_dc, _ = log[1]
    assert cfg_dc["n_victims"] == 0
    assert df_dc[df_dc.role == "victim"].empty
    assert df_dc.attrs["meta"]["seed"] == meta["seed"] == 0
    rieng = {"n_victims", "victim_vao_that", "victim_tran_lemma4", "victim_phan_ung"}
    assert {k: v for k, v in cfg_dc.items() if k not in rieng} == {k: v for k, v in cfg.items() if k not in rieng}
    assert r["ban_doi_chung"] == pytest.approx(m.loi_xa(df_dc), rel=1e-12)
    assert r["dc_excess_chay"] == pytest.approx(m.loi_xa(df) - m.loi_xa(df_dc), abs=1e-6)
    assert (r["scenario_id"], r["kieu_tn"], r["m_LA"], r["bp"], r["victim_type"], r["seed"]) == (
        "L27_00", kieu, 0.5, bp, "adaptive", 0)
    assert r["he_so_c_V_thich_nghi"] == 1.3 and cfg["he_so_c_V_thich_nghi"] == 1.3
    assert r["arb_truoc_nn"] == 1 and cfg["arb_truoc_nn"] is True
    goc = cau_hinh_bien_the(VU["L27_00"], BT)
    assert cfg["L_A"] == pytest.approx(0.5 * goc["L_A"])
    assert r["lift_farm"] == pytest.approx(lift(df, meta), rel=1e-9, nan_ok=True)
    mua = df[(df.role == "farmer") & (df.kind == "swap") & (df.t >= 24) & (df.t < meta["t_m"])]
    assert r["farm_truoc"] == pytest.approx(mua.amount1.clip(lower=0).sum() / (meta["t_m"] - 24), rel=1e-9)
    if KIEU[kieu][1] is None:
        assert "lp_bot" not in cfg
        assert all(math.isnan(r[c]) for c in ("pwr_giu_bot", "pld_bot", "gio_bot_bao_dong_truoc"))
        return
    assert cfg["lp_bot"]["L"] == pytest.approx(BOT[KIEU[kieu][1]][0] * goc["L_A"])
    assert r["pwr_giu_bot"] == pytest.approx(meta["pwr_giu_bot"])
    assert r["pwr_giu_bot"] > 0
    if bp == "pwrd":
        bao = [t for t, _, chu, _ in meta["pld_bao_dong"] if chu == "lpbot:0"]
        assert r["pld_bot"] == len(bao) > 0
        t_m = meta["t_m"]
        assert r["gio_bot_bao_dong_truoc"] == pytest.approx(len({t for t in bao if t < t_m}) / t_m)


def test_mot_luot_tra_lai_run_frame_goc():
    m = tn()
    goc = quet_gd2.run_frame
    m.mot_luot(VU["L27_00"], "bot01", 1.0, "khong", 0, BT, 1.0)
    assert quet_gd2.run_frame is goc


def test_mot_luot_loi_van_tra_lai_run_frame(monkeypatch):
    m = tn()

    def no(*a, **k):
        raise RuntimeError("hong")
    monkeypatch.setattr(quet_gd2, "run_frame", no)
    with pytest.raises(RuntimeError, match="hong"):
        m.mot_luot(VU["L27_00"], "bot01", 1.0, "khong", 0, BT, 1.0)
    assert quet_gd2.run_frame is no


def doc(p) -> list[dict]:
    with Path(p).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def tap(dong: list[dict]) -> list[tuple]:
    return sorted(tuple(sorted(d.items())) for d in dong)


def lenh(out, *them, kieu="bot01", bp="khong,pwrd"):
    return ["--out", str(out), "--kieu", kieu, "--bp", bp, "--m", "0.5", "--seeds", "1", *them]


def test_main_du_cot_va_h_nho_theo_kich_ban_kieu(tmp_path, monkeypatch, hai_vu):
    m = tn()
    goc = quet_gd2.ti_so_kich_ban
    goi = []

    def ti(vu, bien_the="goc", cfg_them=None):
        h = goc(vu, bien_the, cfg_them)
        goi.append((vu["id"], vu.get("_m_LA"), bien_the, cfg_them, h))
        return h
    monkeypatch.setattr(quet_gd2, "ti_so_kich_ban", ti)
    monkeypatch.setattr(m, "ti_so_kich_ban", ti, raising=False)
    out = tmp_path / "a.csv"
    m.main(lenh(out))
    rows = doc(out)
    assert len(rows) == 4
    assert set(KHOA + COT_MOI + ["he_so_c_V_thich_nghi", "arb_truoc_nn", "vol_farmer", "dc_excess_chay",
                                "ban_doi_chung"]) <= set(rows[0])
    assert {(r["scenario_id"], r["bp"]) for r in rows} == {(v, b) for v in ("L27_00", "L27_01") for b in ("khong", "pwrd")}
    assert {(r["kieu_tn"], r["m_LA"], r["victim_type"], r["seed"], r["bien_the"]) for r in rows} == {
        ("bot01", "0.5", "adaptive", "0", BT)}
    assert sorted(g[0] for g in goi) == ["L27_00", "L27_01"]
    for ma, m_LA, bien_the, cfg_them, h in goi:
        assert m_LA is None and bien_the == BT and cfg_them == m.cfg_kieu(VU[ma], "bot01", BT)
        assert all(float(r["he_so_c_V_thich_nghi"]) == pytest.approx(h) for r in rows if r["scenario_id"] == ma)


def test_main_ten_file_mac_dinh(tmp_path, monkeypatch, hai_vu):
    m = tn()
    monkeypatch.setattr(m, "kich_ban", lambda: hai_vu[:1])
    monkeypatch.chdir(tmp_path)
    m.main(["--kieu", "goc", "--bp", "khong", "--m", "1.0", "--seeds", "1"])
    f = tmp_path / "ket_qua" / "gd2" / f"tomtat_tn_that_{BT}_cVgop_at.csv"
    (r,) = doc(f)
    assert r["kieu_tn"] == "goc" and r["m_LA"] == "1.0"
    assert all(math.isnan(float(r[c] or "nan")) for c in ("pwr_giu_bot", "pld_bot", "gio_bot_bao_dong_truoc"))


def test_main_chay_lai_khong_them_dong_va_cat_dong_cut(tmp_path, hai_vu):
    m = tn()
    out = tmp_path / "a.csv"
    m.main(lenh(out))
    b, du = out.read_bytes(), doc(out)
    m.main(lenh(out))
    assert out.read_bytes() == b
    m.main(lenh(out, "--chia", "0/2"))
    assert all(not doc(f) for f in tmp_path.glob("a_phan*.csv") if f.stat().st_size)
    out.write_bytes(b[:-25])
    m.main(lenh(out))
    lai = doc(out)
    assert len(lai) == 4 and all(None not in r and None not in r.values() for r in lai)
    assert tap(lai) == tap(du)


def test_main_chia_roi_gop_bang_chay_lien(tmp_path, hai_vu):
    m = tn()
    lien, chia = tmp_path / "lien.csv", tmp_path / "chia.csv"
    m.main(lenh(lien))
    for i in (0, 1):
        m.main(lenh(chia, "--chia", f"{i}/2"))
    p0, p1 = (doc(quet_gd2.file_phan(chia, i)) for i in (0, 1))
    assert len(p0) == len(p1) == 2
    m.main(lenh(chia, "--gop"))
    assert tap(doc(chia)) == tap(doc(lien))


def test_main_file_cu_thieu_cot(tmp_path, hai_vu):
    m = tn()
    out = tmp_path / "cu.csv"
    out.write_text(",".join(KHOA) + "\nL27_00,bot01,0.5,khong,adaptive,0\n", encoding="utf-8")
    b = out.read_bytes()
    with pytest.raises(ValueError):
        m.main(lenh(out))
    assert out.read_bytes() == b


M5 = (0.1, 0.15, 0.25, 0.5, 1.0)


def bang_gia(kieu: str, bo=lambda vu, seed: False, muc=M5) -> list[dict]:
    """30 kịch bản × 6 seed. Seed 0–2 để chọn cỡ tường, seed 3–5 để đo.

    khong: chọn m = 0,25 (đo lt 200, thiệt hại 1500, 1500, rỗng → 1000); m = 1 đo lt 100, thiệt hại 500; m = 0,5 có lt đo
    rất lớn nên chọn trên cả sáu seed sẽ ra sai. cap50: chọn m = 1 (lt 40, thiệt hại 300). pwrd: chọn m = 0,1 (lt 20,
    thiệt hại 100), ở m = 1 đo lt 70, thiệt hại 400.
    Cắt Δ / cắt thiệt hại: cap50 tự chọn 80 / 70, cố định 60 / 40; pwrd tự chọn 90 / 90, cố định 30 / 60."""
    chon = {"khong": 0.25, "cap50": 1.0, "pwrd": 0.1}
    do = {("khong", 0.25): (200, 1000), ("khong", 0.5): (5000, 7777), ("khong", 1.0): (100, 500),
          ("cap50", 1.0): (40, 300), ("pwrd", 0.1): (20, 100), ("pwrd", 1.0): (70, 200)}
    ra = []
    for v in DS:
        for bp in chon:
            for m in muc:
                for sd in range(6):
                    if bo(v["id"], sd):
                        continue
                    if sd < 3:
                        lt, loss = (900 if m == chon[bp] else 10), 1
                    else:
                        lt, loss = do.get((bp, m), (15, 15))
                    if (bp, m) == ("khong", 0.25) and sd >= 3:
                        loss = "" if sd == 5 else 1500
                    ra.append(dict(scenario_id=v["id"], kieu_tn=kieu, m_LA=m, bp=bp, victim_type="adaptive", seed=sd,
                                   dc_excess=lt - 7, dc_farm_pnl=7, victim_loss_full=loss, LV_chia_LA=0.2,
                                   lift_farm=2.5, gio_bot_bao_dong_truoc=0.75 if bp == "pwrd" else "nan",
                                   pwr_giu_bot=20 if bp == "khong" else 90, vol_farmer=100))
    return ra


def doc_tn(tmp_path, dong: list[dict]) -> str:
    f = tmp_path / "b.csv"
    with f.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(dong[0]))
        w.writeheader()
        w.writerows(dong)
    p = subprocess.run([sys.executable, str(GOC / "ket_qua" / "gd2" / "doc_tn_that.py"), str(f)], cwd=GOC,
                       capture_output=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    assert p.returncode == 0, p.stderr
    return p.stdout


def co_so(dong: str, so: int) -> bool:
    return re.search(rf"(?<![\d.,-]){so}(?:\.0+)?(?![\d])", dong) is not None


def hang(ra: str, bp: str) -> str:
    return " ".join(d for d in ra.splitlines() if d.strip().startswith(bp))


def test_doc_tn_that_phan_tram_cat(tmp_path):
    ra = doc_tn(tmp_path, bang_gia("bot01"))
    assert "bot01" in ra and "thiếu" not in ra
    for bp, mong in (("cap50", (80, 70, 60, 40)), ("pwrd", (90, 30, 60))):
        h = hang(ra, bp)
        assert all(co_so(h, x) for x in mong), (bp, h)
    assert co_so(ra, 200) and co_so(ra, 1000)
    assert "2.5" in ra and "0.75" in ra
    assert re.search(r"(?<![\d.])0\.20*(?!\d)|(?<![\d.])20(\.0+)? ?%", ra)


@pytest.mark.parametrize("bo", [lambda vu, sd: vu == "L27_00", lambda vu, sd: vu == "L27_00" and sd == 4],
                         ids=["thieu_kich_ban", "thieu_seed"])
def test_doc_tn_that_thieu_thi_bao_khong_tinh(tmp_path, bo):
    du = doc_tn(tmp_path, bang_gia("nn10"))
    ra = doc_tn(tmp_path, bang_gia("nn10") + bang_gia("bot01", bo))
    assert any("thiếu" in d for d in ra.splitlines()) and "bot01" in ra
    assert co_so(hang(ra, "cap50"), 80) and hang(ra, "cap50") == hang(du, "cap50")


def L_truoc_rut(cfg) -> tuple[float, dict]:
    """Tổng L nạn nhân ngay trước lúc kẻ tấn công rút hẳn (ví vào đúng giờ rút vẫn tính), kèm meta."""
    df = run_frame(cfg, 0)
    meta = df.attrs["meta"]
    df = df.reset_index(drop=True)
    i = df.index[(df.kind == "burn") & (df.owner == "attacker:0") & (df.t >= cfg["t_0"])][0]
    v = df.iloc[:i]
    v = v[(v.role == "victim") & v.kind.isin(["mint", "burn"])]
    return float(((v.kind == "mint") * 2 - 1).mul(v.liquidity.astype(float)).sum()), meta


@pytest.mark.parametrize("kieu", ["nn10", "nn10_bot01", "nn10_bot1", "that", "that_giu_som", "that_13vu", "that_canh_tranh"])
@pytest.mark.parametrize("ma", ["L27_03", "L27_18"])
def test_tong_10_vi_dat_muc_mong_doi_ma_khong_can_tran(kieu, ma):
    """Không phòng thủ, 10 ví toàn tri (chia nhóm, hoặc cạnh tranh ở that_canh_tranh): tổng L trước lúc rút bằng s·L_A,
    s = 1/√k − 1, và không ví nào bị trần chặn (trần chặn thì biện pháp giảm thưởng cũng không làm nạn nhân nạp ít đi). Ví cạnh tranh
    chỉnh lần lượt từng ví nên khi tường dày lên sát giờ rút thì chưa hội tụ hết, cho lệch 10%."""
    m = tn()
    cfg = cau_hinh_bien_the(VU[ma], BT)
    cfg.update(m.cfg_kieu(VU[ma], kieu, BT), victim_type="omniscient")
    assert cfg["victim_nhom"] is (kieu != "that_canh_tranh")
    L, meta = L_truoc_rut(cfg)
    assert meta["victim_L_tran"] is None
    assert L == pytest.approx((1 / math.sqrt(cfg["k"]) - 1) * cfg["L_A"], rel=0.05 if cfg["victim_nhom"] else 0.1)


def test_gio_giu_that_khop_13_vu():
    """Số giờ giữ tường của 13 vụ còn đo được thanh khoản nạn nhân ở đỉnh."""
    import pandas as pd
    d = pd.read_csv(GOC / "ket_qua" / "that" / "phan_ung_lp" / "do_k_truoc_rut.csv")
    d = d[d.s_dinh > 1e-6].sort_values("vu")
    assert [(x[0], x[1]) for x in tn().VU_THAT] == list(zip(d.vu, d.gio_giu.round().astype(int))) and len(d) == 13


def test_lich_that_rai_deu_30_kich_ban():
    m = tn()
    from collections import Counter
    gio = [m.lich_that(v["id"], 48) for v in DS]
    dem = Counter(x["t_0"] - 48 for x in gio)
    giu_13 = [x[1] for x in m.VU_THAT]
    assert set(dem) == set(giu_13) and len(giu_13) == 13 and set(dem.values()) == {2, 3}
    for x in gio:
        giu = x["t_0"] - 48
        assert x["steps"] == x["t_0"] + x["tre_xa"] + 72
        (a, ra), (b, rb) = x["wall_schedule"]
        assert (a, ra, rb) == (48, 0.6, 0.4) and 48 < b < x["t_0"] and abs(b - 48 - 0.2 * giu) <= 1
    assert gio == [m.lich_that(v["id"], 48) for v in DS]
    with pytest.raises(ValueError):
        m.lich_that("khong_co", 48)


@pytest.mark.parametrize("kieu", list(KIEU_LICH))
def test_cfg_kieu_lich_that(kieu):
    m = tn()
    vu = VU["L27_05"]
    c = m.cfg_kieu(vu, kieu, BT)
    nen = {"nn10_lich": "nn10", "that_13vu": "nn10_bot01", "that_k_goc": "nn10_bot01"}[kieu]
    mong = {**m.cfg_kieu(vu, nen, BT), **m.lich_that(vu["id"], 48)}
    if kieu == "that_13vu":
        doi = {"k", "c_V", "attacker_inventory"}
        assert c["k"] == m.k_that(vu["id"])
        assert {k: v for k, v in c.items() if k not in doi} == {k: v for k, v in mong.items() if k not in doi}
    else:
        assert c == mong


def test_mot_luot_lich_that_rut_dung_gio():
    m = tn()
    vu = next(v for v in DS if m.lich_that(v["id"], 48)["t_0"] == 48 + 47)
    r = m.mot_luot(vu, "that_13vu", 0.25, "khong", 0, BT, 1.0)
    assert r["t_0"] == 95 and r["steps"] == 167 + m.lich_that(vu["id"], 48)["tre_xa"] and r["t_rut"] == 95
    gio = [int(x) for x in r["nn_t_vao"].split()]
    assert len(gio) == 10 and 48 <= min(gio) and max(gio) <= 95


def test_doc_tn_that_dung_excess_chay_neu_co(tmp_path):
    """lt = dc_excess_chay + dc_farm_pnl: đặt dc_excess_chay bằng 3 lần lt cũ trừ phần farm, dc_excess vô nghĩa."""
    dong = bang_gia("that")
    for d in dong:
        d.update(dc_excess_chay=3 * (d["dc_excess"] + 7) - 7, dc_excess=-12345)
    ra = doc_tn(tmp_path, dong)
    assert co_so(ra, 600) and co_so(hang(ra, "cap50"), 80) and co_so(hang(ra, "pwrd"), 90)


def test_doc_tn_that_dong_khong_tuong(tmp_path):
    """m = 0,01 không phòng thủ có Δ = 50, Δ tự chọn = 200, tức 25%."""
    dong = bang_gia("that", muc=(0.01,) + M5)
    for d in dong:
        if d["m_LA"] == 0.01 and d["bp"] == "khong":
            d.update(dc_excess=43)
    ra = doc_tn(tmp_path, dong)
    (h,) = [d for d in ra.splitlines() if "không tường" in d]
    assert re.search(r"Δ\D*50(?![\d])", h), h
    assert re.search(r"(?<![\d.])25(\.0+)? ?%", h), h


def test_doc_tn_that_cot_trung_binh_theo_kich_ban(tmp_path):
    """Ba nhóm 10 kịch bản với Δ không phòng thủ 1000, 100, 0,5 (nhóm cuối bị loại vì ≤ 1).
    cap50 cắt 10% và 90% nên trung bình 50. pwrd cắt 90% và −200% (kẹp −100) nên trung bình −5."""
    nhom = {v["id"]: i % 3 for i, v in enumerate(DS)}
    lt = {"khong": (1000, 100, 0.5), "cap50": (900, 10, 1000), "pwrd": (100, 300, 1000)}
    dong = bang_gia("that")
    chon = {"khong": 0.25, "cap50": 1.0, "pwrd": 0.1}
    for d in dong:
        if d["seed"] >= 3 and d["m_LA"] == chon[d["bp"]]:
            d.update(dc_excess=lt[d["bp"]][nhom[d["scenario_id"]]] - 7)
    ra = doc_tn(tmp_path, dong)
    for bp, mong in (("cap50", "50"), ("pwrd", "-5")):
        cot = hang(ra, bp).split("|")
        assert len(cot) == 6, hang(ra, bp)
        assert re.search(rf"(?<![\d.-]){mong}(\.0+)?(?![\d.])", cot[4].replace("−", "-")), (bp, cot[4])


def test_doc_tn_that_so_luot_khong_sap(tmp_path):
    """victim_loss_full rỗng: khong 30 lượt (seed 5 ở cỡ đã chọn), cap50 7 lượt ở cỡ đã chọn, pwrd 0."""
    dong = bang_gia("that")
    con = 7
    for d in dong:
        if con and d["bp"] == "cap50" and d["m_LA"] == 1.0 and d["seed"] == 4:
            d["victim_loss_full"] = ""
            con -= 1
    ra = doc_tn(tmp_path, dong)
    (h,) = [d for d in ra.splitlines() if "không sập" in d]
    for bp, so in (("khong", 30), ("cap50", 7), ("pwrd", 0)):
        assert re.search(rf"{bp}\D{{0,6}}{so}(?!\d)", h), (bp, h)


def test_doc_tn_that_cot_co_dinh_moi_kich_ban_mot_phieu(tmp_path):
    """Cột sáu: cỡ tường cố định m = 1. Cùng ba nhóm như cột năm: cap50 cắt 10% và 90% nên 50; pwrd 90% và −100% (kẹp)
    nên −5. Cột năm dùng cỡ tự chọn (khong ở m = 0,25, Δ = 200) nên khác."""
    nhom = {v["id"]: i % 3 for i, v in enumerate(DS)}
    lt = {"khong": (1000, 100, 0.5), "cap50": (900, 10, 1000), "pwrd": (100, 300, 1000)}
    dong = bang_gia("that")
    for d in dong:
        if d["seed"] >= 3 and d["m_LA"] == 1.0:
            d.update(dc_excess=lt[d["bp"]][nhom[d["scenario_id"]]] - 7)
    ra = doc_tn(tmp_path, dong)
    for bp, mong in (("cap50", "50"), ("pwrd", "-5")):
        cot = hang(ra, bp).split("|")
        assert len(cot) == 6, hang(ra, bp)
        assert re.search(rf"(?<![\d.-]){mong}(\.0+)?(?![\d.])", cot[5].replace("−", "-")), (bp, cot[5])


def test_doc_tn_that_dong_farm_truoc(tmp_path):
    """m = 1, seed đo: khong 100, cap50 98, pwrd 40; mọi lượt khác đặt số lớn để lộ việc lấy nhầm."""
    dong = bang_gia("that")
    for d in dong:
        do = d["m_LA"] == 1.0 and d["seed"] >= 3
        d["farm_truoc"] = {"khong": 100, "cap50": 98, "pwrd": 40}[d["bp"]] if do else 7777
    ra = doc_tn(tmp_path, dong)
    (h,) = [d for d in ra.splitlines() if "farm lúc chưa có tường" in d]
    assert not h.strip().startswith(("khong", "cap50", "pwrd"))
    assert re.search(r"cap50 98 ?%", h) and re.search(r"pwrd 40 ?%", h), h


def test_doc_tn_that_khong_co_cot_farm_truoc_thi_bo_dong(tmp_path):
    ra = doc_tn(tmp_path, bang_gia("that"))
    assert "farm lúc chưa có tường" not in ra
    assert len(hang(ra, "cap50").split("|")) == 6


@pytest.mark.parametrize("ten", [*(f"that_v2_2chieu_gx{d}" for d in ("", "_e1", "_nentren", "_nenduoi", "_e1_nentren", "_e1_nenduoi")), "that_bot1_v2_2chieu_gx", "that_bot1_v2_2chieu_gx_e1"])
def test_kieu_nuoi_tuong_gia(ten):
    """Dựng 60% tường ở giờ đầu, 40% sau 20% thời gian, giữ ít nhất 400 giờ; vụ vốn giữ lâu hơn thì để nguyên. Mọi khóa khác như kiểu gốc."""
    from scenarios import quet_tn_that as m
    from scenarios.batch import cau_hinh_bien_the
    giu = {}
    for v in m.kich_ban():
        goc, gia = (m.cfg_kieu(v, k, "f001_sau045_that") for k in (ten, f"{ten}_gia400"))
        x = m.vu_con_tuong(v["id"], "_v2")
        t_m = cau_hinh_bien_the(v, "f001_sau045_that")["t_m"]
        h = max(x["giu"], 400)
        giu[x["vu"]] = h
        assert gia["t_0"] == t_m + h and gia["tre_xa"] == x["tre"] and gia["steps"] == t_m + h + x["tre"] + 72
        assert gia["wall_schedule"] == [[t_m, 0.6], [t_m + round(0.2 * h), 0.4]] and "giu_it_nhat" not in gia
        assert {k for k in goc.keys() | gia.keys() if goc.get(k) != gia.get(k)} <= {"t_0", "steps", "wall_schedule", "tuong_quay_vong"}
    assert giu[22] > 1000 and giu[16] == 400


def test_kieu_bot_day_rut_dan():
    """Bot dày bằng tường gốc với nạn nhân rút dần: chỉ khác kiểu Lemma 4 ở đường cung, và mốc 0 của đường cung tính cả L của bot."""
    from scenarios import quet_tn_that as m
    v = m.kich_ban()[0]
    goc, e1 = (m.cfg_kieu(v, k, "f001_sau045_that") for k in ("that_bot1_v2_2chieu_gx", "that_bot1_v2_2chieu_gx_e1"))
    assert {k for k in goc.keys() | e1.keys() if goc.get(k) != e1.get(k)} == {"victim_cung"}
    s = 1 / e1["k"] ** 0.5 - 1
    assert e1["victim_cung"]["eps"] == 1.0 and e1["victim_cung"]["q"] == pytest.approx((2 + s) / 2)

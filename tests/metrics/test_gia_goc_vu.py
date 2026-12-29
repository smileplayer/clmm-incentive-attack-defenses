"""Việc B: giá gốc, độ sập, thời gian giữ tường (DAC_TA_SUA_SO_VOI_LU.md, B1–B5).

Dữ liệu tổng hợp: mỗi swap ở tick i có √P = 1,0001^((i + 0,5)/2), nên tỉ số giá tính tay được bằng hiệu tick.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import warnings
from collections import namedtuple
from pathlib import Path

import pandas as pd
import pytest

from metrics.thoi_gian_block import BLOCK_MAXWELL

GOC = Path(__file__).resolve().parents[2]
Vu = namedtuple("Vu", "vu_id t_m t_b tick_lower tick_upper")
GIO = 4800
T_M = 60_000_000
T_B = T_M + 30 * GIO


def vu(tl=0, t_m=T_M, t_b=T_B):
    return Vu(f"x_{tl}", t_m, t_b, tl, tl + 1)


def sw(block, tick, alpha=1.0, kia=1.0, huong=-1):
    """Swap xả: alpha vào bể, token kia ra. huong −1: alpha = token0; +1: alpha = token1."""
    a = (alpha, -kia) if huong < 0 else (-kia, alpha)
    return dict(block=block, kind="swap", owner="0xs", tick=tick, sqrtP=1.0001 ** ((tick + 0.5) / 2), a0=a[0], a1=a[1],
                tick_lower=None, tick_upper=None, L=0.0)


def lp(block, kind, L, tl=0, owner="0xo"):
    return dict(block=block, kind=kind, owner=owner, tick=None, sqrtP=None, a0=0.0, a1=0.0, tick_lower=tl,
                tick_upper=tl + 1, L=float(L))


def bang(dong):
    """Thứ tự trong cùng block = thứ tự liệt kê (như log_index)."""
    d = pd.DataFrame(dong).sort_values("block", kind="stable").reset_index(drop=True)
    d["log_index"] = range(len(d))
    return d


def do(dong, v=None, huong=-1, L_A=100.0, **kw):
    from metrics.tham_so_vu import mot_vu
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return mot_vu(bang(dong), v or vu(), L_A, huong=huong, **kw)


def nen_farm(huong=-1, tick=0, t_b=T_B):
    return [lp(T_M, "mint", 100.0, tl=tick)] + [sw(b, tick, huong=huong) for b in range(t_b - 9600, t_b - 1000, 400)]


def vu_chuan(huong):
    s = -1 if huong < 0 else 1
    return nen_farm(huong) + [
        sw(T_B - 10, s * -3, 2, 2, huong), sw(T_B - 10, 0, 3, 3, huong), sw(T_B - 10, s * 4000, 5, 4, huong),
        sw(T_B - 5, s * 6000, 7, 5, huong), sw(T_B + 100, s * 5000, 11, 6, huong)]


def rot(tick: float) -> float:
    return 1.0001 ** -tick - 1


@pytest.mark.parametrize("huong", [-1, 1])
def test_cach_cu_giu_nguyen_so_neo(huong):
    """Cách cũ lấy swap cuối của cả block: gốc = tick đã sập 4.000, chỉ còn đo được 2.000 tick rơi tiếp."""
    r = do(vu_chuan(huong), huong=huong)
    s = -1 if huong < 0 else 1
    assert (r["tick_truoc"], r["block_truoc"], r["block_day"]) == (s * 4000, T_B - 10, T_B - 5)
    assert r["sap_400"] == pytest.approx(rot(2000), rel=1e-9)
    assert r["xa"] == pytest.approx(18 * 1.0001 ** ((-3999.5 if huong < 0 else -4000.5) / 2) / 100, rel=1e-9)
    assert r["gio_tuong"] == pytest.approx(30)


COT_CU = ["vu_id", "ghi_chu", "huong", "tick_truoc", "block_truoc", "block_day", "tick_tuong", "gio_tuong", "L_A",
          "L_A_nguon", "L_dinh", "L_V", "k", "xa", "farm_24h", "gio_do_farm", "gio_do_farm_block", "sap_400", "sap_2h",
          "nen_xa", "nen_kia"]


def _bang_nhau(a, b):
    return all((a[k] == b[k]) or (a[k] != a[k] and b[k] != b[k]) for k in a) and set(a) == set(b)


def test_mac_dinh_la_block_va_du_cot_cu():
    a, b = do(vu_chuan(-1)), do(vu_chuan(-1), cach_goc="block")
    assert _bang_nhau(a, b)
    assert set(COT_CU) <= set(a) and [k for k in a if k in COT_CU] == COT_CU


@pytest.mark.parametrize("la", ["", "SWAP", "tick", None])
def test_cach_goc_la_bao_loi(la):
    do(vu_chuan(-1), cach_goc="swap")
    with pytest.raises(ValueError):
        do(vu_chuan(-1), cach_goc=la)


@pytest.mark.parametrize("huong", [-1, 1])
def test_b1_goc_la_dung_swap_cuoi_chua_vuot(huong):
    r = do(vu_chuan(huong), huong=huong, cach_goc="swap")
    assert r["goc_gia"] == "swap"
    assert (r["tick_truoc"], r["block_truoc"], r["block_day"]) == (0, T_B - 10, T_B - 5)
    assert r["sap_400"] == pytest.approx(rot(6000), rel=1e-9)
    assert r["sap_2h"] == pytest.approx(rot(5000), rel=1e-9)
    can = 1.0001 ** (0.25 if huong < 0 else -0.25)
    assert r["xa"] == pytest.approx(23 * can / 100, rel=1e-9)


def test_b1_cach_cu_ghi_goc_gia_block():
    assert do(vu_chuan(-1))["goc_gia"] == "block"


@pytest.mark.parametrize("huong", [-1, 1])
def test_b1_vuot_roi_quay_lai_trong_cung_block(huong):
    s = -1 if huong < 0 else 1
    d = nen_farm(huong) + [sw(T_B - 10, 0, huong=huong), sw(T_B - 10, s * 4000, 5, huong=huong),
                           sw(T_B - 10, s * -2, huong=huong), sw(T_B - 10, s * 4500, 7, huong=huong)]
    r = do(d, huong=huong, cach_goc="swap")
    assert r["tick_truoc"] == s * -2
    assert r["sap_400"] == pytest.approx(rot(4502), rel=1e-9)
    can = 1.0001 ** ((s * -2 + 0.5) / 2 * (1 if huong < 0 else -1))
    assert r["xa"] == pytest.approx(7 * can / 100, rel=1e-9)


def test_b1_moi_swap_sau_goc_deu_cung_block():
    d = nen_farm() + [sw(T_B, 0), sw(T_B, -3000)]
    assert "loi" in do(d)
    r = do(d, cach_goc="swap")
    assert "loi" not in r
    assert (r["tick_truoc"], r["block_truoc"], r["block_day"]) == (0, T_B, T_B)
    assert r["sap_400"] == pytest.approx(rot(3000), rel=1e-9)


@pytest.mark.parametrize("huong", [-1, 1])
def test_b1_swap_sau_t_b_khong_lam_goc(huong):
    s = -1 if huong < 0 else 1
    d = nen_farm(huong) + [sw(T_B - 20, s * -1, huong=huong), sw(T_B - 8, s * 2500, huong=huong),
                           sw(T_B + 50, 0, huong=huong), sw(T_B + 60, s * 100, huong=huong)]
    r = do(d, huong=huong, cach_goc="swap")
    assert (r["tick_truoc"], r["block_truoc"]) == (s * -1, T_B - 20)
    assert r["sap_400"] == pytest.approx(rot(2501), rel=1e-9)


@pytest.mark.parametrize("huong,phia", [(-1, 700), (1, -700)])
def test_b1_chua_vuot_tinh_ca_swap_phia_trong(huong, phia):
    r = do(nen_farm(huong) + [sw(T_B - 9, phia, huong=huong), sw(T_B - 9, -phia, huong=huong)], huong=huong,
           cach_goc="swap")
    assert r["tick_truoc"] == phia and r["sap_400"] == pytest.approx(rot(1400), rel=1e-9)


@pytest.mark.parametrize("tl", [100, -59718])
@pytest.mark.parametrize("huong", [-1, 1])
def test_b1_khong_swap_nao_chua_vuot_thi_lay_bien_tuong(huong, tl):
    """Mọi swap đều đã ở phía sập. Giá Alpha tại mép rời tường: huong −1 là P(tick_lower); +1 là 1/P(tick_lower + 1)."""
    s = -1 if huong < 0 else 1
    d = [lp(T_M, "mint", 100.0, tl=tl)]
    d += [sw(b, tl + s * 3000, huong=huong) for b in range(T_B - 9600, T_B, 400)]
    d += [sw(T_B - 1, tl + s * 3000, huong=huong), sw(T_B + 100, tl + s * 5000, huong=huong)]
    r = do(d, vu(tl), huong=huong, cach_goc="swap")
    assert r["goc_gia"] == "bien_tuong" and r["tick_truoc"] == tl
    assert r["sap_400"] == pytest.approx(rot(4999.5), rel=1e-9)
    cu = do(d, vu(tl), huong=huong)
    assert cu["goc_gia"] == "block" and cu["tick_truoc"] == tl + s * 3000
    assert cu["sap_400"] == pytest.approx(rot(2000), rel=1e-9)


def _vu_vwap(huong, t_b=T_B, mot_gio=GIO):
    s = -1 if huong < 0 else 1
    f = lambda b, t, a, k: sw(b, s * t, a, k, huong)
    return nen_farm(huong, t_b=t_b) + [f(t_b - 1, 0, 1, 1), f(t_b - 1, 1000, 500, 400), f(t_b, 1200, 10, 9),
                                       f(t_b + mot_gio // 2, 1300, -20, -10), f(t_b + mot_gio, 1400, 30, 5),
                                       f(t_b + mot_gio + 1, 1400, 1e6, 1.0)]


@pytest.mark.parametrize("huong", [-1, 1])
@pytest.mark.parametrize("cach,tick_goc", [("swap", 0), ("block", 1000)])
def test_b2_vwap_mot_gio(huong, cach, tick_goc):
    r = do(_vu_vwap(huong), huong=huong, cach_goc=cach)
    s = -1 if huong < 0 else 1
    p0 = 1.0001 ** ((s * tick_goc + 0.5) * (1 if huong < 0 else -1))
    assert r["sap_vwap1h"] == pytest.approx(0.4 / p0 - 1, rel=1e-9)


def test_b2_mot_gio_theo_thoi_gian_truoc_maxwell():
    t_b = BLOCK_MAXWELL - 50_000
    v = Vu("x_0", t_b - 48_000, t_b, 0, 1)
    d = [x for x in _vu_vwap(-1, t_b, 2400) if x["kind"] == "swap"] + [lp(v.t_m, "mint", 100)]
    assert do(d, v, cach_goc="swap")["sap_vwap1h"] == pytest.approx(0.4 / 1.0001 ** 0.5 - 1, rel=1e-9)


def test_b2_gia_goc_bien_tuong_cung_dung_cho_vwap():
    d = [lp(T_M, "mint", 100.0, tl=100)] + [sw(T_B - 50, -500, 1, 1), sw(T_B + 10, -600, 4, 2)]
    r = do(d, vu(100), cach_goc="swap")
    assert r["goc_gia"] == "bien_tuong"
    assert r["sap_vwap1h"] == pytest.approx(0.5 / 1.0001 ** 100 - 1, rel=1e-9)


@pytest.mark.parametrize("cach", ["swap", "block"])
def test_b2_khong_co_swap_thi_nan(cach):
    d = nen_farm() + [sw(T_B - 20, 0), sw(T_B - 10, -900), sw(T_B + GIO + 1, -900)]
    r = do(d, cach_goc=cach)
    assert math.isnan(r["sap_vwap1h"]) and r["sap_400"] == pytest.approx(rot(900), rel=1e-9)


def _giu(su_kien, **kw):
    """su_kien: (giờ kể từ t_m, mint/burn, L[, tick_lower[, chủ]])."""
    d = [lp(T_M + round(e[0] * GIO), *e[1:]) for e in su_kien]
    d += [sw(b, 0) for b in range(T_B - 9600, T_B + 1, 400)] + [sw(T_B + 10, -900)]
    return do(d, **kw)


CA_GIU = {
    "khong_rut": ([(0, "mint", 1000)], 30),
    "dung_95_phan_tram": ([(0, "mint", 1000), (20, "burn", 50)], 20),
    "rut_dan_toi_95": ([(0, "mint", 1000), (10, "burn", 49), (15, "burn", 1), (25, "burn", 950)], 15),
    "tut_roi_day_lai_khong_qua_dinh": ([(0, "mint", 1000), (5, "burn", 400), (8, "mint", 380), (28, "burn", 900)], 5),
    "tut_truoc_dinh_khong_tinh": ([(0, "mint", 500), (3, "burn", 250), (6, "mint", 1000), (22, "burn", 300)], 22),
    "khoang_khac_khong_tinh": ([(0, "mint", 1000), (1, "mint", 9000, 5), (7, "burn", 9000, 5)], 30),
    "tong_moi_chu": ([(0, "mint", 600), (2, "mint", 400, 0, "0xv"), (9, "burn", 400, 0, "0xv")], 9),
    "rut_sau_t_b": ([(0, "mint", 1000), (31, "burn", 1000)], 30),
    "dinh_cu_truoc_t_m": ([(-10, "mint", 5000), (-5, "burn", 5000), (0, "mint", 1000), (12, "burn", 100)], 12),
    "nap_hai_dot": ([(0, "mint", 600), (24, "mint", 400), (29, "burn", 1000)], 29),
}


@pytest.mark.parametrize("ten", CA_GIU)
@pytest.mark.parametrize("cach", ["block", "swap"])
def test_b3_gio_giu(ten, cach):
    su_kien, can = CA_GIU[ten]
    r = _giu(su_kien, cach_goc=cach)
    assert r["gio_giu"] == pytest.approx(can, abs=1e-6)
    assert r["gio_tuong"] == pytest.approx(30)


def test_b3_gio_giu_theo_moc_thoi_gian_that():
    moc = pd.DataFrame(dict(block=[T_M - 100_000, T_B + 100_000], ts=[0, (T_B - T_M + 200_000) * 3]))
    r = _giu([(0, "mint", 1000), (20, "burn", 900)], moc=moc)
    assert r["gio_giu"] == pytest.approx(80) and r["gio_tuong"] == pytest.approx(120)


VU_THAT = {"0x380a_26369": (26369, "swap"), "0x9485_-59718": (-59718, "swap"), "0x380a_20570": (20570, "bien_tuong")}


@pytest.fixture(scope="module")
def that():
    from metrics import tham_so_vu as T
    from metrics.tai_hien_vu import doc_su_kien
    if not (T.LU_BREACH.exists() and T.vu_goc().exists()):
        pytest.skip("thiếu artifact Lu hoặc dữ liệu vụ")
    b, hl, g = T.bang_vu(), T.huong_lu(), T.vu_goc()
    b = b[b["vu_id"].isin(VU_THAT)]
    if len(b) < len(VU_THAT) or not all((g / t).exists() for t in b["thu_muc"]):
        pytest.skip("thiếu thư mục vụ")
    kq = {}
    for th, nhom in b.groupby("thu_muc"):
        d = doc_su_kien(g / th)
        for v in nhom.itertuples(index=False):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                kq[v.vu_id] = T.mot_vu(d, v, float(v.LA_goc), moc=T.doc_moc(g / th), cach_goc="swap",
                                       huong=hl[(v.pool.lower(), int(v.tick_lower))])
    return kq


def test_b1_vu_that_goc_nam_o_tuong(that):
    for ten, (tick, nguon) in VU_THAT.items():
        r = that[ten]
        assert (r["goc_gia"], r["tick_truoc"]) == (nguon, tick), ten
        assert 0 <= r["gio_giu"] <= r["gio_tuong"] + 1e-9, ten
    assert that["0x380a_20570"]["sap_400"] <= 1.0001 ** -5797 - 1
    assert that["0x380a_26369"]["sap_400"] < -0.9


@pytest.fixture(scope="module")
def cay(tmp_path_factory):
    goc = tmp_path_factory.mktemp("du_an")
    c = goc / "04_clmm_simulator"
    for th in ("engine", "agents", "metrics", "scenarios", "defenses"):
        shutil.copytree(GOC / th, c / th, ignore=shutil.ignore_patterns("__pycache__"))
    lu = goc / "01_literature" / "lu_original" / "submission" / "Part1" / "15-tick_breach_report.json"
    lu.parent.mkdir(parents=True)
    lu.write_text('{"breached": []}', encoding="utf-8")
    (c / "ket_qua" / "that" / "lich_su").mkdir(parents=True)
    moi = c / "ket_qua" / "that" / "vu_moi"
    _thu_muc_vu(moi / "0xabcdef12_1")
    pd.DataFrame([dict(vu_id="0xabcd_0", pool="0xabcdef12" + "0" * 32, tick_lower=0, tick_upper=1, t_m=T_M, t_b=T_B,
                       thu_muc="0xabcdef12_1", LA_goc="100", n_nan_nhan_goc=2, huong=-1)]
                 ).to_csv(moi / "bang_vu_moi.csv", index=False)
    return c


def _thu_muc_vu(th):
    """vu_chuan(−1) ở định dạng thư mục vụ, có burn 10% ở giờ 18."""
    th.mkdir(parents=True)
    cot = ["block", "tx_index", "log_index", "tx_hash", "kind", "owner", "tick_lower", "tick_upper", "liquidity",
           "amount0", "amount1", "sqrt_price_x96", "tick", "liquidity_active"]
    d = bang(vu_chuan(-1) + [lp(T_M + 18 * GIO, "burn", 10)])
    d["tx_index"], d["tx_hash"] = 0, "0x0"
    d["liquidity"] = [str(int(x)) for x in d["L"]]
    d["amount0"], d["amount1"] = [str(int(x)) for x in d["a0"]], [str(int(x)) for x in d["a1"]]
    d["sqrt_price_x96"] = [str(int(x * 2 ** 96)) if x == x else "" for x in d["sqrtP"]]
    d["liquidity_active"] = "0"
    la = d["kind"] == "swap"
    d[~la].reindex(columns=cot).to_csv(th / "su_kien.csv", index=False)
    s = d[la].reindex(columns=cot)
    s["tick"] = s["tick"].astype(int)
    s.to_csv(th / "swap_day_du.csv", index=False)


def _cli(cay, mo_dun, *a):
    moi_truong = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "MP_BIEN_THE")}
    moi_truong.update(PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    return subprocess.run([sys.executable, "-m", mo_dun, *map(str, a)], cwd=cay, env=moi_truong, capture_output=True,
                          text=True, encoding="utf-8", timeout=60)


def _don(cay, mau):
    for f in (cay / "ket_qua" / "that").glob(mau):
        f.unlink()


def _ten(cay, mau):
    return sorted(f.name for f in (cay / "ket_qua" / "that").glob(mau))


def test_b4_cli_swap_ghi_file_rieng(cay):
    _don(cay, "tham_so_vu*")
    moi = cay / "ket_qua" / "that" / "vu_moi"
    nguon = ("--bang", moi / "bang_vu_moi.csv", "--goc_vu", moi)
    r = _cli(cay, "metrics.tham_so_vu", "--cach_goc", "swap", *nguon)
    assert r.returncode == 0, r.stderr
    assert _ten(cay, "tham_so_vu*") == ["tham_so_vu_swap.csv", "tham_so_vu_swap_nen.json"]
    x = pd.read_csv(cay / "ket_qua" / "that" / "tham_so_vu_swap.csv").iloc[0]
    assert x["goc_gia"] == "swap" and x["tick_truoc"] == 0
    assert x["sap_400"] == pytest.approx(rot(6000), rel=1e-6) and x["gio_giu"] == pytest.approx(18)
    assert "sap_vwap1h" in x.index

    r = _cli(cay, "metrics.tham_so_vu", *nguon)
    assert r.returncode == 0, r.stderr
    assert _ten(cay, "tham_so_vu*") == ["tham_so_vu.csv", "tham_so_vu_nen.json", "tham_so_vu_swap.csv",
                                        "tham_so_vu_swap_nen.json"]
    y = pd.read_csv(cay / "ket_qua" / "that" / "tham_so_vu.csv").iloc[0]
    assert y["goc_gia"] == "block" and y["tick_truoc"] == -4000 and y["gio_tuong"] == pytest.approx(30)
    assert set(COT_CU) - {"nen_xa", "nen_kia"} | {"gio_giu", "sap_vwap1h"} <= set(y.index)


def test_b4_cli_bo_vu_moi(cay):
    _don(cay, "tham_so_vu*")
    r = _cli(cay, "metrics.tham_so_vu", "--bo_vu", "moi", "--cach_goc", "swap")
    assert r.returncode == 0, r.stderr
    assert _ten(cay, "tham_so_vu*") == ["tham_so_vu_moi_swap.csv", "tham_so_vu_moi_swap_nen.json"]
    assert "0xabcd_0" in json.loads((cay / "ket_qua" / "that" / "tham_so_vu_moi_swap_nen.json").read_text("utf-8"))


MEP = [0, 10, 100, 887272]


def _bo_file(goc, ten, dong):
    goc.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(dong).to_csv(goc / f"{ten}.csv", index=False)
    nen = dict(mep=MEP, nen_xa=[5e-4, 5e-4, 1e-5], nen_kia=[5e-4, 5e-4, 1e-5])
    (goc / f"{ten}_nen.json").write_text(json.dumps({d["vu_id"]: nen for d in dong}), encoding="utf-8")


def _d(ten, sap=-0.3, gio_tuong=100.0, **kw):
    return dict(vu_id=ten, k=0.5, sap_400=sap, gio_tuong=gio_tuong, farm_24h=0.01, **kw)


@pytest.fixture
def bo(tmp_path):
    _bo_file(tmp_path, "tham_so_vu", [_d("A", gio_giu=40.0)])
    _bo_file(tmp_path, "tham_so_vu_moi", [_d("M")])
    _bo_file(tmp_path, "tham_so_vu_swap", [_d("A", -0.6, gio_giu=60.2, sap_vwap1h=-0.1),
                                          _d("B", -0.5, gio_giu=3.0, sap_vwap1h=-0.1),
                                          _d("C", -0.5, gio_giu=500.0, sap_vwap1h=-0.1)])
    _bo_file(tmp_path, "tham_so_vu_moi_swap", [_d("M", -0.7, gio_giu=90.0, sap_vwap1h=float("nan"))])
    return tmp_path


def _giu_tuong(ds):
    return {c["id"]: c["t_0"] - c["t_m"] for c in ds}


def test_b5_mac_dinh_doc_bo_cu_va_gio_tuong(bo):
    from scenarios.quet_vu_that import danh_sach_vu
    a = danh_sach_vu(goc=bo)
    assert _giu_tuong(a) == {"VU_A": 100}
    assert a[0]["c_A_ty_le"] == pytest.approx(0.7 * (1 - 1e-4))
    assert a == danh_sach_vu(goc=bo, tham_so="cu")
    assert _giu_tuong(danh_sach_vu(goc=bo, bo_vu="tat_ca")) == {"VU_A": 100, "VU_M": 100}


def test_b5_swap_doc_bo_moi_giu_theo_gio_giu(bo):
    from scenarios.quet_vu_that import danh_sach_vu
    a = danh_sach_vu(goc=bo, tham_so="swap")
    assert _giu_tuong(a) == {"VU_A": 60, "VU_B": 24, "VU_C": 336}
    c = a[0]
    assert c["steps"] == 48 + 60 + 72 and c["victim_delay"] == 15
    assert c["c_A_ty_le"] == pytest.approx(0.4 * (1 - 1e-4))


def test_b5_swap_voi_bo_vu_moi_va_min(bo):
    from scenarios.quet_vu_that import danh_sach_vu
    assert _giu_tuong(danh_sach_vu(goc=bo, tham_so="swap", bo_vu="moi")) == {"VU_M": 90}
    assert _giu_tuong(danh_sach_vu(goc=bo, tham_so="swap", bo_vu="tat_ca")) == {"VU_A": 60, "VU_B": 24, "VU_C": 336,
                                                                               "VU_M": 90}
    m = danh_sach_vu(goc=bo, tham_so="swap", min_=True)
    assert _giu_tuong(m)["VU_A"] == 60 and m[0]["Q"] == pytest.approx(0.01 * 4e8 / 3)


@pytest.mark.parametrize("la", ["", "block", "SWAP"])
def test_b5_tham_so_la_bao_loi(bo, la):
    from scenarios.quet_vu_that import danh_sach_vu
    danh_sach_vu(goc=bo, tham_so="swap")
    with pytest.raises(ValueError):
        danh_sach_vu(goc=bo, tham_so=la)


def test_b5_cli_tham_so_swap(cay):
    """--seeds 0: không chạy lượt nào, chỉ đọc danh sách vụ và mở file ra. Chỉ đặt bộ swap nên đọc nhầm bộ cũ sẽ lỗi."""
    for m in ("tham_so_vu*", "kich_ban*"):
        _don(cay, m)
    _bo_file(cay / "ket_qua" / "that", "tham_so_vu_swap", [_d("A", gio_giu=60.0), _d("B", gio_giu=60.0)])
    r = _cli(cay, "scenarios.quet_vu_that", "--tham_so", "swap", "--seeds", 0)
    assert r.returncode == 0, r.stderr
    assert r.stdout.startswith("2 vụ") and _ten(cay, "kich_ban*") == ["kich_ban_vu_swap.csv"]
    r = _cli(cay, "scenarios.quet_vu_that", "--tham_so", "swap", "--min", "--seeds", 0)
    assert r.returncode == 0, r.stderr
    assert _ten(cay, "kich_ban*") == ["kich_ban_vu_min_swap.csv", "kich_ban_vu_swap.csv"]


def test_b5_cli_mac_dinh_ten_cu(cay):
    for m in ("tham_so_vu*", "kich_ban*"):
        _don(cay, m)
    _bo_file(cay / "ket_qua" / "that", "tham_so_vu", [_d("A")])
    r = _cli(cay, "scenarios.quet_vu_that", "--nen", "cu", "--seeds", 0)
    assert r.returncode == 0, r.stderr
    assert r.stdout.startswith("1 vụ") and _ten(cay, "kich_ban*") == ["kich_ban_vu.csv"]

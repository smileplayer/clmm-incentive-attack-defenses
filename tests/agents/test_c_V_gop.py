"""Việc A: chi phí vốn của nạn nhân thích nghi theo khối lượng gộp (DAC_TA_SUA_SO_VOI_LU.md, A1–A3).

Bổ đề 4: L_V* = √(f·V·L_khác/c_V) − L_khác, nên ngay sau khi mint, L tại giá = √(f·V·L_khác/c_V); nhân c_V với h thì
mức này chia √h. Với c_V = k·f·n·Q/L_A và V = n·Q: L_V*/L_A = k^(−1/2) − 1.
"""
import copy
import json
import math
import os
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from agents.do_rong import l_tren_von
from engine import sqrt_price_at_tick
from scenarios.batch import cau_hinh_bien_the, to_hop_rq1
from scenarios.hieu_chinh import LV_chia_LA
from scenarios.run import run_frame

GOC = Path(__file__).resolve().parents[2]
KHOA = "he_so_c_V_thich_nghi"
VU = {v["id"]: v for v in to_hop_rq1()}


def cau(vu="L27_12", **sua):
    return dict(cau_hinh_bien_the(VU[vu], "f001"), **{"victim_type": "adaptive", **sua})


@pytest.fixture(scope="module")
def chay():
    """run_frame có nhớ, để các test dùng chung lượt chạy."""
    nho = {}

    def f(cfg, seed=0):
        ma = (json.dumps(cfg, sort_keys=True, default=str), seed)
        if ma not in nho:
            nho[ma] = run_frame(cfg, seed)
        return nho[ma]
    return f


def giong(a, b) -> bool:
    return a.reset_index(drop=True).equals(b.reset_index(drop=True))


def mint_dau(df, chu="victim:0"):
    return df[(df.owner == chu) & (df.kind == "mint")].iloc[0]


def V_24_gio(df, t, fee):
    """Khối lượng gộp suy từ phí mọi swap trong 24 giờ trước giờ t."""
    s = df[(df.kind == "swap") & (df.t >= t - 24) & (df.t < t)]
    return (s.fee1 + s.fee0 * s.sqrt_price_after ** 2).sum() / fee


def test_mac_dinh_bang_dat_1_tuong_minh(chay):
    for sua in ({}, {"victim_type": "omniscient"}, {"victim_mix": {"omniscient": 1, "adaptive": 1}}):
        a, b = chay(cau(**sua)), chay(cau(**sua, **{KHOA: 1.0}))
        assert giong(a, b)
        assert KHOA not in a.attrs["meta"]


def test_so_neo_cach_cu_theo_bo_de_4(chay):
    c = cau()
    m = mint_dau(chay(dict(c, victim_type="omniscient")))
    L_khac = m.liquidity_active_after - m.liquidity
    assert m.liquidity_active_after == pytest.approx(math.sqrt(c["L_A"] * L_khac / c["k"]), rel=1e-9)
    assert m.liquidity / c["L_A"] == pytest.approx(c["k"] ** -0.5 - 1, rel=0.01)
    df = chay(c)
    m = mint_dau(df)
    L_khac = m.liquidity_active_after - m.liquidity
    V = V_24_gio(df, m.t, c["fee"])
    assert m.liquidity_active_after == pytest.approx(math.sqrt(c["fee"] * V * L_khac / c["c_V"]), rel=1e-9)


@pytest.mark.parametrize("h", [0.5, 2.0])
def test_a1_tuong_duong_nhan_c_V(chay, h):
    """Bể chỉ có nạn nhân thích nghi: nhân hệ số phải trùng từng dòng log với nhân thẳng c_V."""
    c = cau()
    a = chay(dict(c, **{KHOA: h}))
    assert giong(a, chay(dict(c, c_V=c["c_V"] * h)))
    assert not giong(a, chay(c))


def test_a1_mint_dau_chia_can_h(chay):
    c = cau()
    goc, moi = mint_dau(chay(c)), mint_dau(chay(dict(c, **{KHOA: 1.7})))
    assert moi.t == goc.t
    assert goc.liquidity_active_after / moi.liquidity_active_after == pytest.approx(math.sqrt(1.7), rel=1e-9)


def test_a1_toan_tri_khong_doi(chay):
    c = cau(victim_type="omniscient")
    assert giong(chay(c), chay(dict(c, **{KHOA: 3.0})))


@pytest.mark.parametrize("h", [0.5, 1.5])
def test_a1_victim_mix_chi_nhan_cho_thich_nghi(chay, h):
    c = cau(victim_type="omniscient", victim_mix={"omniscient": 1, "adaptive": 1})
    a, b = chay(c), chay(dict(c, **{KHOA: h}))
    tn_a, tn_b = mint_dau(a, "victim:1"), mint_dau(b, "victim:1")
    assert tn_a.t == tn_b.t > mint_dau(a, "victim:0").t
    truoc = lambda d: d[d.t < tn_a.t]
    assert giong(truoc(a), truoc(b))
    assert tn_a.liquidity_active_after / tn_b.liquidity_active_after == pytest.approx(math.sqrt(h), rel=1e-9)


def test_a1_mix_toan_toan_tri_khong_doi(chay):
    c = cau(victim_mix={"omniscient": 2})
    assert giong(chay(c), chay(dict(c, **{KHOA: 3.0})))


@pytest.mark.parametrize("h", [0.5, 2.0])
def test_a1_c_V_von_cung_duoc_nhan(chay, h):
    c = cau()
    z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
    c["c_V_von"] = c["c_V"] * l_tren_von(1, z0, 0)
    a = chay(dict(c, **{KHOA: h}))
    assert giong(a, chay(dict(c, c_V_von=c["c_V_von"] * h)))
    assert not giong(a, chay(c))
    tt = dict(c, victim_type="omniscient")
    assert giong(chay(tt), chay(dict(tt, **{KHOA: h})))


def test_a1_chong_len_canh_bao(chay):
    c = cau(defense={"name": "warn", "he_so": 1.5})
    a = chay(dict(c, **{KHOA: 0.5}))
    assert giong(a, chay(dict(c, c_V=c["c_V"] * 0.5)))
    assert not giong(a, chay(c))


def test_a1_tran_vi_khong_theo_he_so(chay):
    c = cau(victim_tran_lemma4=True)
    tran = c["L_A"] * (c["k"] ** -0.5 - 1)
    for h in (0.25, 1.0, 4.0):
        df = chay(dict(c, **{KHOA: h}))
        assert df.attrs["meta"]["victim_L_tran"] == pytest.approx(tran, rel=1e-9)
    assert mint_dau(chay(dict(c, **{KHOA: 0.25}))).liquidity == pytest.approx(tran, rel=1e-9)


@pytest.mark.parametrize("h", [0, -1.0, float("nan"), float("inf"), float("-inf")])
def test_a1_he_so_khong_hop_le(h):
    with pytest.raises(ValueError):
        run_frame(cau(**{KHOA: h}), 0)


def _ti_so_tay(df, cfg, cach):
    """Các cách đọc hợp lệ của 'từ giờ t_m + 24 tới ngay trước lần burn đầu': dừng ở hết giờ trước, hoặc lấy thêm các
    swap đứng trước lệnh burn trong chính giờ đó (thời lượng đếm có hoặc không có giờ này)."""
    b = df[(df.owner == "attacker:0") & (df.kind == "burn")].iloc[0]
    dau = cfg["t_m"] + 24
    s = df[(df.kind == "swap") & (df.t >= dau) & ((df.t < b.t) | ((df.t == b.t) & (df.seq < b.seq)))]
    if cach == "bo_arb":
        s = s[s.role != "arb"]
    if cach == "chi_mua":
        s = s[(s.amount1 > 0) & (s.amount0 < 0)]
    phi = s.fee1 + s.fee0 * s.sqrt_price_after ** 2
    H, mau = b.t - dau, cfg["n_farmers"] * cfg["Q"] * cfg["fee"]
    truoc, du = phi[s.t < b.t].sum(), phi.sum()
    return [x * 24 / gio / mau for x, gio in ((truoc, H), (du, H), (du, H + 1))]


CACH = {"tat_ca": {}, "ewma72": {"adaptive_rule": "ewma72"}, "chi_mua": {"victim_uoc": "chi_mua"},
        "bo_arb": {"victim_uoc": "bo_arb"}, "luat_bo_arb": {"adaptive_rule": "bo_arb"}}


@pytest.mark.parametrize("ten", CACH)
def test_a2_khop_tinh_tay_tu_log(chay, ten):
    from scenarios.hieu_chinh_V import ti_so_V_gop
    c = cau(**CACH[ten])
    cach = {"ewma72": "tat_ca", "luat_bo_arb": "bo_arb"}.get(ten, ten)
    tay = [_ti_so_tay(chay(c, s), c, cach) for s in (0, 1, 2)]
    r = ti_so_V_gop(c)
    assert any(r == pytest.approx(statistics.median(x[i] for x in tay), rel=1e-6) for i in range(3))


def test_a2_do_lon_va_thu_tu():
    from scenarios.hieu_chinh_V import ti_so_V_gop
    r = {k: ti_so_V_gop(cau(**CACH[k])) for k in ("tat_ca", "chi_mua", "bo_arb")}
    assert 2.0 <= r["tat_ca"] <= 3.6
    assert r["tat_ca"] > r["bo_arb"] > 1 and r["tat_ca"] > r["chi_mua"] > 0.9


def test_a2_trung_vi_theo_seed():
    from scenarios.hieu_chinh_V import ti_so_V_gop
    c = cau()
    tung = [ti_so_V_gop(c, seeds=(s,)) for s in range(3)]
    r = ti_so_V_gop(c)
    assert isinstance(r, float) and len(set(tung)) == 3
    assert r == pytest.approx(sorted(tung)[1], rel=1e-12)
    assert ti_so_V_gop(c, seeds=(2, 0, 1)) == r


def test_a2_hang_so_theo_kich_ban():
    """Đổi biện pháp hay hệ số trong cfg không đổi tỉ số (mẫu số là Q gốc), và cfg đầu vào giữ nguyên."""
    from scenarios.hieu_chinh_V import ti_so_V_gop
    r = ti_so_V_gop(cau())
    for sua in ({"defense": {"name": "cap", "ty_le": 0.05}}, {"defense": {"name": "warn", "he_so": 4.0}},
                {"defense": {"name": "phat", "cua_so": 168}}, {KHOA: 5.0}):
        c = cau(**sua)
        giu = copy.deepcopy(c)
        assert ti_so_V_gop(c) == r
        assert c == giu


def test_a2_tuong_dung_ngan_do_tu_nua_thoi_gian_giu():
    """Tường đứng 12 giờ: đo trên 6 giờ cuối, cùng cỡ với tỉ số đo ở lịch 120 giờ."""
    from scenarios.hieu_chinh_V import ti_so_V_gop
    ngan = ti_so_V_gop(cau(t_0=60, steps=80, wall_schedule=[[48, 1.0]]))
    assert 0.5 < ngan / ti_so_V_gop(cau()) < 2


def test_a2_khong_co_ke_tan_cong_bao_loi():
    from scenarios.hieu_chinh_V import ti_so_V_gop
    with pytest.raises(ValueError):
        ti_so_V_gop(cau(khong_ke_tan_cong=True))


def test_nghiem_thu_L_V_ve_gan_bo_de_4(chay):
    """Trung vị 3 seed của L_V/L_A trước khi rút. Biên 12% trên (1 + L_V/L_A): (1 + x) ∝ √V̂ nên V̂ 24 giờ lệch 10% chỉ
    làm lệch 5%, cộng vùng chết 10% của nạn nhân thích nghi (chỉ chỉnh khi lệch quá 10% L_V). Không dùng các kịch bản
    Q/L_A lớn (L27_01, 02, 04, 06): ở đó farmer đẩy giá khỏi tick tường, không phải sai số của c_V."""
    from scenarios.hieu_chinh_V import ti_so_V_gop
    lech_cu, lech_moi = [], []
    for ten in ("L27_00", "L27_10", "L27_12", "L27_16", "L27_20"):
        c = cau(ten)
        h = ti_so_V_gop(c)
        dich = c["k"] ** -0.5
        cu = statistics.median(1 + LV_chia_LA(chay(c, s)) for s in range(3))
        moi = statistics.median(1 + LV_chia_LA(chay(dict(c, **{KHOA: h}), s)) for s in range(3))
        assert abs(moi / dich - 1) < 0.12, ten
        lech_cu.append(abs(cu - dich))
        lech_moi.append(abs(moi - dich))
        assert lech_moi[-1] < 0.25 * lech_cu[-1], ten
    assert statistics.median(lech_cu) > 0.5


@pytest.fixture(scope="module")
def cay(tmp_path_factory):
    c = tmp_path_factory.mktemp("du_an") / "05" / "journal_sim"
    for th in ("engine", "agents", "metrics", "scenarios", "defenses"):
        shutil.copytree(GOC / th, c / th, ignore=shutil.ignore_patterns("__pycache__"))
    (c / "scenarios" / "configs" / "rq1_tohop.json").write_text(json.dumps([VU["L27_12"]]), encoding="utf-8")
    return c


def _mo(cay, *a, **moi_truong):
    mt = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "MP_BIEN_THE")}
    mt.update(PYTHONIOENCODING="utf-8", PYTHONUTF8="1", **moi_truong)
    return subprocess.Popen([sys.executable, "-m", "scenarios.quet_gd2", *map(str, a)], cwd=cay, env=mt,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8")


def _cli(cay, *a):
    p = _mo(cay, *a)
    loi = p.communicate(timeout=120)[1]
    assert p.returncode == 0, loi[-2000:]


@pytest.fixture(scope="module")
def luot(cay):
    """Mở song song mọi lượt CLI có mô phỏng (tiết kiệm khoảng 30 giây); test nào đọc lượt đó mới kiểm mã thoát."""
    f001, mot = ("--bien_the", "f001"), ("--seeds", 1)
    lenh = {"tat": (*mot, *f001), "bat": (*mot, *f001, "--c_V_gop"), "bo_arb": (*mot, "--luat", "bo_arb", "--c_V_gop"),
            "tron": (*mot, "--luat", "tron", "--c_V_gop"), "moi_truong": ("--luoi", "--nhanh", "--c_V_gop")}
    tt = {k: _mo(cay, *a, "--out", cay / f"{k}.csv", **({"MP_BIEN_THE": "f001"} if k == "moi_truong" else {}))
          for k, a in lenh.items()}
    xong = {}
    for k, p in tt.items():
        xong[k] = (p.communicate(timeout=150)[1], p.returncode)

    def doc(k):
        loi, ma = xong[k]
        assert ma == 0, loi[-2000:]
        return pd.read_csv(cay / f"{k}.csv")
    return doc


def _ti_so_hop_le(cfg):
    """Đặc tả không nói lượt đo tỉ số dùng loại nạn nhân nào (chênh dưới 1% ở L27_12): nhận cả hai."""
    from scenarios.hieu_chinh_V import ti_so_V_gop
    return [ti_so_V_gop(dict(cfg, victim_type=v)) for v in ("omniscient", "adaptive")]


def _khop(x, ds):
    return any(x == pytest.approx(y, rel=1e-9) for y in ds)


def test_a3_tat_co_nhu_cu(luot, chay):
    d = luot("tat")
    assert KHOA not in d.columns
    x = d[(d.bp == "khong") & (d.victim_type == "adaptive")].iloc[0]
    assert x.LV_chia_LA == pytest.approx(LV_chia_LA(chay(cau())), rel=1e-9)


def test_a3_bat_co_mot_ti_so_cho_moi_bien_phap(luot, chay):
    cu, d = luot("tat"), luot("bat")
    assert list(d.columns.drop(KHOA)) == list(cu.columns) and len(d) == len(cu)
    tn = d[d.victim_type == "adaptive"]
    assert tn.bp.nunique() > 10 and tn[KHOA].nunique() == 1
    h = float(tn[KHOA].iloc[0])
    assert _khop(h, _ti_so_hop_le(cau()))
    for bp, dfn in (("khong", None), ("cap50", {"name": "cap", "ty_le": 0.5})):
        can = LV_chia_LA(chay(cau(defense=dfn, **{KHOA: h})))
        assert tn[tn.bp == bp].LV_chia_LA.iloc[0] == pytest.approx(can, rel=1e-9)
    a, b = (x[x.victim_type == "omniscient"].reset_index(drop=True) for x in (cu, d.drop(columns=KHOA)))
    pd.testing.assert_frame_equal(a, b)


def test_a3_luat_bo_arb_dung_ti_so_bo_arb(luot):
    """Nạn nhân bỏ arb khi ước V thì tỉ số cũng phải bỏ arb (≈ 1,35 thay vì 2,37), nếu không sẽ sửa quá tay."""
    d = luot("bo_arb")
    assert d[KHOA].nunique() == 1 and _khop(float(d[KHOA].iloc[0]), _ti_so_hop_le(cau(adaptive_rule="bo_arb")))


def test_a3_quan_the_tron_cung_duoc_nhan(luot, chay):
    d = luot("tron")
    mix = {"victim_type": "omniscient", "victim_mix": {"omniscient": 1, "adaptive": 1}}
    assert d[KHOA].nunique() == 1
    h = float(d[KHOA].iloc[0])
    assert _khop(h, _ti_so_hop_le(cau()) + _ti_so_hop_le(cau(**mix)))
    can = LV_chia_LA(chay(cau(**mix, **{KHOA: h})))
    assert d[d.bp == "khong"].LV_chia_LA.iloc[0] == pytest.approx(can, rel=1e-9)


def test_a3_ti_so_theo_bien_the_trong_bien_moi_truong(luot):
    """MP_BIEN_THE=f001 mà không truyền --bien_the: lượt chạy dùng f001 nên tỉ số cũng phải đo ở f001."""
    from scenarios.quet_gd2 import to_hop_luoi
    d = luot("moi_truong")
    assert set(d.fee) == {0.0001}
    h = d[d.victim_type == "adaptive"].groupby("scenario_id")[KHOA].agg(["nunique", "first"])
    assert list(h["nunique"]) == [1, 1]
    for vu in to_hop_luoi()[:2]:
        f001, goc = (_ti_so_hop_le(cau_hinh_bien_the(vu, b)) for b in ("f001", "goc"))
        assert not any(_khop(x, goc) for x in f001)
        assert _khop(h["first"][vu["id"]], f001)


def test_a3_ten_file_mac_dinh(cay):
    """--seeds 0: chỉ mở file ra, không chạy lượt nào."""
    gd2 = cay / "ket_qua" / "gd2"
    ten = lambda: sorted(p.name for p in gd2.glob("*.csv"))
    _cli(cay, "--seeds", 0, "--bien_the", "f001")
    assert ten() == ["tomtat_f001_v4.csv"]
    _cli(cay, "--seeds", 0, "--bien_the", "f001", "--c_V_gop")
    _cli(cay, "--seeds", 0, "--luat", "bo_arb", "--c_V_gop")
    assert ten() == ["tomtat_f001_v4.csv", "tomtat_f001_v4_cVgop.csv", "tomtat_luat_bo_arb_f001_cVgop.csv"]

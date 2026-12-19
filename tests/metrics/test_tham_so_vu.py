import pandas as pd
import pytest

from metrics.nguong_dl6 import them_cot, theo_vu
from metrics.tham_so_vu import LU_BREACH, MEP, _nguon, ban_do, ho_so_nen, l_tuong_duong

SO_LU = _nguon("so_bai_goc.csv")


def _ev():
    return pd.DataFrame([
        dict(block=1, kind="mint", tick_lower=-100, tick_upper=100, L=10.0),
        dict(block=2, kind="mint", tick_lower=0, tick_upper=1, L=1000.0),
        dict(block=3, kind="mint", tick_lower=10, tick_upper=30, L=5.0),
        dict(block=4, kind="burn", tick_lower=10, tick_upper=30, L=2.0),
        dict(block=9, kind="mint", tick_lower=-100, tick_upper=100, L=99.0),
    ])


def test_ban_do_bo_khoang_tuong_va_cat_theo_block():
    mep, L = ban_do(_ev(), 5, bo=(0, 1))
    assert list(mep) == [-100, 10, 30, 100] and list(L) == [10, 13, 10, 0]
    mep2, L2 = ban_do(_ev(), 5)
    assert 1010 in list(L2)


def test_l_tuong_duong_la_trung_binh_theo_can_gia():
    mep, L = ban_do(_ev(), 5, bo=(0, 1))
    assert l_tuong_duong(mep, L, -50, 5) == pytest.approx(10)
    x = l_tuong_duong(mep, L, 0, 20)
    assert 11.4 < x < 11.6
    assert l_tuong_duong(mep, L, 200, 300) == 0


def test_ho_so_nen_soi_guong_theo_huong():
    mep, L = ban_do(_ev(), 5, bo=(0, 1))
    xa_len, kia_len = ho_so_nen(mep, L, 0, +1)
    xa_xuong, kia_xuong = ho_so_nen(mep, L, 0, -1)
    assert len(xa_len) == len(MEP) - 1
    assert xa_len == kia_xuong and kia_len == xa_xuong
    assert xa_len[1] == pytest.approx(l_tuong_duong(mep, L, 11, 31)) and kia_len[0] == pytest.approx(10)


def test_nguong_dl6_tach_phi_tuong_va_tim_nguong():
    dong = []
    for r, bp, ex in ((1.0, "khong", 100.0), (0.5, "cap50", 0.0)):
        dong.append(dict(scenario_id="A", victim_type="omniscient", seed=0, bp=bp, k=0.8, L_A=4e8, wall_tick_lower=0,
                         dc_cash1=1000.0 + 30.0, dc_paper=1000.0, dc_d0=-50.0, dc_x_xa=50.0, dc_excess=ex, meta_fee=1e-4))
    d = them_cot(pd.DataFrame(dong))
    assert list(d["F"]) == [30.0, 30.0] and list(d["G"]) == [130.0, 30.0]
    von = d["von_tuong"].iloc[0]
    v = theo_vu(d, [0.0, 50.0 / von, 500.0 / von])
    assert v.iloc[0, 3] == 0.5 and v.iloc[0, 4] == 1.0 and pd.isna(v.iloc[0, 5])


def _vu_gia(t_m: int, t_b: int):
    from collections import namedtuple
    V = namedtuple("V", "vu_id t_m t_b tick_lower tick_upper")
    sw = [dict(block=b, kind="swap", tick=0 if b <= t_b else -5, sqrtP=1.0 if b <= t_b else 0.9995, a0=1.0, a1=-1.0,
               tick_lower=None, tick_upper=None, L=0.0) for b in range(t_m - 20000, t_b + 500, 50)]
    ev = [dict(block=t_m, kind="mint", tick_lower=0, tick_upper=1, L=100.0, tick=None, sqrtP=None, a0=0.0, a1=0.0)]
    d = pd.DataFrame(ev + sw).sort_values("block").reset_index(drop=True)
    return d, V("x_0", t_m, t_b, 0, 1)


def test_mot_vu_gio_tuong_lay_tu_timestamp_moc():
    from metrics.tham_so_vu import mot_vu
    d, v = _vu_gia(1_000_000, 1_002_400)
    moc = pd.DataFrame(dict(block=[900_000, 1_100_000], ts=[0, 300_000]))
    r = mot_vu(d, v, 50.0, moc=moc)
    assert r["gio_tuong"] == pytest.approx(2400 * 1.5 / 3600)
    assert r["gio_do_farm"] == pytest.approx((r["gio_do_farm_block"]) * 1.5 / 3600)


def test_mot_vu_khong_moc_dung_moc_nang_cap_khong_gan_cung_075():
    from metrics.tham_so_vu import mot_vu
    from metrics.thoi_gian_block import BLOCK_MAXWELL
    d, v = _vu_gia(BLOCK_MAXWELL - 30_000, BLOCK_MAXWELL - 27_600)
    r = mot_vu(d, v, 50.0)
    assert r["gio_tuong"] == pytest.approx(2400 * 1.5 / 3600)


def test_mot_vu_cua_so_tinh_theo_thoi_gian_ca_truoc_maxwell():
    from metrics.tham_so_vu import mot_vu
    from metrics.thoi_gian_block import BLOCK_MAXWELL
    for t_m in (BLOCK_MAXWELL - 40_000, BLOCK_MAXWELL + 40_000):
        d, v = _vu_gia(t_m, t_m + 2400)
        r = mot_vu(d, v, 50.0)
        assert r["gio_do_farm"] == pytest.approx(1.75, abs=0.05)


def _co_du_lieu_that():
    from metrics.tham_so_vu import LU_BREACH, vu_goc
    return LU_BREACH.exists() and vu_goc().exists()


@pytest.mark.skipif(not (LU_BREACH.exists() and SO_LU.exists()), reason="thiếu artifact Lu hoặc so_bai_goc.csv")
def test_huong_lu_du_29_vu_va_baf9_xa_token0():
    from metrics.tham_so_vu import bang_vu, huong_lu
    h, vu = huong_lu(), bang_vu()
    k = [(p.lower(), int(t)) for p, t in zip(vu.pool, vu.tick_lower)]
    assert len(vu) == 29 and all(x in h for x in k)
    assert h[("0xbaf9f711a39271701b837c5cc4f470d533bacf33", -41499)] == -1


@pytest.mark.skipif(not (LU_BREACH.exists() and SO_LU.exists()), reason="thiếu artifact Lu hoặc so_bai_goc.csv")
def test_tham_so_vu_csv_huong_khop_lu():
    from metrics.tham_so_vu import RA, bang_vu, huong_lu
    b = pd.read_csv(RA).merge(bang_vu()[["vu_id", "pool", "tick_lower"]], on="vu_id")
    h = huong_lu()
    assert len(b) == 29
    sai = [r.vu_id for r in b.itertuples() if r.huong != h[(r.pool.lower(), int(r.tick_lower))]]
    assert sai == []
    assert int(b.set_index("vu_id").loc["0xbaf9_-41499", "huong"]) == -1


def test_mot_vu_dung_huong_truyen_vao_va_canh_bao_khi_suy_tu_swap():
    from metrics.tham_so_vu import mot_vu
    d, v = _vu_gia(1_000_000, 1_002_400)
    assert mot_vu(d, v, 50.0, huong=-1)["huong"] == -1
    with pytest.warns(UserWarning, match="suy từ swap"):
        assert mot_vu(d, v, 50.0)["huong"] == -1


def test_b0_khong_phu_thuoc_swap_o_dung_tick_tuong():
    from metrics.tham_so_vu import mot_vu
    d, v = _vu_gia(1_000_000, 1_002_400)
    d.loc[(d.kind == "swap") & (d.block <= v.t_b), "tick"] = 3
    r = mot_vu(d, v, 50.0, huong=-1)
    assert r["block_truoc"] == 1_002_400 and r["tick_truoc"] == 3


@pytest.mark.skipif(not _co_du_lieu_that(), reason="thiếu artifact Lu hoặc dữ liệu vụ")
def test_hoi_quy_huong_suy_tu_swap_khop_lu():
    """Lần sau đổi cửa sổ / cách suy hướng mà lệch Lu là lộ ngay."""
    from metrics.tai_hien_vu import doc_su_kien
    from metrics.tham_so_vu import bang_vu, huong_lu, huong_tu_swap, vu_goc
    h, vu, g = huong_lu(), bang_vu(), vu_goc()
    sai = []
    for th, nhom in vu[vu.thu_muc != "THIẾU"].groupby("thu_muc"):
        d = doc_su_kien(g / th)
        sw = d[d["kind"] == "swap"]
        for v in nhom.itertuples(index=False):
            if huong_tu_swap(sw, v) != h[(v.pool.lower(), int(v.tick_lower))]:
                sai.append(v.vu_id)
    assert sai == []

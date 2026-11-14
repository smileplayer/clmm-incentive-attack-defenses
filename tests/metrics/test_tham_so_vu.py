import pandas as pd
import pytest

from metrics.nguong_dl6 import them_cot, theo_vu
from metrics.tham_so_vu import MEP, ban_do, ho_so_nen, l_tuong_duong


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

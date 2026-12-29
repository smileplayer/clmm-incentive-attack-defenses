"""Script đọc lưới tỉ lệ nghe: chọn cỡ và lịch tường cùng lúc, bootstrap đủ 6.435 cách, ngưỡng s* chỉ báo khoảng giữa hai mốc đã chạy."""
import importlib.util
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

F = Path(__file__).parents[2] / "ket_qua/gd2/doc_ti_le_nghe.py"


@pytest.fixture(scope="module")
def m():
    sp = importlib.util.spec_from_file_location("doc_ti_le_nghe", F)
    x = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(x)
    return x


def dong(o, lich, co, lt, vu=16, s="A", loss=1.0):
    return [dict(scenario_id=s, vu_goc=vu, o=o, lich=lich, m_LA=co, seed=sd, lt=x, loss=loss) for sd, x in enumerate(lt)]


def test_chon_co_va_lich_cung_luc_tren_seed_0_1_do_tren_seed_2_3(m):
    d = pd.DataFrame(dong("khong", 0, 1.0, (9, 9, 5, 7)) + dong("khong", 400, 1.0, (8, 8, 100, 100)) + dong("khong", 400, 0.5, (1, 1, 50, 50)))
    assert m.theo_vu(d).loc[16, "khong"] == 6
    assert m.theo_vu(d, sd=(3,)).loc[16, "khong"] == 7
    d.loc[(d.lich == 400) & (d.m_LA == 1.0) & (d.seed < 2), "lt"] = 10
    assert m.theo_vu(d).loc[16, "khong"] == 100


def test_hai_lich_cung_khoa_khong_bi_tron(m):
    """Trộn hai lịch thì trung bình ở cỡ 1 là 50 cho cả hai và chọn sai ô."""
    d = pd.DataFrame(dong("khong", 0, 1.0, (0, 0, 0, 0)) + dong("khong", 400, 1.0, (100, 100, 100, 100)) + dong("khong", 0, 0.5, (60, 60, 60, 60)))
    assert m.theo_vu(d).loc[16, "khong"] == 100


def test_trong_so_bootstrap_du_moi_cach_chon(m):
    W, p = m.moi_cach(8)
    assert len(W) == math.comb(15, 7) == 6435 and (W.sum(1) == 8).all() and p.sum() == pytest.approx(1)
    assert len({tuple(w) for w in W}) == 6435
    assert p[[tuple(w) == (1,) * 8 for w in W]][0] == pytest.approx(math.factorial(8) / 8 ** 8)
    x = np.arange(8.0)
    assert p @ (W @ x) / 8 == pytest.approx(x.mean()) and p @ (W @ x / 8 - x.mean()) ** 2 == pytest.approx(x.var() / 8)


def test_phan_vi_co_trong_so(m):
    x, p = np.array([3.0, 1.0, 2.0]), np.array([0.01, 0.01, 0.98])
    assert m.khoang(x, p) == (2.0, 2.0) and m.khoang(x, np.array([0.5, 0.4, 0.1])) == (1.0, 3.0)


def test_muc_cat_va_hieu(m):
    P = pd.DataFrame({"khong": [100.0, 300.0], "tat_thuong": [50.0, 150.0], "pwrd@1": [20.0, 180.0]}, index=[16, 20])
    assert m.cat(P, "pwrd@1") == pytest.approx(50) and m.hieu(P, "pwrd@1", "tat_thuong")["hieu"] == pytest.approx(0)
    bo = m.hieu(P, "pwrd@1", "tat_thuong")["bo_vu"]
    assert bo[16] == pytest.approx(-10) and bo[20] == pytest.approx(30)


@pytest.mark.parametrize("y,mong", [((-5, -1, 2, 6), "0,5–0,8"), ((-5, -4, -2, -1), "không có"), ((1, 2, 3, 4), "mọi s"),
                                    ((-5, 1, -1, 4), "không đơn điệu"), ((-5, -1, -1, 6), "0,8–1"), ((-5, 0, 2, 6), "0,5–0,8"), ((1, -1, -2, -3), "không đơn điệu"),
                                    ((-5, -1, -2, 3), "không đơn điệu"), ((-5, 2, 1, 3), "không đơn điệu"), ((-5, -1, -2, -3), "không có"), ((5, 1, 2, 3), "mọi s")])
def test_nguong_chi_bao_khoang_giua_hai_moc(m, y, mong):
    assert m.nguong(y) == mong


def test_nua_so_vu_nghe(m):
    """4 vụ nghe hết, 4 vụ không: mọi cách chọn, tính trên Δ của từng vụ."""
    P = pd.DataFrame({"khong": [100.0] * 8, "tat_thuong": [50.0] * 8, "pwr": [50.0] * 8, "pwrd@1": [10.0 * i for i in range(8)]}, index=range(8))
    lo, hi = m.nua_vu_nghe(P, "pwrd@1", "pwr")
    assert lo == pytest.approx((50 * 4 - (70 + 60 + 50 + 40)) / 8) and hi == pytest.approx((50 * 4 - (0 + 10 + 20 + 30)) / 8)


def test_khong_doc_lan_kieu_nuoi_cu(m):
    with pytest.raises(ValueError, match="gia400"):
        m.o_va_lich("that_v2_2chieu_gx_gia400", "pwrd")
    assert m.o_va_lich("that_v2_2chieu_gx_e1_nentren_nuoi400_nghe80", "pwrd") == ("pwrd@0.8", 400)
    assert m.o_va_lich("that_v2_2chieu_gx", "tat_w40") == ("tat_w40@1", 0)
    assert m.o_va_lich("that_v2_2chieu_gx_nghe50", "pwrd1000") == ("pwrd1000@0.5", 0)
    assert m.o_va_lich("that_v2_2chieu_gx_nuoi400", "pwr") == ("pwr", 400)


def test_thieu_luot_thi_bao_loi(m):
    d = pd.DataFrame(dong("khong", 0, 1.0, (1, 1, 1, 1)) + dong("pwr", 0, 1.0, (1, 1, 1, 1))[:3])
    with pytest.raises(ValueError, match="thiếu"):
        m.kiem_du(d)

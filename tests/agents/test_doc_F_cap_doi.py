"""So từng cặp biện pháp trên lưới 30 kịch bản khi kẻ tấn công chọn cỡ tường."""
import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

THU_MUC = Path(__file__).resolve().parents[2] / "ket_qua" / "gd2"


@pytest.fixture(scope="module")
def m():
    sys.path.insert(0, str(THU_MUC))
    try:
        s = importlib.util.spec_from_file_location("doc_F_cap_doi", THU_MUC / "doc_F_cap_doi.py")
        mod = importlib.util.module_from_spec(s)
        s.loader.exec_module(mod)
        return mod
    finally:
        sys.path.remove(str(THU_MUC))


def bang(o: dict) -> pd.DataFrame:
    """o: (kịch bản, biện pháp, cỡ tường, seed) → (lt, loss)."""
    return pd.DataFrame([(k, b, c, s, lt, loss) for (k, b, c, s), (lt, loss) in o.items()],
                        columns=["scenario_id", "bp", "m_LA", "seed", "lt", "loss"])


def test_chon_o_nua_nay_do_o_nua_kia_roi_doi_vai(m):
    x = bang({("a", "khong", 0.5, 0): (10, 1), ("a", "khong", 1.0, 0): (20, 2),
              ("a", "khong", 0.5, 1): (30, 3), ("a", "khong", 1.0, 1): (4, 4)})
    r = m.cheo(x)
    assert r.loc[("a", "khong"), "lt"] == pytest.approx((4 + 10) / 2)
    assert r.loc[("a", "khong"), "loss"] == pytest.approx((4 + 1) / 2)


def test_chenh_la_diem_phan_tram_cua_tong_khong_phong_thu(m):
    o = {}
    for k, x, y in (("a", 40, 50), ("b", 90, 70)):
        for s in (0, 1):
            o |= {(k, "khong", 1.0, s): (100, 100), (k, "pwr", 1.0, s): (x, x), (k, "cap05", 1.0, s): (y, y)}
    c = m.chenh(m.cheo(bang(o)), "pwr", "cap05", "lt")
    assert c["chenh"] == pytest.approx(100 * ((50 - 40) + (70 - 90)) / 200)
    assert c["hon"] == 1 and c["n"] == 2
    assert c["lo"] == pytest.approx(-20) and c["hi"] == pytest.approx(10)


def test_thieu_kich_ban_thi_bao_loi(m):
    o = {("a", b, 1.0, s): (1, 1) for b in ("khong", "pwr", "cap05") for s in (0, 1)}
    o |= {("b", b, 1.0, s): (1, 1) for b in ("khong", "pwr") for s in (0, 1)}
    with pytest.raises(ValueError):
        m.chenh(m.cheo(bang(o)), "pwr", "cap05", "lt")


def test_mot_seed_thi_bao_loi(m):
    with pytest.raises(ValueError):
        m.cheo(bang({("a", "khong", 1.0, 0): (1, 1)}))

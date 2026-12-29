"""Đọc nhóm D: ví nạn nhân to nhỏ như vụ thật so với mười ví bằng nhau, cùng tỉ lệ nghe, cùng cách chọn của kẻ tấn công."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

D = Path(__file__).parents[2] / "ket_qua/gd2"


@pytest.fixture(scope="module")
def m():
    sp = importlib.util.spec_from_file_location("doc_vi_to_nho", D / "doc_vi_to_nho.py")
    x = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(x)
    return x


def bang(khong, tat, co):
    return pd.DataFrame({"khong": khong, "tat_thuong": tat, "pwrd@1": co}, index=range(len(khong)), dtype=float)


def test_ten_kieu_bo_duoi_vi(m):
    assert m.o_va_lich("that_v2_2chieu_gx_e1_nuoi400_vi_nghe50", "pwrd") == ("pwrd@0.5", 400)
    assert m.o_va_lich("that_v2_2chieu_gx_vi", "tat_w40") == ("tat_w40@1", 0)
    with pytest.raises(ValueError, match="_vi"):
        m.o_va_lich("that_v2_2chieu_gx_nghe50", "pwrd")


def test_chenh_giua_hai_cach_chia_vi_dung_mau_so_rieng(m):
    """Mỗi cách chia ví có Δ không phòng thủ riêng: 200 và 100. Phần hơn bỏ thưởng là 25 và 20 điểm, chênh 5."""
    x = m.chenh(bang([100, 100], [60, 60], [35, 35]), bang([50, 50], [30, 30], [20, 20]), "pwrd@1", "tat_thuong")
    assert x["hieu"] == pytest.approx(5) and x["lo"] == pytest.approx(5) and x["hi"] == pytest.approx(5)


def test_khoang_cua_chenh_lay_mau_chung_mot_bo_vu(m):
    """Hai cách chia ví giống hệt nhau thì chênh đúng 0 ở mọi mẫu, dù từng vụ rất khác nhau."""
    P = bang([100, 10, 1], [90, 1, 0], [5, 9, 1])
    x = m.chenh(P, P, "pwrd@1", "tat_thuong")
    assert x["hieu"] == x["lo"] == x["hi"] == 0


def test_chenh_tu_choi_khac_bo_vu(m):
    with pytest.raises(ValueError, match="vụ"):
        m.chenh(bang([1, 1], [1, 1], [1, 1]), bang([1], [1], [1]), "pwrd@1", "tat_thuong")


def test_phan_von_nghe_dung_ham_cua_mo_phong(m):
    """Vụ 21 chỉ có một ví: mỗi lượt nghe hết hoặc không nghe, hai seed đo bù nhau."""
    x = m.phan_von_nghe()
    assert len(x) == 30 * 4 and set(x.seed) == {0, 1, 2, 3}
    mot = x[x.vu_goc == 21]
    assert len(mot) and (np.minimum(mot.von, 1 - mot.von) < 2e-4).all()
    doi = x[x.seed.isin((2, 3))].groupby("scenario_id").von.sum()
    assert np.allclose(doi, 1)
    assert x[(x.seed == 2) & (x.vu_goc == 16)].von.round(6).nunique() > 1, "mỗi kịch bản rút tập ví nghe riêng"

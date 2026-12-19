"""Đợt 1 của SOAT_SO_VOI_LU.md: V6 (thiệt hại mô phỏng đổi ra USD), V11 (lợi tăng thêm khi không bán gì),
V16 (thiếu thư mục lịch sử LP phải báo lỗi), V21 (mép nền khi giá sập xuống)."""
import math
from pathlib import Path

import pandas as pd
import pytest

from metrics import quy_mo_vu as qm
from metrics.tham_so_vu import MEP, ban_do, ho_so_nen
from scenarios import tai_lich_su_be
from scenarios.batch import cau_hinh_bien_the, to_hop_rq1
from scenarios.quet_gd2 import loi_nhuan_dia_chi
from scenarios.quet_vu_that import L_A_MP, vi_the_nen
from scenarios.run import run_frame


def _ts(**sua):
    return pd.DataFrame([{"vu_id": "0xaaaa_0", "huong": -1, "tick_tuong": 0, "L_A": L_A_MP * 1e18, **sua}])


def _he_so(**sua):
    return qm.he_so_usd(_ts(**sua)).iloc[0]


def test_v6_he_so_quy_doi():
    """Một token1 mô phỏng (tường 4e8, giá 1) = L_A thật / 4e8 · √giá Alpha / 10^18 USD."""
    assert _he_so() == pytest.approx(1.0)
    assert _he_so(L_A=2 * L_A_MP * 1e18) == pytest.approx(2.0)
    assert _he_so(tick_tuong=20000) == pytest.approx(1.0001 ** 10000)
    assert _he_so(tick_tuong=20000, huong=1) == pytest.approx(1.0001 ** -10000)


def test_v6_be_wbnb_khong_co_he_so_usd():
    """Ba bể của Lu lấy WBNB làm quote: hệ số ra BNB chứ không phải USD, phải để trống."""
    assert math.isnan(_he_so(vu_id="0x7d94_58046")) and math.isnan(_he_so(vu_id="0xce94_60000"))
    assert _he_so(vu_id="0x9485_-53450") == pytest.approx(1.0)


def test_v6_khop_so_do_truc_tiep_tu_vi_the():
    """Cùng một cú sập (giá sau = 0,64 giá trước), tiền quote rút ra khỏi một dải thanh khoản ở bể thật bằng số của mô
    phỏng nhân hệ số."""
    L_that, tick = 3e26, -6990
    P = 1.0001 ** -tick
    that = L_that * (math.sqrt(P) - math.sqrt(0.64 * P)) / 1e18
    sim = L_A_MP * (1 - math.sqrt(0.64))
    assert sim * _he_so(L_A=L_that, tick_tuong=tick, huong=1) == pytest.approx(that)


def test_v6_bang_them_cot_usd():
    sim = pd.DataFrame(dict(scenario_id=["VU_0xaaaa_0"] * 2 + ["VU_0xbbbb_0"] * 2, bp="khong", victim_type="adaptive",
                            seed=[0, 1] * 2, k_that=0.5, victim_loss_full=[10.0, 20.0, 1.0, 3.0]))
    that = pd.DataFrame(dict(vu_id=["0xaaaa_0", "0xbbbb_0"], n_victim=1, thiet_hai_that_usd=[30.0, 200.0], chinh_xac=True))
    ts = pd.concat([_ts(), _ts(vu_id="0xbbbb_0", L_A=100 * L_A_MP * 1e18)])
    cu, moi = qm.bang(sim, that), qm.bang(sim, that, ts)
    pd.testing.assert_frame_equal(cu, moi[list(cu.columns)])
    assert list(moi["he_so_usd"]) == pytest.approx([1.0, 100.0])
    assert list(moi["thiet_hai_sim_usd"]) == pytest.approx([15.0, 200.0])


@pytest.fixture(scope="module")
def luot_khong_kho():
    cfg = cau_hinh_bien_the(to_hop_rq1()[12], "f001")
    return run_frame({**cfg, "attacker_inventory": 0.0}, 0), run_frame(cfg, 0)


def test_v11_khong_ban_gi_thi_loi_tang_them_bang_0(luot_khong_kho):
    r = loi_nhuan_dia_chi(luot_khong_kho[0])
    assert r["dc_x_xa"] == 0.0
    assert (r["dc_excess"], r["dc_ban_thang"], r["dc_lai_ban_thang"]) == (0.0, 0.0, 0.0)
    assert r["dc_loi_them"] == r["dc_lai_tan_cong"]


def test_v11_chua_rut_tuong_thi_van_nan(luot_khong_kho):
    """Lượt thiếu dữ liệu (kẻ tấn công chưa rút) không được hóa thành số 0."""
    df = luot_khong_kho[0]
    meta = df.attrs["meta"]
    cat = df[~((df.owner == "attacker:0") & (df.kind == "burn"))].copy()
    cat.attrs["meta"] = {**meta, "t_rut": None}
    assert math.isnan(loi_nhuan_dia_chi(cat)["dc_excess"])
    co = loi_nhuan_dia_chi(luot_khong_kho[1])
    assert co["dc_x_xa"] > 0 and co["dc_excess"] > 0


def test_v16_thieu_thu_muc_lich_su_thi_bao_loi(tmp_path):
    with pytest.raises(FileNotFoundError, match="lich_su"):
        tai_lich_su_be.doc_lich_su("0xabcdef1234", 10, goc=tmp_path / "lich_su")
    (tmp_path / "lich_su").mkdir()
    assert tai_lich_su_be.doc_lich_su("0xabcdef1234", 10, goc=tmp_path / "lich_su").empty


_GOC = Path(__file__).resolve().parents[2]
_LICH_SU = [_GOC / "ket_qua" / "that" / "lich_su", _GOC.parents[1] / "04_Simulator" / "ket_qua" / "that" / "lich_su"]


@pytest.mark.skipif(not any(p.exists() for p in _LICH_SU), reason="thiếu lịch sử LP")
def test_v16_mac_dinh_tim_dung_cho_du_chay_o_thu_muc_nao(tmp_path, monkeypatch):
    """Mặc định lấy bản trong journal_sim, không có thì bản đóng băng ở 04_Simulator; không theo thư mục đang đứng."""
    monkeypatch.chdir(tmp_path)
    d = tai_lich_su_be.doc_lich_su("0x7d94b911", 10 ** 12)
    assert len(d) > 100


def _nen(lo, hi, L=7.0):
    return ban_do(pd.DataFrame([dict(block=1, kind="mint", tick_lower=lo, tick_upper=hi, L=L)]), 5, bo=(100, 101))


def test_v21_vi_the_sat_duoi_tuong_nam_o_dai_dau_phia_xa():
    """Tường [100, 101), giá sập xuống: mô phỏng đặt phía xả ngay dưới tick tường, tick tường thuộc phía kia."""
    xa, kia = ho_so_nen(*_nen(90, 100), 100, -1, mep_dung=True)
    assert xa[0] == pytest.approx(7.0) and xa[1:] == [0.0] * (len(MEP) - 2) and kia == [0.0] * (len(MEP) - 1)
    xa, kia = ho_so_nen(*_nen(100, 110), 100, -1, mep_dung=True)
    assert kia[0] == pytest.approx(7.0) and xa == [0.0] * (len(MEP) - 1)


def test_v21_sap_len_giu_nguyen_va_mac_dinh_nhu_cu():
    """Sập theo chiều tick tăng: tường [100, 101), phía xả bắt đầu ở 101. Không bật mep_dung thì như cũ."""
    for lo, hi in ((90, 101), (101, 111), (95, 130)):
        assert ho_so_nen(*_nen(lo, hi), 100, 1, mep_dung=True) == ho_so_nen(*_nen(lo, hi), 100, 1)
    assert ho_so_nen(*_nen(101, 111), 100, 1)[0][0] == pytest.approx(7.0)
    assert ho_so_nen(*_nen(90, 100), 100, -1)[0][0] < 7.0


@pytest.mark.parametrize("huong", [1, -1])
def test_v21_dung_lai_vi_the_mo_phong_khop_ban_do_that(huong):
    """Nền đo rồi dựng lại ở mô phỏng (tường [0, 1), xả xuống): thanh khoản sát hai bên tường bằng bể thật."""
    d = pd.DataFrame([dict(block=1, kind="mint", tick_lower=100 - 10, tick_upper=100, L=3.0),
                      dict(block=1, kind="mint", tick_lower=101, tick_upper=111, L=5.0),
                      dict(block=1, kind="mint", tick_lower=100, tick_upper=101, L=2.0)])
    mep, L = ban_do(d, 5)
    xa, kia = ho_so_nen(mep, L, 100, huong, mep_dung=True)
    vt = vi_the_nen(MEP, xa, kia, 1.0)
    tai = lambda tick: sum(x for lo, hi, x in vt if lo <= tick < hi)
    assert tai(-1) == pytest.approx(3.0 if huong < 0 else 5.0)

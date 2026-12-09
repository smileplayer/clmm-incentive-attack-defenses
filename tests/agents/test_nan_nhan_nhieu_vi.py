"""Nạn nhân thích nghi nhiều ví theo dữ liệu thật (09/12).

Ngoài đời mỗi vụ có khoảng 10 ví nhỏ đặt một tick ở tường, vào rải rác suốt đời tường, mỗi ví một ngân sách (16 vụ,
268 ví; `05_cai_tien_maybe/kiem_tac_nhan/nan_nhan_that.py`). Bản sửa:
- giờ vào: t_m + round(u·(t_0 − t_m)), u lấy mẫu từ phân phối thật của (giờ vào − t_m)/(t_b − t_m), mỗi vụ trọng số như nhau;
  cùng (kịch bản, seed) thì cùng giờ vào ở mọi biện pháp và ở lượt không kẻ tấn công, để so ghép cặp;
- ngân sách: trần L mỗi ví = L* Lemma 4 của một nạn nhân toàn tri (theo c_V gốc, không theo biện pháp) chia số ví, nên tổng
  không vượt mức một nạn nhân đơn của lưới cũ;
- tắt cờ thì mọi thứ như cũ (t_vao = t_m + victim_delay·(k + 1), không trần).
"""
import math

import numpy as np
import pytest

from agents.victim import U_VAO_THAT, VictimThichNghi, VictimToanTri, l_v_sao, mau_u_vao
from scenarios import quet_gd2
from scenarios.run import gio_vao_nan_nhan, run_frame, tran_L_nan_nhan
from tests.agents.test_arb_victim import F, ThiTruongCoDinh, be_co_tuong
from tests.agents.test_run import cfg_nho


def test_bang_u_vao_that():
    u = np.asarray(U_VAO_THAT)
    assert len(u) == 21 and u[0] == 0.0 and u[-1] == 1.0
    assert (np.diff(u) >= 0).all()
    assert u[10] == pytest.approx(0.393, abs=1e-3)
    assert u[5] == pytest.approx(0.144, abs=1e-3) and u[15] == pytest.approx(0.701, abs=1e-3)


def test_mau_u_vao_theo_phan_phoi_that():
    u = mau_u_vao(np.random.default_rng(0), 20000)
    assert len(u) == 20000 and (u >= 0).all() and (u <= 1).all()
    q = np.array([0.25, 0.5, 0.75])
    assert np.quantile(u, q) == pytest.approx(np.interp(q, np.linspace(0, 1, 21), U_VAO_THAT), abs=0.02)


def test_gio_vao_mac_dinh_nhu_cu():
    cfg = cfg_nho(n_victims=3)
    assert gio_vao_nan_nhan(cfg, 0) == [cfg["t_m"] + cfg["victim_delay"] * (k + 1) for k in range(3)]


def test_gio_vao_that_trong_doi_tuong_tai_lap_va_ghep_cap():
    cfg = cfg_nho(n_victims=10, victim_vao_that=True, scenario_id="X")
    g = gio_vao_nan_nhan(cfg, 5)
    assert len(g) == 10 and g == sorted(g) and all(isinstance(x, int) for x in g)
    assert all(cfg["t_m"] <= x <= cfg["t_0"] for x in g)
    assert len(set(g)) > 3
    assert gio_vao_nan_nhan(cfg, 5) == g
    assert gio_vao_nan_nhan({**cfg, "defense": {"name": "pwrd", "H": 168, "w_min": 10, "delta": 1.0}}, 5) == g
    assert gio_vao_nan_nhan({**cfg, "khong_ke_tan_cong": True}, 5) == g
    assert gio_vao_nan_nhan(cfg, 6) != g
    assert gio_vao_nan_nhan({**cfg, "scenario_id": "Y"}, 5) != g


def test_tran_L_tat_thi_khong_co_tran():
    assert tran_L_nan_nhan(cfg_nho(n_victims=10), 1e5, 1e9) is None


def test_tran_L_bang_lemma4_chia_so_vi_va_khong_theo_bien_phap():
    cfg = cfg_nho(n_victims=10, victim_tran_lemma4=True)
    V, L_A = 3e5, 2e9
    ky_vong = l_v_sao(cfg["fee"], V, L_A, cfg["c_V"]) / 10
    assert ky_vong > 0
    assert tran_L_nan_nhan(cfg, V, L_A) == pytest.approx(ky_vong, rel=1e-12)
    assert tran_L_nan_nhan({**cfg, "defense": {"name": "warn", "he_so": 4.0}}, V, L_A) == pytest.approx(ky_vong, rel=1e-12)


def _vic(lop, **kw):
    Q, c_V = 1e5, 1e-6
    L_A = F * Q / (4 * c_V)
    pool, tt = be_co_tuong(L_A), ThiTruongCoDinh(1.0)
    vic = VictimToanTri("victim:0", V=Q, c_V=c_V, **kw) if lop == "toan_tri" else None
    return pool, tt, vic, L_A


def test_tran_chan_muc_tieu_lemma4():
    pool, tt, vic, L_A = _vic("toan_tri", L_tran=None)
    pool2, _, vic2, _ = _vic("toan_tri", L_tran=0.3 * (F * 1e5 / (4 * 1e-6)))
    for t in range(5):
        vic.act(t, pool, tt)
        vic2.act(t, pool2, tt)
    assert vic.L_hien_tai(pool) / L_A == pytest.approx(1.0, rel=0.01)
    assert vic2.L_hien_tai(pool2) / L_A == pytest.approx(0.3, rel=1e-9)


def test_tran_lon_hon_muc_tieu_thi_nhu_cu():
    pool, tt, vic, L_A = _vic("toan_tri", L_tran=5 * (F * 1e5 / (4 * 1e-6)))
    for t in range(5):
        vic.act(t, pool, tt)
    assert vic.L_hien_tai(pool) / L_A == pytest.approx(1.0, rel=0.01)


def test_thich_nghi_nhan_tran():
    v = VictimThichNghi("victim:0", c_V=1e-6, L_tran=123.0)
    assert v.L_tran == 123.0
    assert VictimThichNghi("victim:1", c_V=1e-6).L_tran is None


@pytest.fixture(scope="module")
def df_nhieu_vi():
    cfg = cfg_nho(n_victims=10, victim_type="adaptive", victim_vao_that=True, victim_tran_lemma4=True,
                  scenario_id="NN")
    return cfg, run_frame(cfg, 0)


def test_chay_nhieu_vi_vao_dung_gio_va_khong_vuot_tran(df_nhieu_vi):
    cfg, df = df_nhieu_vi
    g = gio_vao_nan_nhan(cfg, 0)
    v = df[df.role == "victim"]
    mint = v[v.kind == "mint"]
    assert mint.owner.nunique() >= 2
    for owner, d in mint.groupby("owner"):
        k = int(owner.split(":")[1])
        assert d.t.min() >= g[k]
    tran = tran_L_nan_nhan(cfg, df.attrs["meta"]["V_ky_vong"], cfg["L_A"])
    rong = v[v.kind == "mint"].groupby("owner").liquidity.sum() - v[v.kind == "burn"].groupby("owner").liquidity.sum().reindex(
        v[v.kind == "mint"].owner.unique(), fill_value=0.0)
    assert (rong <= tran * (1 + 1e-9)).all()
    assert df.attrs["meta"]["victim_t_vao"] == g


def test_che_do_tdsc_nn():
    viec = quet_gd2.danh_sach_viec("tdsc_nn", seeds=2)
    goc = quet_gd2.danh_sach_viec("tdsc", seeds=2)
    bang = quet_gd2.BIEN_PHAP_TDSC_NN
    assert list(bang) == ["khong", "cap50", "warn40", "pwr", "pwrd", "pwrd15"]
    assert bang["pwrd15"] == dict(quet_gd2.BIEN_PHAP_TDSC["pwrd"], he_so=1.5)
    assert {v[1] for v in viec} == set(bang) and {v[2] for v in viec} == {"adaptive"}
    for vu, bp, vt, sd, fs, bg, ex in viec:
        assert bg == bang and fs is None
        co = ex["cot"]["ke_tan_cong"] == 1
        assert ex["cfg"] == {"khong_ke_tan_cong": not co, "bg_tuoi_dau": 720, "pwr_bong": True, "n_victims": 10,
                             "victim_vao_that": True, "victim_tran_lemma4": True}
    assert {v[0]["id"] for v in viec} == {v[0]["id"] for v in goc}
    assert len(viec) == len({v[0]["id"] for v in goc}) * len(bang) * 2 * 2
    assert quet_gd2.file_tdsc_nn("f001_sau045_that") == "ket_qua/gd2/tomtat_tdsc_nn_f001_sau045_that.csv"
    assert "tdsc_nn" in quet_gd2.TDSC_CHE_DO


def test_tran_ngan_sach_khong_doi_khi_ha_tran_thuong():
    """Ngân sách là của ví, không theo biện pháp: hạ trần thưởng (cap50 làm Q hiệu lực còn một nửa) không được kéo trần
    L mỗi ví xuống. Lỗi 09/12: trần tính từ V kỳ vọng sau khi hạ Q, ra 0, nên dưới cap50 không ví nào vào."""
    from scenarios.quet_gd2 import BIEN_PHAP
    cfg = cfg_nho(n_victims=10, victim_type="adaptive", victim_vao_that=True, victim_tran_lemma4=True, scenario_id="NN")
    tran = {}
    for ten, bp in (("khong", None), ("cap50", BIEN_PHAP["cap50"])):
        meta = run_frame({**cfg, "defense": bp}, 0).attrs["meta"]
        tran[ten] = meta["victim_L_tran"]
    assert tran["khong"] > 0
    assert tran["cap50"] == pytest.approx(tran["khong"], rel=1e-12)

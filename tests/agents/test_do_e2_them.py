"""Số đo thêm cho E2 bài TDSC (experiment_keys.md):
- obsRet*: phí trong tick của tường trên cửa sổ nạn nhân đọc (từ lúc tường có mặt đến trước bước rút), có / không phòng
  thủ → meta `phi_tuong`;
- rewSavedPwrManuf: phần thưởng PWR giữ lại (σ·δ·y) do lot của tường khớp, trên tổng phần giữ lại, đo bằng luật PWR
  áp lên dòng không phòng thủ (`pwr_bong`) → meta `pwr_giu_lai`;
- wallGainShare: metric bài gốc khi bỏ nạn nhân (cùng kịch bản, seed) chia metric có nạn nhân → lượt `n_victims = 0`."""
import pytest

from scenarios.batch import cau_hinh_bien_the
from scenarios.quet_gd2 import BIEN_PHAP_TDSC
from scenarios.run import run_frame


def cfg(**k):
    return dict(cau_hinh_bien_the({"id": "E2T", "k": 0.8}, "f001"), victim_type="adaptive", bg_tuoi_dau=720, **k)


def phi_cac_swap(df, t0, t1):
    s = df[(df.kind == "swap") & (df.t >= t0) & (df.t < t1)]
    return float(s.fee1.fillna(0).sum() + (s.fee0.fillna(0) * s.sqrt_price_after ** 2).sum())


def test_phi_tuong_trong_cua_so_tuong_dung():
    df = run_frame(cfg(), seed=0)
    m = df.attrs["meta"]
    assert m["phi_tuong"] > 0
    assert m["phi_tuong"] <= phi_cac_swap(df, m["t_m"], m["t_rut"]) * 1.01


def test_phi_tuong_rong_khi_khong_co_tuong():
    assert run_frame(cfg(khong_ke_tan_cong=True), seed=0).attrs["meta"]["phi_tuong"] is None


def test_pwr_giu_lai_trong_luot_pwr():
    # dưới PWR farmer gần như ngừng mua vào tường (σ(1 − k) < f) nên phần giữ lại thật có thể ≈ 0; chỉ kiểm sổ sách
    a = run_frame(cfg(defense=BIEN_PHAP_TDSC["pwr"]), seed=0)
    g = a.attrs["meta"]["pwr_giu_lai"]
    assert g["bong"] is False and 0 <= g["tuong"] <= g["tong"]
    sw = a[a.kind == "swap"].set_index(["t", "seq"])
    v_tru_e = sum(float(sw.loc[(t, seq), "amount1"]) - e for ds in a.attrs["meta"]["pwr_ghi"].values()
                  for t, seq, e in ds)
    assert g["tong"] == pytest.approx(v_tru_e, rel=1e-9, abs=1e-9)
    assert run_frame(cfg(), seed=0).attrs["meta"]["pwr_giu_lai"] is None


def test_pwr_bong_tren_luong_khong_phong_thu():
    # rewSavedPwrManuf đo trên dòng không phòng thủ: luật PWR áp lên đúng các swap đó, phần y do lot tường khớp
    g = run_frame(cfg(pwr_bong=True), seed=0).attrs["meta"]["pwr_giu_lai"]
    assert g["bong"] is True and 0 < g["tuong"] < g["tong"]  # nạn nhân một tick cũng là lot trẻ-hẹp


def test_khong_nan_nhan_thi_moi_phan_giu_lai_la_cua_tuong():
    g = run_frame(cfg(pwr_bong=True, n_victims=0), seed=0).attrs["meta"]["pwr_giu_lai"]
    assert g["tuong"] == pytest.approx(g["tong"], rel=1e-12) and g["tong"] > 0


def test_luot_bo_nan_nhan_chay_duoc():
    df = run_frame(cfg(n_victims=0), seed=0)
    assert not (df.role == "victim").any()
    assert df.attrs["meta"]["t_rut"] is not None

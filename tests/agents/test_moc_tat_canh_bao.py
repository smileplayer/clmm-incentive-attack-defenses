"""Mốc so sánh "tắt hẳn thưởng + cảnh báo luôn bật" (`tat_w40`, `tat_w15`) và PWR+D với hệ số cảnh báo 1,5 (`pwrd15`).

Yêu cầu: khóa `canh_bao` của biện pháp trần nhân chi phí vốn mà nạn nhân cảm nhận, giống `warn`; ba tên này chỉ chạy khi gọi tên, trên
đúng các lượt mà `khong` chạy; lưới tác nhân sát thật có đủ ba tên."""
import pytest

from defenses.tran_dong import c_V_hieu_luc
from scenarios import quet_gd2, quet_tn_that
from scenarios.batch import cau_hinh_bien_the, to_hop_rq1
from scenarios.run import run_frame

TAT = {"name": "cap", "ty_le": 0.0}
MOC = {"tat_w40": {**TAT, "canh_bao": 4.0}, "tat_w15": {**TAT, "canh_bao": 1.5},
       "pwrd15": {**quet_gd2.BIEN_PHAP_TDSC["pwrd"], "he_so": 1.5}}


def test_canh_bao_nhan_chi_phi_von():
    assert c_V_hieu_luc(10.0, MOC["tat_w40"]) == 40.0 and c_V_hieu_luc(10.0, MOC["tat_w15"]) == 15.0
    assert c_V_hieu_luc(10.0, TAT) == 10.0 and c_V_hieu_luc(10.0, None) == 10.0
    assert c_V_hieu_luc(10.0, {"name": "warn", "he_so": 4.0}) == 40.0


@pytest.fixture
def ghi(monkeypatch):
    ds = []

    def gia(vu, bp, vt, sd, fs=None, bang=None, bien_the="goc", cfg_them=None, cot_them=None):
        ds.append(((vu["id"], vu.get("_m_LA"), vt, sd), bp, bang[bp], cfg_them or {}))
        return {"scenario_id": vu["id"], "m_LA": vu.get("_m_LA", 1.0), "bp": bp, "victim_type": vt, "seed": sd,
                "k_thuc": vu.get("k", 0), "farm_share": 0.0, **(cot_them or {})}
    monkeypatch.setattr(quet_gd2, "dong_ket_qua", gia)
    return ds


@pytest.mark.parametrize("che", [{"F": True}, {"F_pwr": True}, {"tdsc": True}])
def test_chay_dung_cac_luot_cua_khong_khi_goi_ten(tmp_path, ghi, che):
    ten = [b for b in MOC if b != "pwrd15" or "F" not in che]
    quet_gd2.chay(1, tmp_path / "a.csv", nhanh=True, bien_the="f001", bp=["khong", *ten], **che)
    o = {b: sorted((k for k, bp, *_ in ghi if bp == b), key=str) for b in ("khong", *ten)}
    assert o["khong"] and all(o[b] == o["khong"] for b in ten)
    assert all(cau == MOC[bp] for _, bp, cau, _ in ghi if bp in MOC)
    assert all(cfg.get("bg_tuoi_dau") == 720 for _, bp, _, cfg in ghi if bp == "pwrd15")


def test_luoi_F_tu_choi_pwrd15_vi_nen_chua_co_tuoi(tmp_path, ghi):
    """Lưới `--F` không đặt tuổi cho thanh khoản nền, nên cờ của PWR+D so với phần già bằng 0; phải chạy qua `--F_pwr`."""
    with pytest.raises(ValueError, match="pwrd15"):
        quet_gd2.chay(1, tmp_path / "a.csv", nhanh=True, bien_the="f001", F=True, bp=["khong", "pwrd15"])


def test_khong_goi_ten_thi_khong_chay(tmp_path, ghi):
    quet_gd2.chay(1, tmp_path / "a.csv", nhanh=True, bien_the="f001", F=True)
    assert ghi and not set(MOC) & {bp for _, bp, *_ in ghi}


def test_luoi_sat_that_co_du_ba_moc():
    assert set(MOC) <= set(quet_tn_that.BP) and all(quet_tn_that.BANG[b] == MOC[b] for b in MOC)


def test_nan_nhan_that_su_nap_it_hon():
    vu = next(v for v in to_hop_rq1() if v["id"] == "L27_12")
    c = cau_hinh_bien_the(vu, "f001_sau045_that_s5")
    c["L_A"] *= 0.05
    L = {t: sum(run_frame(dict(c, victim_type="adaptive", defense=d), 0).query("role == 'victim' and kind == 'mint'").liquidity.astype(float))
         for t, d in (("tat", TAT), ("w15", MOC["tat_w15"]), ("w40", MOC["tat_w40"]))}
    assert L["tat"] > L["w15"] > L["w40"] >= 0

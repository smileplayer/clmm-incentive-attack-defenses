"""Mốc "tắt hẳn thưởng" ở lưới của bài (`scenarios.quet_gd2`): chỉ có khi gọi tên qua `--bp`, cùng ô và cùng cấu hình với lượt không phòng thủ."""
import pandas as pd
import pytest

from scenarios import quet_gd2

CHE = [{"tdsc": True}, {"F": True}, {"F_pwr": True}]


@pytest.fixture
def ghi(monkeypatch):
    nhan = []

    def gia(vu, bp, vt, sd, fs, bang, bien_the, cfg_them=None, cot_them=None):
        nhan.append(((vu["id"], vu.get("_m_LA"), vt, sd, fs, tuple(sorted((cfg_them or {}).items())), tuple(sorted((cot_them or {}).items()))),
                     bp, bang[bp]))
        return {"scenario_id": vu["id"], "bp": bp, "victim_type": vt, "seed": sd, "m_LA": vu.get("_m_LA", 1.0), **(cot_them or {})}

    monkeypatch.setattr(quet_gd2, "dong_ket_qua", gia)
    return nhan


@pytest.mark.parametrize("che", CHE)
def test_cung_o_voi_luot_khong_phong_thu(tmp_path, ghi, che):
    quet_gd2.chay(1, tmp_path / "a.csv", nhanh=True, bien_the="f001", bp=["khong", "tat_thuong"], **che)
    o = {b: sorted((k for k, bp, _ in ghi if bp == b), key=str) for b in ("khong", "tat_thuong")}
    assert o["khong"] and o["khong"] == o["tat_thuong"]
    assert all(cau == {"name": "cap", "ty_le": 0.0} for _, bp, cau in ghi if bp == "tat_thuong")


@pytest.mark.parametrize("che", CHE)
def test_khong_goi_ten_thi_khong_chay(tmp_path, ghi, che):
    quet_gd2.chay(1, tmp_path / "a.csv", nhanh=True, bien_the="f001", **che)
    assert ghi and "tat_thuong" not in {bp for _, bp, _ in ghi}


def test_chay_mot_minh_va_noi_tiep(tmp_path, ghi):
    out = tmp_path / "a.csv"
    for _ in range(2):
        quet_gd2.chay(1, out, nhanh=True, bien_the="f001", F=True, bp=["tat_thuong"])
    assert {bp for _, bp, _ in ghi} == {"tat_thuong"} and len(ghi) == len({k for k, _, _ in ghi})


def test_luoi_ne_chi_nhan_tat_thuong_khi_goi_ten(tmp_path):
    """Mốc tắt thưởng của Table 3: cùng kịch bản, nạn nhân, seed và cỡ tường với lượt không phòng thủ, không ghép với kiểu né nào."""
    co = ["--ne", "--nhanh", "--bien_the", "f001", "--seeds", "1"]
    quet_gd2.main([*co, "--bp", "khong,tat_thuong", "--out", str(tmp_path / "a.csv")])
    d = pd.read_csv(tmp_path / "a.csv")
    k = ["scenario_id", "victim_type", "seed", "m_LA", "ne"]
    a, b = (d[d.bp == x].sort_values(k).reset_index(drop=True) for x in ("khong", "tat_thuong"))
    assert len(a) and a[k].equals(b[k]) and set(b["ne"]) == {"khong_ne"}
    assert (b.subsidy_paid == 0).all() and (a.subsidy_paid > 0).any()


def test_luoi_ne_khong_goi_ten_thi_van_39_cap():
    assert len(quet_gd2.CAP_NE) == 39 and "tat_thuong" not in {bp for _, bp in quet_gd2.CAP_NE}


@pytest.mark.parametrize("bp", ["tat_w40", "pwrd15"])
def test_luoi_ne_khong_nhan_moc_khac(tmp_path, ghi, bp):
    with pytest.raises(ValueError, match=bp):
        quet_gd2.chay(1, tmp_path / "a.csv", nhanh=True, bien_the="f001", ne=True, bp=[bp])

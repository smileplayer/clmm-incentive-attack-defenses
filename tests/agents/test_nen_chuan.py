"""Nền chuẩn: lệnh không nêu cờ nền nào thì dùng bộ cờ của bài; nêu bất kỳ cờ nền nào thì chạy đúng như viết; --nen cu là mặc định trước đây.
Đầu ra mong đợi lấy từ chính lệnh viết đủ cờ, nên test không chép lại bộ cờ của code."""
import runpy
import sys

import pytest

from scenarios import quet_gd2, quet_rho, quet_tn_that, quet_vu_that, tim_kiem_tan_cong as tk

BT = "f001_sau045_that_s5"
DU = ["--c_V_gop", "--arb_truoc", "--farmer_hai_chieu", "--gia_ngoai_luc_xa", "--bien_the", BT]
DU_VU = ["--min", "--tham_so", "swap", "--c_V_gop", "--theo_lu", "--dong_sau", "--pwr", "--tuong_that", "--moc_ben", "--nen_truoc",
         "--farmer_hai_chieu", "--thuong_5_phi", "--gia_ngoai_luc_xa"]
CHE_CHUAN = ["--F_pwr", "--ne", "--tdsc", "--tdsc_wid", "--tdsc_H", "--tdsc_heso", "--tdsc_nn", "--F_wid", "--tuong_cu"]
CHE_CU = [[], ["--V"], ["--farm"], ["--luoi"], ["--k_nho"], ["--phat"], ["--luat", "ewma72"], ["--phat_b7"], ["--moi_gio"], ["--tdsc_cu"]]


@pytest.fixture
def goi(monkeypatch):
    """goi(mô đun, tham số) = mọi thứ `chay` nhận được."""
    def f(mod, argv):
        bat = []
        monkeypatch.setattr(mod, "chay", lambda *a, **k: bat.append((a, k)))
        mod.main(list(argv))
        return bat[0]
    return f


@pytest.mark.parametrize("che", CHE_CHUAN)
def test_gd2_lenh_ngan_nhu_lenh_day_du(goi, che):
    ngan, du = goi(quet_gd2, [che]), goi(quet_gd2, [che, *DU])
    assert ngan == du
    assert ngan[0][1].name.endswith(f"{BT}_cVgop_at_2chieu_gx.csv")


def test_gd2_F_ra_dung_file_v5(goi):
    assert goi(quet_gd2, ["--F"]) == goi(quet_gd2, ["--F", "--phien", "v5", *DU])
    assert goi(quet_gd2, ["--F", "--phien", "v4"]) == goi(quet_gd2, ["--F", "--phien", "v4", *DU])
    assert goi(quet_gd2, ["--F", *DU])[0][1].name == f"tomtat_F_{BT}_v4_cVgop_at_2chieu_gx.csv"


def test_gd2_co_do_nhay_cong_them_tren_nen_chuan(goi):
    for them in (["--victim_cung_e1"], ["--farmer_khu_hoi", "--arb_theo_phi"], ["--tu_quay4"], ["--nhanh"], ["--bp", "khong,pwrd", "--seeds", "2"]):
        assert goi(quet_gd2, ["--F_pwr", *them]) == goi(quet_gd2, ["--F_pwr", *DU, *them]), them


@pytest.mark.parametrize("co, ten", [(["--c_V_gop"], "tomtat_Fpwr_f001_cVgop.csv"), (["--arb_truoc"], "tomtat_Fpwr_f001_at.csv"),
                                     (["--bien_the", "f001"], "tomtat_Fpwr_f001.csv"),
                                     (["--gia_ngoai_luc_xa", "--bien_the", "f001_sau045_that"], "tomtat_Fpwr_f001_sau045_that_gx.csv")])
def test_gd2_neu_co_nen_thi_chay_dung_nhu_viet(goi, co, ten):
    a, k = goi(quet_gd2, ["--F_pwr", *co])
    assert a[1].name == ten and k["arb_truoc"] == ("--arb_truoc" in co)


@pytest.mark.parametrize("che", CHE_CHUAN + ["--F"])
def test_gd2_nen_cu(goi, che):
    a, k = goi(quet_gd2, [che, "--nen", "cu"])
    assert a[6] == ("goc" if che == "--F" else "f001") and k["them_co"] == () and not k["arb_truoc"]
    assert "cVgop" not in a[1].name and "_v5" not in a[1].name


@pytest.mark.parametrize("che", CHE_CU, ids=lambda c: "_".join(c) or "rq2")
def test_gd2_che_do_khac_khong_doi(goi, che):
    a, k = goi(quet_gd2, che)
    assert (a, k) == goi(quet_gd2, [*che, "--nen", "cu"])
    assert k["them_co"] == () and "cVgop" not in a[1].name and a[6] in ("goc", "f001")
    with pytest.raises(SystemExit):
        quet_gd2.main([*che, "--nen", "chuan"])


def test_nen_chuan_neu_ro_thi_chi_doi_co_duoc_neu(goi):
    ngan = goi(quet_gd2, ["--F_pwr", "--nen", "chuan", "--bien_the", "f001_sau045_that"])
    assert ngan == goi(quet_gd2, ["--F_pwr", *DU[:-1], "f001_sau045_that"])


@pytest.mark.parametrize("kg", ["ngan", "dai"])
def test_hop_den(goi, tmp_path, kg):
    co = ["--khong_gian", kg, "--thu_muc", str(tmp_path)]
    assert goi(tk, co) == goi(tk, [*co, *DU])
    a, k = goi(tk, [*co, "--c_V_gop", "--bien_the", "f001"])
    assert a[2] == f"_{kg}_f001_cVgop" and "them_co" not in k
    with pytest.raises(SystemExit):
        tk.main([*co, "--nen", "cu"])


def test_hop_den_khong_gian_cu_khong_doi(goi, tmp_path):
    a, k = goi(tk, ["--thu_muc", str(tmp_path)])
    assert a[2] == "" and not k["c_V_gop"] and not k["arb_truoc"] and "bien_the" not in k


def test_vu_that(goi):
    assert goi(quet_vu_that, []) == goi(quet_vu_that, DU_VU)
    assert goi(quet_vu_that, ["--seeds", "2", "--bp", "khong"]) == goi(quet_vu_that, [*DU_VU, "--seeds", "2", "--bp", "khong"])
    assert goi(quet_vu_that, ["--nen", "cu"])[0][1].name == "kich_ban_vu.csv"
    assert goi(quet_vu_that, ["--tham_so", "cu"]) == goi(quet_vu_that, ["--nen", "cu"])
    assert goi(quet_vu_that, ["--min", "--tham_so", "swap"])[0][1].name == "kich_ban_vu_min_swap.csv"


def test_tac_nhan_that(goi):
    # nền chuẩn có file riêng; tomtat_tn_that_f001... là lưới kiểu `that` cũ, ghi nối vào đó là trộn hai cấu hình
    rieng = "ket_qua/gd2/tomtat_tn_that_v2_2chieu_gx_f001_sau045_that_cVgop_at.csv"
    assert goi(quet_tn_that, []) == goi(quet_tn_that, ["--kieu", "that_v2_2chieu_gx", "--out", rieng])
    assert goi(quet_tn_that, ["--nen", "cu"]) == goi(quet_tn_that, ["--kieu", ",".join(quet_tn_that.KIEU_MAC_DINH)])


def test_rho(goi):
    assert goi(quet_rho, []) == goi(quet_rho, DU)
    assert goi(quet_rho, ["--nhanh", "--victim_chi_nap"]) == goi(quet_rho, [*DU, "--nhanh", "--victim_chi_nap"])
    a, k = goi(quet_rho, ["--nen", "cu"])
    assert a[0].name == "quet_rho_f001.csv" and k["bien_the"] == "f001" and not k["c_V_gop"]
    assert goi(quet_rho, ["--bien_the", "f001"]) == (a, k)


def test_in_ra_nen_dang_dung(goi, capsys):
    goi(quet_gd2, ["--F_pwr"])
    ra = capsys.readouterr().out
    assert all(c in ra for c in DU)
    goi(quet_gd2, ["--F_pwr", *DU])
    assert "nền chuẩn" not in capsys.readouterr().out

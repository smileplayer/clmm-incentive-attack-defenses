"""Dòng nền theo độ sâu (03_empirical/market_dynamics): mặc định tắt; bật thì lệnh nền sau cú sập ít hơn,
trước tường gần như không đổi."""
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

VU = {"id": "NEN_TEST", "k": 0.8}


def _so_lenh_nen(df, t_tu, t_den):
    sw = df[(df.kind == "swap") & (df.owner == "bg:0")]
    return int(((sw.t >= t_tu) & (sw.t < t_den)).sum())


def test_tat_mac_dinh_trung_f001():
    a = run_frame(cau_hinh_bien_the(VU, "f001"), seed=1)
    b = run_frame(dict(cau_hinh_bien_the(VU, "f001"), bg_do_sau_beta=None), seed=1)
    assert len(a) == len(b)
    assert _so_lenh_nen(a, 0, 240) == _so_lenh_nen(b, 0, 240)


def test_do_sau_giam_lenh_nen_sau_sap():
    tong_goc = tong_sau = 0
    for s in range(4):
        goc = run_frame(cau_hinh_bien_the(VU, "f001"), seed=s)
        sau = run_frame(cau_hinh_bien_the(VU, "f001_sau100"), seed=s)
        t_rut = goc.attrs["meta"]["t_rut"]
        assert t_rut is not None
        assert abs(_so_lenh_nen(sau, 0, 48) - _so_lenh_nen(goc, 0, 48)) <= 0.1 * _so_lenh_nen(goc, 0, 48) + 2
        tong_goc += _so_lenh_nen(goc, t_rut + 1, 240)
        tong_sau += _so_lenh_nen(sau, t_rut + 1, 240)
    assert tong_sau < 0.8 * tong_goc


def test_bien_the_co_tham_so():
    assert cau_hinh_bien_the(VU, "f001_sau045")["bg_do_sau_beta"] == 0.45
    cfg = cau_hinh_bien_the(VU, "f001_sau045_that")
    assert cfg["bg_sigma"] == 1.7 and cfg["bg_do_sau_beta"] == 0.45

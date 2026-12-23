"""Vụ 16: lúc tường tạm rút, giá thật nằm ở tick khác có thanh khoản dày, còn mô phỏng giữ giá ở tick tường nên phải bù lớp đó. Vụ 22: nạn nhân
đo lúc giá rời hẳn (định nghĩa của Lu et al.), không phải lúc tường rút trước đó 331 giờ."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scenarios import quet_tn_that as tn
from scenarios import quet_vu_that as q
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

DAY = Path(q.FILE_MANH).parent
BT = "f001_sau045_that"
VU = {x["vu"]: x for x in q.vu_con_tuong("_v2")}


def _do() -> dict:
    return json.loads((DAY / "L_truoc_tuong.json").read_text(encoding="utf-8"))


def _ds(**k):
    return {v["id"][3:]: v for v in q.danh_sach_vu(1.01, True, tham_so="swap", tuong_that=True, **k)}


def test_nan_nhan_do_luc_gia_roi_han():
    d = pd.read_csv(DAY / "manh_tuong_v2.csv").drop_duplicates("vu").set_index("vu")
    assert d.s_roi[22] == pytest.approx(1.414, abs=0.005)
    assert (d.s_roi[d.tre_xa == 0] >= d.s_rut[d.tre_xa == 0] - 1e-12).all()
    for vu, x in VU.items():
        assert x["s"] == (d.s_roi[vu] if d.tre_xa[vu] > 0 else d.s_rut[vu])


def test_do_gio_gia_ngoai_tick_tuong():
    """Đối chiếu với số phiên chính đo riêng từ swap (kiem_giu.py): vụ 16 có 75/111 giờ ở ngoài, trung vị 2,11 lần tường; vụ 23 có 12 giờ."""
    d = _do()
    ngoai = {vu: [x for x in d[v["vu_id"]]["giu_ngoai"] if x is not None] for vu, v in VU.items()}
    assert all(len(d[v["vu_id"]]["giu_ngoai"]) == v["giu"] for v in VU.values())
    assert len(ngoai[16]) == pytest.approx(75, abs=2) and np.median(ngoai[16]) == pytest.approx(2.11, rel=0.1)
    assert len(ngoai[23]) == pytest.approx(12, abs=2)
    assert all(len(ngoai[vu]) <= 3 for vu in (4, 7, 8, 20, 21, 22))


def test_L_ngoai_chi_co_o_vu_co_tu_5_phan_tram_so_gio():
    assert {vu for vu, x in VU.items() if q.L_giu_ngoai(x["vu_id"]) is not None} == {16, 23}


def test_lop_luc_giu_bu_dung_phan_thieu():
    manh = [(5, 3, 1.0), (4, 0, 0.5)]
    do = [None, 2.0, 0.2, 3.0, None]
    assert q.bu_luc_giu(do, manh, 5) == pytest.approx([0.0, 0.5, 0.0, 2.5, 0.0])


@pytest.mark.parametrize("vu", [16, 23])
def test_bang_8_vu_lap_dung_gio_ngoai(vu):
    x, c, g = VU[vu], *(_ds(moc_ben=True, nen_truoc=b)[VU[vu]["vu_id"]] for b in (True, False))
    them = c["bg_vi_the"][len(g["bg_vi_the"]):]
    L = lambda ds, t: sum(L for lo, hi, L, *gio in ds if lo <= 0 < hi and ((gio + [None, None])[1] or 0) <= t and ((gio + [None])[0] is None or gio[0] > t))
    bu, t_m = q.bu_luc_giu(q.L_giu_ngoai(x["vu_id"]), x["manh"], x["giu"]), c["t_m"]
    for h, b in enumerate(bu):
        co = L(g["bg_vi_the"], t_m + h)
        assert L(them, t_m + h) == pytest.approx(max(b * c["L_A"] - co, 0.0) if b else 0.0, abs=1e-6 * c["L_A"])
    assert L(them, t_m + x["giu"]) == 0


def test_vu_khac_khong_them_lop_nao_sau_khi_dung_tuong():
    a, b = _ds(moc_ben=True, nen_truoc=True), _ds(moc_ben=True)
    for vu in (4, 7, 8, 20, 21, 22):
        ma = VU[vu]["vu_id"]
        assert all(v[3] <= a[ma]["t_m"] for v in a[ma]["bg_vi_the"][len(b[ma]["bg_vi_the"]):])


def test_tran_dong_khong_bao_o_vu_16_nhu_tren_chuoi():
    """Tỉ số c_V gộp đo lại như lúc chạy thật; để mặc định thì nạn nhân nạp gấp ba lần số đo và tự làm trần động báo."""
    from scenarios.quet_gd2 import COT_C_V_GOP, ti_so_kich_ban
    c = _ds(moc_ben=True, nen_truoc=True)[VU[16]["vu_id"]]
    them = q.cfg_chung(c, "int_nhanh", True, True, True, True)
    cfg = dict(cau_hinh_bien_the(c, "f001"), **them, victim_type="adaptive", defense={"name": "dyncap", "ty_le": 0.25})
    cfg[COT_C_V_GOP] = ti_so_kich_ban(c, "f001", them)
    df = run_frame(cfg, 0)
    assert df.attrs["meta"]["dyncap_so_buoc"] == 0
    v = df[(df.role == "victim") & df.kind.isin(["mint", "burn"]) & (df.t < c["t_0"])]
    assert (v.liquidity.astype(float) * np.where(v.kind == "mint", 1, -1)).sum() / c["L_A"] == pytest.approx(VU[16]["s"], rel=0.12)


def test_luoi_bot_day_len_o_gio_gia_ngoai():
    for v in tn.kich_ban():
        x, g = tn.vu_con_tuong(v["id"], "_v2"), cau_hinh_bien_the(v, BT)
        bot = tn.cfg_kieu(v, "that_v2", BT)["lp_bot"]
        sau = bot["L_truoc"][g["t_m"]:]
        if x["vu"] not in (16, 23):
            assert sau == []
            continue
        bu = q.bu_luc_giu(q.L_giu_ngoai(x["vu_id"]), x["manh"], x["giu"])
        assert sau == pytest.approx([max(b * g["L_A"], bot["L"]) for b in bu])

"""Khóa cfg `farm_do_sau` = {"beta", "L_ref"}: khối lượng farmer mỗi lượt nhân min(1, L/L_ref)^beta.

Trên chuỗi, ở hai bể gần trống trước khi có tường (vụ 22, 23) khối lượng tăng 225 và 131 lần khi tường lên, co giãn theo L khoảng 0,5.
Farmer mô phỏng chạy đủ trần cả khi không có tường, nên lượt "tường 1%" giữ được quá nhiều lợi tấn công.
"""
import pytest

from scenarios.batch import cau_hinh_bien_the
from scenarios.quet_tn_that import KIEU, cfg_kieu, kich_ban
from scenarios.run import run_frame

KHOA, GOC, BT = "farm_do_sau", "that_v2_2chieu_gx", "f001_sau045_that"
VU = {v["id"]: v for v in kich_ban()}


def cau(vu="L27_10", **sua):
    return dict(cau_hinh_bien_the(VU[vu], "f001"), victim_type="adaptive", **sua)


def farm_theo_gio(df):
    s = df[(df.kind == "swap") & df.owner.str.startswith("farmer")]
    return s.groupby("t").amount1.sum()


@pytest.mark.parametrize("x", [None, {"beta": 0.0, "L_ref": 1e9}])
def test_khong_co_khoa_hoac_beta_0_thi_log_nhu_cu(x):
    a, b = run_frame(cau(), 1), run_frame(cau(**{KHOA: x}), 1)
    assert a.reset_index(drop=True).equals(b.reset_index(drop=True))


def test_khoi_luong_theo_dung_do_sau():
    """Mốc đặt gấp 3 lần tường để khi tường đứng farmer vẫn bị trần theo độ sâu, không phải do trượt giá."""
    cfg = cau()
    goc = run_frame(cfg, 0)
    tran = goc[(goc.owner == "farmer:0") & (goc.kind == "swap")].amount1.max()
    L_ref, beta = 3 * cfg["L_A"], 0.45
    df = run_frame(dict(cfg, **{KHOA: {"beta": beta, "L_ref": L_ref}}), 0).reset_index(drop=True)
    i = df.index[(df.owner == "farmer:0") & (df.kind == "swap") & (df.t < cfg["t_0"])]
    khop = 0
    for k in i[1:]:
        muc = tran * min(1.0, df.liquidity_active_after[k - 1] / L_ref) ** beta
        assert df.amount1[k] <= muc * (1 + 1e-9)
        khop += df.t[k] > cfg["t_m"] and df.amount1[k] == pytest.approx(muc, rel=1e-6)
    assert khop > 80


def test_tuong_du_co_thi_khong_doi_con_be_mong_thi_it_hon():
    cfg = cau()
    goc, moi = run_frame(cfg, 0), run_frame(dict(cfg, **{KHOA: {"beta": 0.45, "L_ref": cfg["L_A"]}}), 0)
    a, b = farm_theo_gio(goc), farm_theo_gio(moi)
    day = moi[(moi.kind == "swap") & (moi.t < cfg["t_0"])].groupby("t").liquidity_active_after.min()
    day = [t for t in day.index[day >= cfg["L_A"]] if t > cfg["t_m"]]
    assert len(day) > 60 and [b[t] for t in day] == pytest.approx([a[t] for t in day], rel=1e-6)
    mong = [t for t in a.index if t < cfg["t_m"]]
    assert b.reindex(mong).fillna(0).sum() < a[mong].sum()


def test_kieu_luoi():
    vu = VU["L27_08"]
    a, b = cfg_kieu(vu, GOC, BT), cfg_kieu(vu, GOC + "_ds", BT)
    assert b.pop(KHOA) == {"beta": 0.45, "L_ref": cau_hinh_bien_the(vu, BT)["L_A"]} and a == b
    assert KIEU[GOC + "_ds_e1"] == {**KIEU[GOC + "_e1"], "farm_beta": 0.45}


def test_sai_khoa_hoac_nan_nhan_toan_tri_thi_bao_loi():
    for x in ({"beta": -1.0, "L_ref": 1.0}, {"beta": 0.5}, {"beta": 0.5, "L_ref": 0.0}, 0.45):
        with pytest.raises(ValueError, match=KHOA):
            run_frame(cau(**{KHOA: x}), 0)
    with pytest.raises(ValueError, match=KHOA):
        run_frame(dict(cau(**{KHOA: {"beta": 0.45, "L_ref": 1e9}}), victim_type="omniscient"), 0)

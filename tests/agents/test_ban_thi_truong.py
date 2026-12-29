"""Tách lệnh bán gây sập (khóa `ti_phan_ban_att` = s): kẻ tấn công bán s phần, tác nhân "bg:ban_sap" (cả thị trường) bán
phần còn lại ngay sau đó, trong cùng bước. Tổng lượng bán và đường giá không đổi; s = 1 là cách cũ, log phải trùng từng bit.
Cơ sở: ket_qua/that/ban_rong_so_can.txt (tổng lượng bán mô phỏng đúng cỡ bán ròng thật của cả bể) và
03_empirical/subgraph_analysis/ket_qua/AI_BAN_SAU_RUT.md (kẻ tấn công chỉ chiếm 0,18% lượng bán trong 72 giờ sau khi rút)."""
import hashlib
import math

import pytest

from metrics.phases import phases
from metrics.pnl import victim_loss
from scenarios.batch import cau_hinh_bien_the, to_hop_rq1
from scenarios.quet_gd2 import loi_nhuan_dia_chi
from scenarios.run import run_frame

ATT, TT = "attacker:0", "bg:ban_sap"
LU = {"het_thanh_khoan": "toi_gioi_han", "gioi_han_gia": 0.05, "gia_thiet_hai": "tu_lenh_sap"}
DONG = [[0.60, 1e-4], [0.80, 2e-4], [0.70, 5e-4]]
CHAM_DAY = {"c_A": 1.0, "c_A_ty_le": 0.30, "dump_steps": 1, "attacker_inventory": 1e7, "dong_sau_sap": DONG, **LU}


def _cfg(**k):
    return {**cau_hinh_bien_the(to_hop_rq1()[12], "f001"), "victim_type": "adaptive", **k}


def _sha(df):
    return hashlib.sha256(df.to_csv(index=False).encode()).hexdigest()


def _ban(df, chu):
    s = df[(df.owner == chu) & (df.kind == "swap") & (df.amount0 > 0)]
    if chu == ATT and df.attrs["meta"]["t_rut"] is not None:
        s = s[s.t >= df.attrs["meta"]["t_rut"]]
    return s


def _gia(df):
    return df[df.kind == "step"].groupby("t").sqrt_price_after.last()


KICH_BAN = {"het_kho": {}, "cham_day": CHAM_DAY, "engine_nguyen": {**CHAM_DAY, "engine": "int_nhanh"}}


@pytest.fixture(scope="module", params=list(KICH_BAN))
def ba_luot(request):
    them = KICH_BAN[request.param]
    return {s: run_frame(_cfg(**them, ti_phan_ban_att=s), 0) for s in (1.0, 0.25, 0.0)}


@pytest.mark.parametrize("ten", ["het_kho", "cham_day"])
def test_mac_dinh_none_va_1_giu_log_tung_bit(ten):
    goc = _sha(run_frame(_cfg(**KICH_BAN[ten]), 0))
    assert _sha(run_frame(_cfg(**KICH_BAN[ten], ti_phan_ban_att=None), 0)) == goc
    assert _sha(run_frame(_cfg(**KICH_BAN[ten], ti_phan_ban_att=1.0), 0)) == goc


def test_tong_luong_ban_giu_nguyen_va_chia_dung_ti_phan(ba_luot):
    tong = _ban(ba_luot[1.0], ATT).amount0.sum()
    assert tong > 0 and not len(_ban(ba_luot[1.0], TT))
    for s in (0.25, 0.0):
        a, b = _ban(ba_luot[s], ATT).amount0.sum(), _ban(ba_luot[s], TT).amount0.sum()
        assert a + b == pytest.approx(tong, rel=1e-6)
        assert a == pytest.approx(s * tong, rel=1e-6, abs=1e-9)


def test_gia_tung_buoc_khong_doi(ba_luot):
    g = _gia(ba_luot[1.0])
    for s in (0.25, 0.0):
        assert (_gia(ba_luot[s]) / g - 1).abs().max() < 1e-6


def test_thiet_hai_nan_nhan_khong_doi(ba_luot):
    """Lượng token nạn nhân thu về trùng. Giá định thiệt hại theo cách Lu (Σ token kia / Σ Alpha) không phụ thuộc một lệnh bị
    chia mấy lần; cách cũ `hai_gio` là trung bình giá từng lệnh theo khối lượng nên lệch nhẹ khi lệnh bị chia."""
    def mat(df):
        return victim_loss(df, phases(df)).loc["TOTAL"]
    goc, lu = mat(ba_luot[1.0]), ba_luot[1.0].attrs["meta"].get("gia_thiet_hai") == "tu_lenh_sap"
    assert goc["loss_full"] > 0
    for s in (0.25, 0.0):
        m = mat(ba_luot[s])
        for c in ("x_dep", "y_dep", "x_back", "y_back"):
            assert m[c] == pytest.approx(goc[c], rel=1e-6, abs=1e-6)
        assert m["loss_full"] == pytest.approx(goc["loss_full"], rel=1e-4 if lu else 1e-2)


def test_ke_tan_cong_ban_truoc_nen_duoc_gia_tot_hon(ba_luot):
    df = ba_luot[0.25]
    a, b = _ban(df, ATT), _ban(df, TT)
    for t in a.t.unique():
        assert a[a.t == t].seq.max() < b[b.t == t].seq.min()
    gia = lambda x: -x.amount1.sum() / x.amount0.sum()
    assert gia(a) > gia(b)


def test_khong_ban_thi_khong_co_loi_tang_them(ba_luot):
    assert loi_nhuan_dia_chi(ba_luot[0.0])["dc_excess"] == 0.0
    r1, r25 = (loi_nhuan_dia_chi(ba_luot[s]) for s in (1.0, 0.25))
    assert r25["dc_x_xa"] == pytest.approx(0.25 * r1["dc_x_xa"], rel=1e-6)
    assert math.isfinite(r25["dc_excess"]) and r25["dc_paper"] < r1["dc_paper"]


def test_nguoi_ban_la_thi_truong_khong_phai_ke_tan_cong(ba_luot):
    assert set(_ban(ba_luot[0.25], TT).role) == {"bg"}


@pytest.mark.parametrize("s", [-0.1, 1.5, float("nan"), "x"])
def test_ti_phan_la_bao_loi(s):
    with pytest.raises(ValueError, match="ti_phan_ban_att"):
        run_frame(_cfg(ti_phan_ban_att=s), 0)


def test_pwrd_chi_thay_kho_cua_rieng_ke_tan_cong(monkeypatch):
    from defenses.pld import PLD
    thay, goc = [], PLD.token0_cum

    def ghi(pool, cum, ton_kho):
        if cum == {ATT}:
            thay.append(ton_kho)
        return goc(pool, cum, ton_kho)

    monkeypatch.setattr(PLD, "token0_cum", staticmethod(ghi))
    pw = {"defense": {"name": "pwrd", "H": 168, "w_min": 10, "delta": 1.0}, "bg_tuoi_dau": 720}
    run_frame(_cfg(**pw), 0)
    day_du, thay[:] = list(thay), []
    run_frame(_cfg(**pw, ti_phan_ban_att=0.25), 0)
    assert day_du and max(day_du) > 0
    assert thay == pytest.approx([0.25 * x for x in day_du])

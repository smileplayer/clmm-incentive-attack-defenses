"""Khóa cfg `victim_chi_nap`: LP nạn nhân chỉ nạp thêm, không rút bớt trong lúc tường đứng.

Trên chuỗi, LP bị kẹt nạp một lần rồi để yên; nạn nhân mô phỏng tối ưu lại mỗi giờ nên rút bớt ngay khi phí giảm hoặc khi thấy
cảnh báo. Khóa này là cận trên của tính ì: biện pháp chỉ còn tác động lên quyết định nạp.
"""
import pytest

from scenarios.batch import cau_hinh_bien_the, to_hop_rq1
from scenarios.quet_gd2 import BIEN_PHAP_TDSC, CO_THEM
from scenarios.quet_tn_that import KIEU
from scenarios.run import run_frame

KHOA = "victim_chi_nap"
VU = {v["id"]: v for v in to_hop_rq1()}


def cau(vu="L27_10", loai="adaptive", bp="khong", **sua):
    return dict(cau_hinh_bien_the(VU[vu], "f001"), victim_type=loai, defense=BIEN_PHAP_TDSC[bp], **sua)


def L_theo_gio(df):
    """(L nạn nhân cuối mỗi giờ, giờ tường rút)."""
    v = df[df.owner.str.startswith("victim") & df.kind.isin(["mint", "burn"])]
    dau = v.liquidity.where(v.kind == "mint", -v.liquidity)
    a = df[(df.owner == "attacker:0") & (df.kind == "burn")]
    return dau.groupby(v.t).sum().cumsum(), int(a.t.min())


@pytest.mark.parametrize("sua", [{}, {"arb_truoc_nn": True, "gia_ngoai_luc_xa": True}])
def test_tat_khoa_log_trung_tung_dong(sua):
    a, b = run_frame(cau(**sua), 1), run_frame(cau(**sua, **{KHOA: False}), 1)
    assert a.reset_index(drop=True).equals(b.reset_index(drop=True))


@pytest.mark.parametrize("loai", ["adaptive", "omniscient"])
@pytest.mark.parametrize("bp", ["khong", "cap05", "warn40"])
def test_khong_rut_bot_truoc_khi_tuong_rut(loai, bp):
    df = run_frame(cau(loai=loai, bp=bp, **{KHOA: True}), 0)
    t_rut = L_theo_gio(df)[1]
    v = df[df.owner.str.startswith("victim") & (df.kind == "burn") & (df.t <= t_rut)]
    assert v.empty
    goc = run_frame(cau(loai=loai, bp=bp), 0)
    if loai == "adaptive" and bp == "cap05":
        g = goc[goc.owner.str.startswith("victim") & (goc.kind == "burn") & (goc.t <= t_rut)]
        assert len(g) > 0


@pytest.mark.parametrize("bp", ["khong", "cap05"])
def test_giu_nhieu_hon_hoac_bang_ban_goc(bp):
    a, t = L_theo_gio(run_frame(cau(bp=bp), 0))
    b, _ = L_theo_gio(run_frame(cau(bp=bp, **{KHOA: True}), 0))
    assert b[b.index <= t].iloc[-1] >= a[a.index <= t].iloc[-1] * (1 - 1e-9)


def test_tuong_rut_xong_thi_duoc_rut():
    df = run_frame(cau(tre_xa=5, **{KHOA: True}), 0)
    t_rut = L_theo_gio(df)[1]
    v = df[df.owner.str.startswith("victim") & (df.kind == "burn")]
    assert len(v) and v.t.min() > t_rut


def test_sai_kieu_thi_bao_loi():
    with pytest.raises(ValueError, match=KHOA):
        run_frame(cau(**{KHOA: 1}), 0)


def test_noi_vao_cac_luoi():
    assert CO_THEM[KHOA] == "_cn"
    k = KIEU["that_v2_2chieu_gx_cn"]
    assert k[KHOA] is True and {x: y for x, y in k.items() if x != KHOA} == KIEU["that_v2_2chieu_gx"]

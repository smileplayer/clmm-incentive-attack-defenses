"""Khối tường cũ của E2 (experiment_guide E2 bước 2, Sec. 6.2 (iv)): các vụ hiệu chỉnh ở bể đã có tường cũ (k < k_min),
dưới PWR và PWR+D, tồn kho liên kết và không liên kết (rửa: tồn kho chuyển sang địa chỉ không có liên kết tài trợ, nên
nhánh tồn kho của PLD không thấy). Khoá: cutAdaptPwrOld, cutAdaptPwrdOld, cutAdaptPwrdOldLaun (+ Lo/Hi)."""
import pytest

from scenarios.quet_gd2 import BIEN_PHAP_TDSC, BIEN_PHAP_TDSC_CU, LOAI_VICTIM, VU_TUONG_CU, danh_sach_viec, dong_ket_qua
from scenarios.quet_vu_that import danh_sach_vu


def test_bang_bien_phap_tuong_cu():
    assert set(BIEN_PHAP_TDSC_CU) == {"khong", "pwr", "pwrd", "pwrd_rua"}
    assert BIEN_PHAP_TDSC_CU["pwr"] == BIEN_PHAP_TDSC["pwr"]
    assert BIEN_PHAP_TDSC_CU["pwrd"] == BIEN_PHAP_TDSC_CU["pwrd_rua"] == BIEN_PHAP_TDSC["pwrd"]


def test_vu_tuong_cu_la_vu_hieu_chinh_co_co_tuong_cu():
    # cờ nen_co_tuong_khac của bản hội nghị (04_Simulator/ket_qua/that/danh_gia_vu.csv) trên 8 vụ hiệu chỉnh
    hieu_chinh = {v["id"] for v in danh_sach_vu()}
    assert set(VU_TUONG_CU) <= hieu_chinh
    assert "VU_0x985c_29918" not in VU_TUONG_CU and len(VU_TUONG_CU) == 7


def test_luoi_tdsc_cu():
    viec = danh_sach_viec("tdsc_cu", seeds=2)
    assert {v[0]["id"] for v in viec} == set(VU_TUONG_CU)
    assert len(viec) == len(VU_TUONG_CU) * len(BIEN_PHAP_TDSC_CU) * len(LOAI_VICTIM) * 2
    for vu, bp, vt, sd, fs, bang, ex in viec:
        assert bang is BIEN_PHAP_TDSC_CU
        assert ex["cfg"]["ton_kho_rua"] is (bp == "pwrd_rua") and ex["cfg"]["bg_tuoi_dau"] == 720
        assert ex["cot"] == {"ke_tan_cong": 1}


def test_rua_ton_kho_tat_nhanh_ton_kho_cua_pld():
    # tường chiếm 60% tick (r = 1,5: ≥ 1, < 3; q = 2,5 < 100) nên chỉ nhánh tồn kho báo động, và chỉ khi tồn kho liên kết.
    # Lưu ý: k của kịch bản (c_V·L_A/(f·n·Q)) không phải phần tường trong tick; ở L27 tường ≈ 1.860 lần nền của tick.
    from engine import Pool, sqrt_price_at_tick
    from scenarios.batch import cau_hinh_bien_the
    from scenarios.run import dung_nen, run_frame
    z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
    base = dict(cau_hinh_bien_the({"id": "RUA", "k": 0.6}, "f001"), victim_type="adaptive", bg_tuoi_dau=720,
                defense=BIEN_PHAP_TDSC["pwrd"], wall_schedule=[[48, 1.0]], attacker_inventory=1e12)
    p = Pool(base["fee"], z0)
    p.t = 0
    dung_nen(p, base, z0)
    bao = {}
    for rua in (False, True):
        m = run_frame(dict(base, L_A=1.5 * p.liquidity, ton_kho_rua=rua), seed=0).attrs["meta"]
        bao[rua] = [x for x in m["pld_bao_dong"] if x[2] == "attacker:0"]
    assert bao[False] and bao[False][0][0] == 48
    assert bao[True] == []

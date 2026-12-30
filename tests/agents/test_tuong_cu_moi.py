"""Khối tường cũ dựng theo tỉ số r = (thanh khoản cũ + tường mới) / thanh khoản cũ trong tick tường (QĐ8), scenarios/tuong_cu.py:
- "mot_tick": thanh khoản cũ là một tường một tick, quanh nó mỏng như kịch bản gốc;
- "nen_day": quanh tick còn có lớp thanh khoản cũ đủ dày để nhánh q của PLD im (q = 50, ngưỡng 100)."""
import json
import math

import pytest

from defenses.pld import PLD
from engine import Pool, sqrt_price_at_tick
from scenarios import quet_gd2
from scenarios.batch import FILE_TO_HOP, cau_hinh_bien_the
from scenarios.quet_gd2 import BIEN_PHAP_TDSC_CU, danh_sach_viec
from scenarios.run import dung_nen, run_frame
from scenarios.tuong_cu import KIEU, MUC_R, kich_ban

BT = "f001_sau045_that_s5"
Z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
GOC = json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))
NEN = {"bg_tuoi_dau": 720, "arb_truoc_nn": True, "farmer_hai_chieu": True, "gia_ngoai_luc_xa": True, "victim_type": "adaptive",
       "he_so_c_V_thich_nghi": 2.0}


def cfg(vu, **them):
    return dict(cau_hinh_bien_the(vu, BT), **NEN, **them)


def be_sau_khi_dung_tuong(vu):
    c = cfg(vu)
    p = Pool(c["fee"], Z0)
    p.t = 0
    dung_nen(p, c, Z0)
    p.t = 72
    cu = p.liquidity
    p.mint("attacker:0", 0, 1, c["L_A"])
    return p, cu


@pytest.mark.parametrize("r", MUC_R)
@pytest.mark.parametrize("kieu", KIEU)
def test_ti_so_trong_tick_va_q(r, kieu):
    for goc in (GOC[0], GOC[13], GOC[26]):
        p, cu = be_sau_khi_dung_tuong(kich_ban(goc, r, kieu))
        pld = PLD()
        assert p.liquidity / cu == pytest.approx(r, rel=0.005)
        assert pld.r(p, 0) == pytest.approx(r - 1, rel=0.005)
        assert pld.q(p, 0) == pytest.approx(50, rel=1e-6) if kieu == "nen_day" else pld.q(p, 0) > 100


@pytest.mark.parametrize("kieu", KIEU)
def test_nan_nhan_van_bang_cung_phan_cua_tuong_moi(kieu):
    """Lemma 4 với cả phần thanh khoản cũ: L_V = sqrt(phi V L / c_V) − L, L = tường mới + cũ, phải bằng L_V/L_A của kịch bản gốc."""
    for goc in (GOC[0], GOC[13]):
        a, b = cfg(goc), cfg(kich_ban(goc, 1.7, kieu))
        V = a["n_farmers"] * a["Q"]
        cu = sum(L for lo, hi, L in b["bg_vi_the"] if lo <= 0 < hi) - 1.075 * b["L_bg"]
        L = b["L_A"] + cu
        assert math.sqrt(b["fee"] * V * L / b["c_V"]) - L == pytest.approx(math.sqrt(a["fee"] * V * a["L_A"] / a["c_V"]) - a["L_A"], rel=1e-6)


def test_r_vo_han_la_kich_ban_goc():
    a = run_frame(cfg(dict(GOC[4], vol_pre=0.0)), 0)
    b = run_frame(dict(cfg(kich_ban(GOC[4], math.inf, "mot_tick")), scenario_id=GOC[4]["id"]), 0)
    cot = ["t", "kind", "owner", "amount0", "amount1", "liquidity"]
    assert a[cot].equals(b[cot])


@pytest.mark.parametrize("kieu", KIEU)
@pytest.mark.parametrize("r", [MUC_R[0], MUC_R[-1]])
def test_ke_tan_cong_du_kho_de_xuyen_lop_cu(r, kieu):
    df = run_frame(cfg(kich_ban(GOC[13], r, kieu)), 0)
    assert df.attrs["meta"]["wall_tick"] == 0
    z = df[df.kind == "step"].groupby("t").sqrt_price_after.last()
    t = df.attrs["meta"]["t_rut"]
    assert (z.loc[t + 3] / z.loc[t - 1]) ** 2 < 0.9


@pytest.mark.parametrize("kieu, r, rua, bao", [("mot_tick", 1.2, True, True), ("nen_day", 1.2, False, False), ("nen_day", 2.8, False, True),
                                               ("nen_day", 2.8, True, False)])
def test_nhanh_nao_cua_pld_thay_tuong_moi(kieu, r, rua, bao):
    m = run_frame(cfg(kich_ban(GOC[13], r, kieu), defense=BIEN_PHAP_TDSC_CU["pwrd"], ton_kho_rua=rua), 0).attrs["meta"]
    assert any(x[2] == "attacker:0" for x in m["pld_bao_dong"]) is bao


def test_kieu_va_r_la_bi_tu_choi():
    with pytest.raises(ValueError):
        kich_ban(GOC[0], 1.0, "mot_tick")
    with pytest.raises(ValueError):
        kich_ban(GOC[0], 1.5, "khac")


def test_luoi_du_o_va_lenh_ngan_dung_nen_chuan(monkeypatch):
    viec = danh_sach_viec("tuong_cu", seeds=2)
    assert len(viec) == 30 * len(MUC_R) * len(KIEU) * len(BIEN_PHAP_TDSC_CU) * 2
    assert {v[2] for v in viec} == {"adaptive"} and len({(v[0]["id"], v[1], v[3]) for v in viec}) == len(viec)
    for vu, bp, vt, sd, fs, bang, ex in viec[::97]:
        assert ex["cfg"] == {"bg_tuoi_dau": 720, "ton_kho_rua": bp == "pwrd_rua"}
        assert ex["cot"]["ke_tan_cong"] == 1 and vu["id"].endswith(f"_{ex['cot']['nen']}_{ex['cot']['r_tuong']}")
    goi = {}
    monkeypatch.setattr(quet_gd2, "chay", lambda *a, **k: goi.update(a=a, k=k))
    quet_gd2.main(["--tuong_cu"])
    assert goi["k"]["tuong_cu"] is True and goi["a"][1].name == f"tomtat_tuong_cu_{BT}_cVgop_at_2chieu_gx.csv"

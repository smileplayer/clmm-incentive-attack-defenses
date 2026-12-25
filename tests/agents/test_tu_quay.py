"""Khóa `att_tu_quay`: kẻ tấn công tự mua rồi bán lại trong tick tường để tạo khối lượng, trả phí cả hai lượt, không nhận thưởng."""
import numpy as np
import pandas as pd
import pytest

from metrics.gd2 import them_cot
from scenarios import quet_gd2 as q
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

BT = "f001_sau045_that_s5"
VU = q.danh_sach_viec("tdsc", 1, bien_the=BT)[0][0]
THEM = {"bg_tuoi_dau": 720, "arb_truoc_nn": True, "farmer_hai_chieu": True, "gia_ngoai_luc_xa": True}
CHU = "bg:tu_quay"


def cfg(**k):
    return {**cau_hinh_bien_the(VU, BT), "victim_type": "adaptive", **THEM, **k}


@pytest.fixture(scope="module")
def tat():
    return cfg(defense={"name": "cap", "ty_le": 0.0})


@pytest.fixture(scope="module")
def quay(tat):
    return run_frame({**tat, "att_tu_quay": 1.0}, 0)


def test_vang_mat_hoac_0_thi_log_trung(tat):
    a, b = run_frame(tat, 0), run_frame({**tat, "att_tu_quay": 0.0}, 0)
    pd.testing.assert_frame_equal(a, b)
    assert not (a.owner == CHU).any() and a.attrs["meta"]["chi_tu_quay"] == 0.0


def test_chi_quay_khi_tuong_dang_dung_va_trong_tick_tuong(quay):
    m = quay.attrs["meta"]
    s = quay[(quay.owner == CHU) & (quay.kind == "swap")]
    t_dung = quay[(quay.owner == "attacker:0") & (quay.kind == "mint")].t.min()
    assert len(s) and s.t.min() > t_dung and s.t.max() <= m["t_rut"]
    z = 1.0001 ** (np.array([m["wall_tick"], m["wall_tick"] + 1]) / 2)
    assert s.sqrt_price_after.min() >= z[0] * (1 - 1e-6) and s.sqrt_price_after.max() <= z[1] * (1 + 1e-12)


def test_moi_vong_ban_lai_het_token_va_du_khoi_luong_mot_ngay(quay):
    m = quay.attrs["meta"]
    s = quay[(quay.owner == CHU) & (quay.kind == "swap")]
    mua, ban = s[s.amount1 > 0], s[s.amount1 < 0]
    assert len(mua) == len(ban) and mua.amount0.sum() + ban.amount0.sum() == pytest.approx(0.0, abs=1e-6)
    ngay = mua[mua.t.between(m["t_rut"] - 24, m["t_rut"] - 1)].amount1.sum()
    assert ngay == pytest.approx(m["n_farmers"] * m["Q"], rel=0.02)


def test_boi_so_nhan_khoi_luong_va_chi_phi(tat, quay):
    a, b = quay.attrs["meta"], run_frame({**tat, "att_tu_quay": 4.0}, 0).attrs["meta"]
    if a["t_rut"] == b["t_rut"]:
        assert b["vol_tu_quay"] == pytest.approx(4 * a["vol_tu_quay"], rel=0.02)
    assert b["chi_tu_quay"] == pytest.approx(2 * b["fee"] * b["vol_tu_quay"], rel=0.01)


def test_chi_phi_la_hai_lan_phi_va_khong_nhan_thuong(quay):
    m = quay.attrs["meta"]
    s = quay[(quay.owner == CHU) & (quay.kind == "swap")]
    V = s.amount1.clip(lower=0).sum()
    assert m["chi_tu_quay"] == pytest.approx(s.amount1.sum(), rel=1e-9)
    assert m["chi_tu_quay"] == pytest.approx(2 * m["fee"] * V, rel=0.01)
    assert not ((quay.owner == CHU) & (quay.kind == "subsidy")).any()


def test_keo_nan_nhan_chay_theo_phi_vao_du_da_bo_thuong(tat, quay):
    def L_V(d):
        v = d[(d.role == "victim") & (d.t < d.attrs["meta"]["t_rut"])]
        return v[v.kind == "mint"].liquidity.sum() - v[v.kind == "burn"].liquidity.sum()
    assert L_V(quay) > 1.5 * L_V(run_frame(tat, 0))


def test_nan_nhan_nam_du_thong_tin_khong_bi_lua(tat):
    a, b = (run_frame({**tat, "victim_type": "omniscient", "att_tu_quay": x}, 0) for x in (0.0, 1.0))
    assert a[(a.role == "victim") & (a.kind == "mint")].liquidity.sum() == b[(b.role == "victim") & (b.kind == "mint")].liquidity.sum()


def test_hieu_chinh_chi_phi_von_khong_tinh_khoi_luong_tu_quay():
    assert q.ti_so_kich_ban(VU, BT, {**THEM, "att_tu_quay": 1.0}) == q.ti_so_kich_ban(VU, BT, THEM)


def test_dong_ket_qua_co_chi_phi_va_loi_tang_them_da_tru():
    bang = {**q.BIEN_PHAP_TDSC, **q.MOC_GOI_TEN}
    r = q.dong_ket_qua(dict(VU, _m_LA=0.25), "tat_thuong", "adaptive", 0, None, bang, BT, {**THEM, "att_tu_quay": 1.0}, {"att_tu_quay": 1})
    assert r["chi_tu_quay"] > 0
    d = them_cot(pd.DataFrame([r]))
    assert d.loi_tang_them.iloc[0] == pytest.approx(r["dc_excess"] + r["dc_farm_pnl"] - r["chi_tu_quay"], rel=1e-12)
    k = q.dong_ket_qua(dict(VU, _m_LA=0.25), "tat_thuong", "adaptive", 0, None, bang, BT, THEM, {})
    assert "chi_tu_quay" not in k


def test_moc_ban_thang_khong_phat_lai_luot_tu_quay(quay):
    """Mốc là lệnh xả ấy ở bể không có nạn nhân, nên khối lượng tự quay không có lý do tồn tại ở đó."""
    c_A = quay.attrs["meta"]["c_A"]
    bo = quay[quay.owner != CHU].reset_index(drop=True)
    bo.attrs = quay.attrs
    assert q.phat_lai_ban_thang(quay, "attacker:0", c_A) == q.phat_lai_ban_thang(bo, "attacker:0", c_A)


@pytest.mark.parametrize("sai", [True, "co", None, -1.0, float("nan")])
def test_phai_la_so_khong_am(tat, sai):
    with pytest.raises(ValueError, match="att_tu_quay"):
        run_frame({**tat, "att_tu_quay": sai}, 0)


MUC = {"tu_quay1": 1.0, "tu_quay4": 4.0, "tu_quay10": 10.0}


@pytest.mark.parametrize("co, b", MUC.items())
def test_co_dong_lenh_doi_ra_boi_so(co, b):
    bang = {**q.BIEN_PHAP_TDSC, **q.MOC_GOI_TEN}
    r = [q.dong_ket_qua(dict(VU, _m_LA=0.05), "tat_thuong", "adaptive", 0, None, bang, BT, {**THEM, **k}, {}) for k in ({co: True}, {"att_tu_quay": b})]
    assert r[0] == pytest.approx(r[1], nan_ok=True)
    assert q.CO_THEM[co] == f"_tq{b:.0f}"
    assert q.ti_so_kich_ban(VU, BT, {**THEM, co: True}) == q.ti_so_kich_ban(VU, BT, THEM)


def test_chon_co_tuong_da_tru_chi_phi(tmp_path):
    p = tmp_path / "co.csv"
    ten = "scenario_id,victim_type,m_LA,seed,bp,bien_the,dc_excess,dc_farm_pnl,tu_quay4,chi_tu_quay\n"
    p.write_text(ten + "".join(f"A,adaptive,{m},{s},khong,f001,{x},0,1,{c}\n" for s in q.SEED_CHON_TUONG for m, x, c in ((0.5, 10, 1), (1.0, 12, 5))), encoding="utf-8")
    assert q.doc_co_tuong(p, "f001", them_co=("tu_quay4",)) == {("A", "adaptive"): 0.5}


def _doc(ten):
    import importlib.util
    from pathlib import Path
    f = Path(__file__).resolve().parents[2] / "ket_qua" / "gd2" / f"{ten}.py"
    sp = importlib.util.spec_from_file_location(ten, f)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


@pytest.mark.parametrize("co", [True, False])
def test_ham_doc_luoi_tru_chi_phi(tmp_path, co):
    p = tmp_path / "x.csv"
    d = pd.DataFrame([dict(scenario_id="A", bp="khong", victim_type="adaptive", m_LA=1.0, seed=0, dc_excess=10.0, dc_farm_pnl=1.0, victim_loss_full=2.0)])
    (d.assign(chi_tu_quay=3.0) if co else d).to_csv(p, index=False)
    assert _doc("doc_F_at").doc([str(p)])["lt"].tolist() == [8.0 if co else 11.0]


@pytest.mark.parametrize("duoi", ["", "_e1"])
@pytest.mark.parametrize("b", [1, 4])
def test_kieu_luoi_sat_that(duoi, b):
    from scenarios import quet_tn_that as tn
    goc, moi = (tn.cfg_kieu(VU, k, "f001_sau045_that") for k in (f"that_v2_2chieu_gx{duoi}", f"that_v2_2chieu_gx{duoi}_tq{b}"))
    assert moi.pop("att_tu_quay") == b and moi == goc


def test_luot_doi_chung_khong_doi_tien_xa_vi_tu_quay():
    """Lượt đối chứng không có nạn nhân: mỗi vòng quay đưa giá về chỗ cũ nên tiền xả hàng phải gần như nhau."""
    r = [run_frame({**cfg(defense={"name": "cap", "ty_le": 0.0}), "n_victims": 0, "att_tu_quay": x}, 0) for x in (0.0, 4.0)]
    ban = [-d[(d.owner == "attacker:0") & (d.kind == "swap") & (d.amount0 > 0)].amount1.sum() for d in r]
    assert ban[1] == pytest.approx(ban[0], rel=2e-3)


def test_chon_dong_thoi_co_tuong_va_muc_quay():
    """Chọn (cỡ tường, mức quay) trên seed 0, đo trên seed 1; giới hạn mức quay thì không được chọn mức cao hơn."""
    d = pd.DataFrame([dict(scenario_id="A", vu_goc="A", bp=b, quay=k, m_LA=m, seed=s, lt=x, loss=x / 2)
                      for b, k, m, a, z in (("khong", 0, 1.0, 10, 11), ("khong", 0, 0.5, 8, 99), ("khong", 4, 1.0, 9, 50), ("khong", 4, 0.5, 20, 21),
                                            ("pwr", 0, 1.0, 5, 6), ("pwr", 0, 0.5, 4, 77), ("pwr", 4, 1.0, 3, 88), ("pwr", 4, 0.5, 15, 16))
                      for s, x in ((0, a), (1, z))])
    m = _doc("doc_tu_quay")
    t0, t4 = (m.chon(d, toi_da, [0], [1]).set_index("bp") for toi_da in (0, 4))
    assert t0["lt"].to_dict() == {"khong": 11, "pwr": 6} and set(t0.quay) == {0}
    assert t4["lt"].to_dict() == {"khong": 21, "pwr": 16} and set(t4.quay) == {4} and set(t4.m_LA) == {0.5}
    c = m.muc_cat(m.chon(d, 4, [0], [1]), m.chon(d, 0, [0], [1]), "lt", ["pwr"])
    assert c.loc["pwr", "so với tấn công thường"].startswith(f"{100 * (1 - 16 / 11):.0f} ") and c.loc["pwr", "so với tấn công cùng quyền"].startswith(f"{100 * (1 - 16 / 21):.0f} ")


def test_chi_quay_nhung_gio_cuoi(tat, quay):
    d = run_frame({**tat, "att_tu_quay": 1.0, "tu_quay_gio_cuoi": 24}, 0)
    m, s = d.attrs["meta"], d[(d.owner == CHU) & (d.kind == "swap")]
    assert m["t_0"] - 24 <= s.t.min() <= m["t_0"] - 22 and s.t.max() <= m["t_rut"]
    assert 0 < m["chi_tu_quay"] < 0.6 * quay.attrs["meta"]["chi_tu_quay"]
    pd.testing.assert_frame_equal(run_frame({**tat, "att_tu_quay": 1.0, "tu_quay_gio_cuoi": 10_000}, 0), quay)


@pytest.mark.parametrize("sai", [0, -5, 1.5, True, "24"])
def test_gio_cuoi_phai_la_so_nguyen_duong(tat, sai):
    with pytest.raises(ValueError, match="tu_quay_gio_cuoi"):
        run_frame({**tat, "att_tu_quay": 1.0, "tu_quay_gio_cuoi": sai}, 0)


def test_gio_cuoi_can_bat_tu_quay(tat):
    with pytest.raises(ValueError, match="tu_quay_gio_cuoi"):
        run_frame({**tat, "tu_quay_gio_cuoi": 24}, 0)


@pytest.mark.parametrize("duoi", ["", "_e1"])
@pytest.mark.parametrize("b, h", [(0.25, 24), (1, 24), (4, 24), (0.25, 72)])
def test_kieu_gio_cuoi(duoi, b, h):
    from scenarios import quet_tn_that as tn
    goc, moi = (tn.cfg_kieu(VU, k, "f001_sau045_that") for k in (f"that_v2_2chieu_gx{duoi}", f"that_v2_2chieu_gx{duoi}_tq{b:g}_{h}g"))
    assert (moi.pop("att_tu_quay"), moi.pop("tu_quay_gio_cuoi")) == (b, h) and moi == goc
    assert q.ti_so_kich_ban(VU, BT, {**THEM, "att_tu_quay": 1.0, "tu_quay_gio_cuoi": h}) == q.ti_so_kich_ban(VU, BT, THEM)


def test_quy_mo_khoi_luong_theo_vu():
    """Chi phí quay nhân với (khối lượng cày một ngày đo ở vụ thật / L tường) chia (n·Q / L_A của kịch bản)."""
    from scenarios import quet_tn_that as tn
    m, d = _doc("doc_tu_quay"), pd.DataFrame([dict(scenario_id=VU["id"], bp="khong", quay=1.0, m_LA=1.0, seed=0, lt=100.0, chi=2.0)])
    lam = m.quy_mo("_v2")[VU["id"]]
    x = tn.vu_con_tuong(VU["id"], "_v2")
    import json
    from pathlib import Path
    V = json.loads((Path(tn.__file__).parents[1] / "ket_qua/that/phan_ung_lp/nen_luc_rut_v2.json").read_text(encoding="utf-8"))[x["vu_id"]]["farm_24h"]
    c = cau_hinh_bien_the(VU, "f001_sau045_that")
    assert lam == pytest.approx(V / (c["n_farmers"] * c["Q"] / c["L_A"]), rel=1e-12) and lam > 4
    assert m.doi_chi_phi(d, {VU["id"]: lam})["lt"].tolist() == pytest.approx([100 + 2 - 2 * lam])
    assert m.doi_chi_phi(d, {VU["id"]: lam}).chi.tolist() == pytest.approx([2 * lam])

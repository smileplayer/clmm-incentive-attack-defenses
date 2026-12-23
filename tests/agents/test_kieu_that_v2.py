"""Lưới 30 kịch bản bản v2: mốc giá rời hẳn (từ 10 phút) thay cho lần rời đầu, và bể dày sẵn như thật trong 48 giờ trước khi dựng tường."""
import json
import math

import pytest

from agents.lp_bot import LPBot, tao_bot
from defenses.tran_dong import TranDong
from engine import Pool
from scenarios import quet_tn_that as tn
from scenarios import quet_vu_that as qv
from scenarios.batch import cau_hinh_bien_the
from scenarios.run import run_frame

BT = "f001_sau045_that"
KB = tn.kich_ban()
GOC_V2 = ("that", "that_giu_som", "that_bot1", "that_canh_tranh", "that_nen03")
DOI_MOC = {7, 21, 22}


def _cua_vu(vu: int) -> dict:
    return next(v for v in KB if tn.vu_con_tuong(v["id"])["vu"] == vu)


def _chay(v: dict, kieu: str, bp: str = "dyncap", **them):
    c = cau_hinh_bien_the(v, BT)
    c.update(defense=tn.BANG[bp], victim_type="adaptive", attacker_farm_share=0.0)
    c.update(tn.cfg_kieu(v, kieu, BT))
    return run_frame(dict(c, **them), 0)


def test_moi_kieu_that_co_ban_v2_va_danh_sach_mac_dinh_giu_nguyen():
    assert tuple(tn.KIEU_V2) == tuple(f"{k}_v2" for k in GOC_V2)
    assert not set(tn.KIEU_V2) & set(tn.KIEU_MAC_DINH)
    for k in GOC_V2:
        assert tn.KIEU[f"{k}_v2"] == {**tn.KIEU[k], "moc_nn": "_v2", "nen_truoc": True}


def test_kieu_phi_hai_chieu_chi_doi_phi_va_muc_thuong():
    for v in KB:
        a, b = tn.cfg_kieu(v, "that_v2", BT), tn.cfg_kieu(v, "that_v2_2chieu", BT)
        assert b == {**a, "farmer_hai_chieu": True, "sigma": 5 * cau_hinh_bien_the(v, BT)["fee"]}
        assert tn.vu_goc(v["id"], "that_v2_2chieu") == tn.vu_goc(v["id"], "that")


@pytest.mark.parametrize("kieu", GOC_V2)
def test_cung_vu_va_chi_doi_so_do(kieu):
    for v in KB:
        x, y = tn.vu_con_tuong(v["id"]), tn.vu_con_tuong(v["id"], "_v2")
        assert x["vu"] == y["vu"] == tn.vu_goc(v["id"], f"{kieu}_v2")
        a, b = tn.cfg_kieu(v, kieu, BT), tn.cfg_kieu(v, f"{kieu}_v2", BT)
        assert set(a) == set(b) and set(a["lp_bot"]) == {"L", "w"}
        assert set(b["lp_bot"]) == {"L", "w", "L_truoc"}
        khac = {k for k in a if a[k] != b[k]}
        if x["vu"] in DOI_MOC:
            assert {"lp_bot"} < khac <= {"lp_bot", "k", "c_V", "attacker_inventory", "wall_schedule", "tuong_quay_vong", "t_0", "tre_xa", "steps"}
        else:
            assert khac == {"lp_bot"}
        assert {k: b["lp_bot"][k] for k in ("L", "w")} == a["lp_bot"]


def test_moc_moi_o_vu_7_va_22():
    for vu, giu, tre in ((7, 334, 0), (22, 1018, 331)):
        v = _cua_vu(vu)
        c, t_m = tn.cfg_kieu(v, "that_v2", BT), cau_hinh_bien_the(v, BT)["t_m"]
        assert (c["t_0"], c["tre_xa"], c["steps"]) == (t_m + giu, tre, t_m + giu + tre + 72)


def test_L_truoc_bang_so_do_nhan_co_tuong_goc():
    do = json.loads(qv.FILE_L_TRUOC.read_text(encoding="utf-8"))
    for v in KB:
        x, g = tn.vu_con_tuong(v["id"], "_v2"), cau_hinh_bien_the(v, BT)
        L = tn.cfg_kieu(v, "that_v2", BT)["lp_bot"]["L_truoc"]
        assert len(L) in (g["t_m"], g["t_m"] + x["giu"])
        assert L[:g["t_m"]] == pytest.approx([a * g["L_A"] for a in do[x["vu_id"]]["vi_the"][-g["t_m"]:]], rel=1e-12)


def _be(t: int = 0) -> Pool:
    p = Pool(sqrt_price=1.0001 ** 0.25, fee=0.0001)
    p.t = t
    p.mint("bg:1", -100, 100, 5.0)
    return p


def test_bot_theo_lich_truoc_tuong_roi_ve_co_cu():
    p, b = _be(), LPBot(10.0, 4, L_truoc=[30.0, 0.0, 7.0])
    ra = []
    for t in range(5):
        p.t = t
        b.dat(p)
        ra.append(p.liquidity)
    assert ra == pytest.approx([35.0, 5.0, 12.0, 15.0, 15.0]) and b.L_nay == 10.0
    b.rut(p)
    assert p.liquidity == pytest.approx(5.0)


def test_khong_co_lich_thi_nhu_cu():
    p, q = _be(), _be()
    a, b = LPBot(10.0, 4), tao_bot({"L": 10.0, "w": 4, "L_truoc": []})
    a.dat(p), b.dat(q)
    assert p.liquidity == q.liquidity and a.tom_tat() == b.tom_tat() == {"L": 10.0, "w": 4, "n_dat": 1}


@pytest.mark.parametrize("xau", [[-1.0], [math.nan], [math.inf], 3.0, "12"])
def test_lich_sai_thi_bao_loi(xau):
    with pytest.raises(ValueError):
        LPBot(10.0, 4, L_truoc=xau)


@pytest.mark.parametrize("vu", [4, 8, 23])
def test_tran_dong_lay_mau_dung_thanh_khoan_do_duoc(vu, monkeypatch):
    """L mà trần động thấy ở từng giờ trước khi dựng tường bằng số đo trên chuỗi cộng nền mỏng có sẵn."""
    mau, goc = {}, TranDong.quan_sat
    monkeypatch.setattr(TranDong, "quan_sat", lambda self, t, L: (mau.setdefault(t, L), goc(self, t, L))[1])
    v = _cua_vu(vu)
    c, g = tn.cfg_kieu(v, "that_v2", BT), cau_hinh_bien_the(v, BT)
    _chay(v, "that_v2", steps=60, t_0=59, wall_schedule=[[48, 1.0]], tuong_quay_vong=[], tre_xa=0)
    lech = [(mau[t] - x) / g["L_A"] for t, x in enumerate(c["lp_bot"]["L_truoc"][:48])]
    assert len(lech) == 48 and 0 <= min(lech) and max(lech) < 0.01
    assert mau[49] - c["lp_bot"]["L"] >= g["L_A"]


def test_tran_dong_chi_bao_khi_truoc_do_be_mong():
    day, mong = _cua_vu(4), _cua_vu(23)
    assert _chay(day, "that").attrs["meta"]["dyncap_so_buoc"] > 0
    assert _chay(day, "that_v2").attrs["meta"]["dyncap_so_buoc"] == 0
    assert _chay(mong, "that_v2").attrs["meta"]["dyncap_so_buoc"] > 0

import pytest

from defenses.thuong import LichTraThuong, Q_hieu_luc, ten_bien_phap
from scenarios.run import nap_config, run_frame


def test_Q_hieu_luc():
    assert Q_hieu_luc(24000, None) == 24000
    assert Q_hieu_luc(24000, {"name": "cap", "ty_le": 0.5}) == 12000
    assert Q_hieu_luc(24000, {"name": "cap", "Q_cap": 30000}) == 24000
    assert Q_hieu_luc(24000, {"name": "delay", "D": 5}) == 24000
    with pytest.raises(NotImplementedError):
        ten_bien_phap({"name": "warning"})


def test_lich_tra_ngay_va_tre_token0():
    ngay = LichTraThuong()
    ngay.chot(23, "farmer:0", 100.0, gia=2.0)
    assert ngay.den_han(23, gia=1.0) == [("farmer:0", 100.0)]
    tre = LichTraThuong(D=48, don_vi="token0", chiet_khau=0.99)
    assert tre.he_so_cam_nhan == pytest.approx(0.99 ** 48)
    tre.chot(23, "farmer:0", 100.0, gia=2.0)
    assert tre.den_han(70, gia=1.0) == []
    assert tre.con_treo(gia=1.0) == pytest.approx(50.0)
    assert tre.den_han(71, gia=1.0) == [("farmer:0", pytest.approx(50.0))]


def cfg_nho(**sua):
    cfg = nap_config("co_so")
    cfg.update(steps=120, t_m=24, wall_schedule=[[24, 0.6], [36, 0.4]], t_0=96, victim_delay=12)
    cfg.update(sua)
    return cfg


def test_cap_ha_khoi_luong_farmer_va_V_victim():
    df = run_frame(cfg_nho(defense={"name": "cap", "ty_le": 0.5}), 0)
    cfg = cfg_nho()
    mua = df[(df.kind == "swap") & (df.role == "farmer")]
    theo_cua_so = mua.groupby([mua.owner, mua.t // cfg["subsidy_window"]]).amount1.sum()
    assert theo_cua_so.max() <= 0.5 * cfg["Q"] * (1 + 1e-9)
    assert df.attrs["meta"]["Q_eff"] == 0.5 * cfg["Q"]
    from scenarios.hieu_chinh import LV_chia_LA
    assert LV_chia_LA(df) == pytest.approx(0.0, abs=1e-9)


def test_delay_tra_sau_D_buoc_va_ghi_khoan_treo():
    D = 30
    df = run_frame(cfg_nho(defense={"name": "delay", "D": D, "don_vi": "token0", "chiet_khau": 0.995}), 0)
    sub = df[df.kind == "subsidy"]
    W = cfg_nho()["subsidy_window"]
    assert not sub.empty and set((sub.t - D + 1) % W) == {0}
    assert df.attrs["meta"]["subsidy_pending"] > 0


def test_quet_gd2_ghi_dan_va_bo_qua(tmp_path):
    import pandas as pd
    from scenarios.quet_gd2 import BIEN_PHAP, LOAI_VICTIM, chay
    out = tmp_path / "tomtat.csv"
    chay(1, out, nhanh=True)
    d = pd.read_csv(out)
    assert len(d) == 2 * len(BIEN_PHAP) * len(LOAI_VICTIM)
    assert {"victim_loss_full", "attacker_profit_paper", "subsidy_total", "LV_chia_LA"} <= set(d.columns)
    chay(1, out, nhanh=True)
    assert len(pd.read_csv(out)) == len(d)


def test_clawback_chi_huy_khoan_cua_LP_khi_sap():
    lich = LichTraThuong(D=48, don_vi="token0", clawback=0.10)
    lich.chot(23, "attacker:0", 100.0, gia=1.0)
    lich.chot(23, "farmer:0", 100.0, gia=1.0)
    assert lich.thu_hoi(gia=1.0, chu_lp={"attacker:0"}, t=23) == []
    assert lich.thu_hoi(gia=0.95, chu_lp=set(), t=24) == []
    assert lich.thu_hoi(gia=0.85, chu_lp=set(), t=25) == [("attacker:0", pytest.approx(85.0))]
    assert lich.da_thu_hoi == pytest.approx(85.0)
    assert lich.den_han(71, gia=0.85) == [("farmer:0", pytest.approx(85.0))]
    assert LichTraThuong(D=5).thu_hoi(gia=0.1, chu_lp={"farmer:0"}, t=0) == []


def test_clawback_theo_lich_su_dia_chi_thuong_chot_sau_khi_rut_tuong():
    lich = LichTraThuong(D=24, don_vi="token0", clawback=0.10)
    for t in range(0, 192):
        chu_lp = ({"attacker:0"} if 48 <= t <= 168 else set()) | ({"cu:0"} if t <= 100 else set())
        lich.thu_hoi(gia=1.0, chu_lp=chu_lp, t=t)
    for o in ("attacker:0", "cu:0", "farmer:0"):
        lich.chot(191, o, 100.0, gia=1.0)
    assert lich.thu_hoi(gia=0.95, chu_lp=set(), t=192) == []
    assert lich.thu_hoi(gia=0.80, chu_lp=set(), t=193) == [("attacker:0", pytest.approx(80.0))]
    assert sorted(o for o, _ in lich.den_han(215, gia=0.8)) == ["cu:0", "farmer:0"]
    lich2 = LichTraThuong(D=24, don_vi="token1", clawback=0.10)
    lich2.thu_hoi(gia=1.0, chu_lp={"attacker:0"}, t=168)
    lich2.chot(192, "attacker:0", 50.0, gia=1.0)
    assert lich2.thu_hoi(gia=0.5, chu_lp=set(), t=193) == []


def test_attacker_farm_share_ghi_thuong_cho_attacker_va_clawback():
    d = {"name": "delay", "D": 30, "don_vi": "token0", "chiet_khau": 0.995}
    df0 = run_frame(cfg_nho(attacker_farm_share=0.0, defense=d), 0)
    df = run_frame(cfg_nho(attacker_farm_share=0.5, defense=d), 0)
    dfc = run_frame(cfg_nho(attacker_farm_share=0.5, defense=dict(d, clawback=0.10)), 0)
    assert df.attrs["meta"]["attacker_farm_accounts"] == pytest.approx(3.0)
    mua = df[(df.kind == "swap") & (df.owner == "attacker:0") & (df.amount1 > 0)]
    assert not mua.empty and mua.t.max() < 240
    assert (df0[df0.kind == "subsidy"].owner == "attacker:0").sum() == 0
    sub, subc = df[df.kind == "subsidy"], dfc[dfc.kind == "subsidy"]
    assert sub[sub.owner == "attacker:0"].amount1.sum() > 0
    assert dfc.attrs["meta"]["subsidy_clawed"] > 0
    assert subc[subc.owner == "attacker:0"].amount1.sum() < sub[sub.owner == "attacker:0"].amount1.sum()
    assert subc[subc.role == "farmer"].amount1.sum() == pytest.approx(sub[sub.role == "farmer"].amount1.sum())
    with pytest.raises(ValueError):
        run_frame(cfg_nho(attacker_farm_share=1.0), 0)


def test_quet_gd2_che_do_farm(tmp_path):
    import pandas as pd
    from scenarios.quet_gd2 import BIEN_PHAP_FARM, LOAI_VICTIM, chay
    out = tmp_path / "farm.csv"
    chay(1, out, nhanh=True, farm=True)
    d = pd.read_csv(out)
    so_bp = 4 + 2 * len(BIEN_PHAP_FARM)
    assert len(d) == 2 * so_bp * len(LOAI_VICTIM)
    assert {"farm_share", "farm_share_thuc", "sub_att", "sub_att_treo", "chi_phi_farm_att",
            "subsidy_clawed"} <= set(d.columns)
    assert (d.sub_att_treo <= d.subsidy_pending + 1e-9).all()
    assert (d[d.farm_share == 0].vol_farm_att == 0).all()
    chay(1, out, nhanh=True, farm=True)
    assert len(pd.read_csv(out)) == len(d)


def test_clawback_so_voi_gia_dau_cua_so_tich_luy():
    lich = LichTraThuong(D=24, don_vi="token0", clawback=0.10)
    lich.thu_hoi(gia=1.0, chu_lp={"attacker:0"}, t=168)
    lich.chot(191, "attacker:0", 50.0, gia=0.5, gia_tham_chieu=1.0)
    lich.chot(191, "farmer:0", 50.0, gia=0.5, gia_tham_chieu=1.0)
    assert lich.thu_hoi(gia=0.92, chu_lp=set(), t=192) == []
    assert lich.thu_hoi(gia=0.85, chu_lp=set(), t=193) == [("attacker:0", pytest.approx(85.0))]
    cu = LichTraThuong(D=24, don_vi="token0", clawback=0.10)
    cu.thu_hoi(gia=1.0, chu_lp={"attacker:0"}, t=168)
    cu.chot(191, "attacker:0", 50.0, gia=0.5)
    assert cu.thu_hoi(gia=0.85, chu_lp=set(), t=193) == []


def test_run_clawback_thu_hoi_thuong_chot_sau_cu_xa():
    d = {"name": "delay", "D": 24, "don_vi": "token0", "chiet_khau": 0.995}
    cfg = nap_config("co_so")
    df = run_frame(dict(cfg, attacker_farm_share=0.5, defense=dict(d, clawback=0.10)), 0)
    sub = df[(df.kind == "subsidy") & (df.owner == "attacker:0")]
    assert df.attrs["meta"]["subsidy_clawed"] > 0
    assert not (sub.t == 191 + 24).any()

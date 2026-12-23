import json
import math
from types import SimpleNamespace

import pandas as pd
import pytest

from scenarios import quet_vu_that as q
from scenarios.batch import cau_hinh_bien_the
from scenarios.quet_vu_that import cau_hinh_vu, kho_xa, vi_the_nen
from scenarios.run import run_frame

MEP = [0, 10, 100, 887272]


def test_vi_the_nen_phia_xa_nam_duoi_tick_0():
    vt = vi_the_nen(MEP, [1e-3, 2e-3, 0.0], [3e-3, 0.0, 4e-3], L_A=1000.0)
    assert [-10, 0, 1.0] in vt and [-100, -10, 2.0] in vt and [0, 10, 3.0] in vt
    assert all(L > 0 and lo < hi for lo, hi, L in vt) and len(vt) == 4


def test_kho_xa_bang_cong_thuc_mot_doan():
    vt = [[-10000, 0, 50.0]]
    sap = -0.2
    dich = math.log(0.8) / math.log(1.0001)
    can = 50.0 * (1.0001 ** (-dich / 2) - 1) + 1000.0 * (1 / math.sqrt(0.25) - 1) * (1 - 1.0001 ** -0.5)
    assert kho_xa(sap, 0.25, vt, L_A=1000.0) == pytest.approx(can, rel=1e-9)


def test_kich_ban_vu_sap_dung_muc_that():
    r = SimpleNamespace(vu_id="thu", k=0.5, sap_400=-0.3, gio_tuong=30.0)
    nen = dict(mep=MEP, nen_xa=[5e-4, 5e-4, 1e-5], nen_kia=[5e-4, 5e-4, 1e-5])
    vu = cau_hinh_vu(r, nen)
    assert vu["t_0"] - vu["t_m"] == 30 and vu["c_A_ty_le"] == pytest.approx(0.7, rel=1e-3)
    df = run_frame(cau_hinh_bien_the(vu, "f001"), 0)
    m = df.attrs["meta"]
    P = df[df.kind == "step"].set_index("t").sqrt_price_after ** 2
    assert P.loc[m["t_rut"]] / P.loc[m["t_rut"] - 1] - 1 == pytest.approx(-0.3, abs=0.01)
    assert set(df[df.kind == "mint"].owner.str.split(":").str[0]) >= {"bg", "attacker", "victim"}


def test_buoc_con_1_giong_mac_dinh_va_buoc_min_cho_nhieu_khoi_luong_hon():
    from scenarios.hieu_chinh import LV_chia_LA
    from scenarios.run import nap_config
    c = nap_config("co_so")
    goc, mot = run_frame(c, 0), run_frame(dict(c, buoc_con=1), 0)
    assert len(goc) == len(mot) and (goc.sqrt_price_after.dropna().to_numpy() == mot.sqrt_price_after.dropna().to_numpy()).all()
    m = 8
    min_ = run_frame(dict(c, buoc_con=m, Q=c["Q"] * m, c_V=c["c_V"] * m), 0)
    vol = lambda d: d[(d.kind == "swap") & (d.role == "farmer")].amount1.clip(lower=0).sum()
    assert vol(min_) > 0.8 * m * vol(goc)
    assert LV_chia_LA(min_) == pytest.approx(LV_chia_LA(goc), rel=1e-6)
    tho = run_frame(dict(c, Q=c["Q"] * m, c_V=c["c_V"] * m), 0)
    assert vol(tho) < 0.8 * vol(min_)


def test_cau_hinh_vu_min_dat_Q_va_so_vong():
    r = SimpleNamespace(vu_id="thu", k=0.5, sap_400=-0.3, gio_tuong=30.0, farm_24h=0.01)
    nen = dict(mep=MEP, nen_xa=[5e-4, 5e-4, 1e-5], nen_kia=[5e-4, 5e-4, 1e-5])
    vu = cau_hinh_vu(r, nen, min_=True)
    assert vu["Q"] == pytest.approx(0.01 * 4e8 / 3) and vu["buoc_con"] == math.ceil(vu["Q"] / 24 / (0.6e-5 * 4e8))
    assert "buoc_con" not in cau_hinh_vu(r, nen)
    lon = cau_hinh_vu(SimpleNamespace(vu_id="thu", k=0.5, sap_400=-0.3, gio_tuong=30.0, farm_24h=5.0), nen, min_=True)
    assert lon["buoc_con"] == 300 and lon["farm_phu"] < 1


def _gia(monkeypatch):
    import scenarios.quet_vu_that as q
    monkeypatch.setattr(q, "danh_sach_vu", lambda k_max=0.99, min_=False: [{"id": "A", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.5},
                                                                          {"id": "B", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.6}])
    monkeypatch.setattr(q, "dong_ket_qua", lambda vu, bp, vt, sd, *a, **k: {"scenario_id": vu["id"], "bp": bp, "victim_type": vt, "seed": sd, "x": sd})
    return q


def test_tang_seeds_chi_chay_them_seed_con_thieu(monkeypatch, tmp_path):
    import pandas as pd
    q = _gia(monkeypatch)
    out = tmp_path / "v.csv"
    q.chay(2, out)
    d2 = pd.read_csv(out)
    assert len(d2) == 2 * len(q.BP_VU) * 2 * 2
    q.chay(10, out)
    d10 = pd.read_csv(out)
    assert len(d10) == 2 * len(q.BP_VU) * 2 * 10 and not d10.duplicated(q.KHOA).any()
    assert d10.iloc[:len(d2)].equals(d2)
    q.chay(10, out)
    assert len(pd.read_csv(out)) == len(d10)


def test_chia_phan_roi_gop_dung_bang_chay_mot_mach(monkeypatch, tmp_path):
    import pandas as pd
    q = _gia(monkeypatch)
    out = tmp_path / "v.csv"
    q.chay(1, out)
    for i in range(3):
        q.chay(4, out, phan=(i, 3))
    assert q.file_phan(out, 0).exists() and len(pd.read_csv(out)) == 2 * len(q.BP_VU) * 2
    n = q.gop(out)
    d = pd.read_csv(out)
    assert n == len(d) == 2 * len(q.BP_VU) * 2 * 4 and not d.duplicated(q.KHOA).any()
    for i in range(3):
        q.chay(4, out, phan=(i, 3))
    assert q.gop(out) == n


def _gia_ngat(monkeypatch, so_vu=29):
    """Hàm mô phỏng giả; dat(n): sau n lượt nữa thì ngắt như bấm Ctrl+C, dat(None): không ngắt."""
    import scenarios.quet_vu_that as q
    con = [None]

    def gia(vu, bp, vt, sd, *a, **k):
        if con[0] == 0:
            raise KeyboardInterrupt
        if con[0] is not None:
            con[0] -= 1
        return {"scenario_id": vu["id"], "bp": bp, "victim_type": vt, "seed": sd, "x": sd}

    monkeypatch.setattr(q, "danh_sach_vu", lambda k_max=0.99, min_=False: [
        {"id": f"V{i}", "attacker_inventory": 1.0, "t_0": 5, "t_m": 1, "k_that": 0.5} for i in range(so_vu)])
    monkeypatch.setattr(q, "dong_ket_qua", gia)
    return q, lambda n: con.__setitem__(0, n)


def _chay_ngat(q, dat, out, seeds, phan, sau):
    dat(sau)
    with pytest.raises(KeyboardInterrupt):
        q.chay(seeds, out, phan=phan)
    dat(None)


def _khoa_cac_phan(q, out):
    import pandas as pd
    return [k for f in sorted(out.parent.glob(f"{out.stem}_phan*.csv")) if f.stat().st_size
            for k in pd.read_csv(f)[q.KHOA].itertuples(index=False, name=None)]


def test_ngat_hai_phan_o_hai_cho_roi_chay_tiep_van_du_moi_luot(monkeypatch, tmp_path):
    import pandas as pd
    q, dat = _gia_ngat(monkeypatch)
    q.chay(2, tmp_path / "mot_mach.csv")
    du = set(pd.read_csv(tmp_path / "mot_mach.csv")[q.KHOA].itertuples(index=False, name=None))
    assert len(du) == 928
    out = tmp_path / "v.csv"
    for i, sau in ((0, 41), (1, 100)):
        _chay_ngat(q, dat, out, 2, (i, 2), sau)
    assert len(_khoa_cac_phan(q, out)) == 141
    for i in (0, 1):
        q.chay(2, out, phan=(i, 2))
    co = _khoa_cac_phan(q, out)
    assert len(co) == len(set(co)) == 928 and set(co) == du
    assert q.gop(out) == 928
    d = pd.read_csv(out)
    assert not d.duplicated(q.KHOA).any() and set(d[q.KHOA].itertuples(index=False, name=None)) == du


def test_ngat_gop_do_dang_roi_chay_tiep_van_du_moi_luot(monkeypatch, tmp_path):
    import pandas as pd
    q, dat = _gia_ngat(monkeypatch)
    out = tmp_path / "v.csv"
    for i, sau in ((0, 41), (1, 100)):
        _chay_ngat(q, dat, out, 2, (i, 2), sau)
    assert q.gop(out) == 141
    _chay_ngat(q, dat, out, 2, (1, 2), 57)
    for i in (0, 1):
        q.chay(2, out, phan=(i, 2))
    co = _khoa_cac_phan(q, out)
    assert len(co) == len(set(co)) == 928
    assert q.gop(out) == 928 and not pd.read_csv(out).duplicated(q.KHOA).any()


def test_doi_so_phan_giua_chung_khong_mat_luot_khong_chay_lai(monkeypatch, tmp_path):
    q, dat = _gia_ngat(monkeypatch)
    out = tmp_path / "v.csv"
    for i, sau in ((0, 41), (1, 100)):
        _chay_ngat(q, dat, out, 2, (i, 2), sau)
    for i in range(3):
        q.chay(2, out, phan=(i, 3))
    co = _khoa_cac_phan(q, out)
    assert len(co) == len(set(co)) == 928 and q.gop(out) == 928


def test_phan_khong_con_viec_van_gop_duoc(monkeypatch, tmp_path):
    q, _ = _gia_ngat(monkeypatch, so_vu=2)
    out = tmp_path / "v.csv"
    q.chay(1, out)
    for i in range(4):
        q.chay(4, out, phan=(i, 4))
    assert q.gop(out) == 2 * len(q.BP_VU) * 2 * 4


def test_khong_chia_ngat_roi_chay_tiep_trung_tung_byte_voi_mot_mach(monkeypatch, tmp_path):
    q, dat = _gia_ngat(monkeypatch, so_vu=3)
    q.chay(2, tmp_path / "mot_mach.csv")
    _chay_ngat(q, dat, tmp_path / "v.csv", 2, None, 37)
    q.chay(2, tmp_path / "v.csv")
    assert (tmp_path / "v.csv").read_bytes() == (tmp_path / "mot_mach.csv").read_bytes()


def test_gop_in_so_luot_con_thieu(monkeypatch, tmp_path, capsys):
    q, dat = _gia_ngat(monkeypatch, so_vu=2)
    out = tmp_path / "v.csv"
    _chay_ngat(q, dat, out, 6, (0, 2), 41)
    q.chay(6, out, phan=(1, 2))
    capsys.readouterr()
    q.main(["--gop", "--seeds", "6", "--out", str(out)])
    in_ra = capsys.readouterr().out
    assert "137 dòng" in in_ra
    assert "thiếu 55/192 lượt" in in_ra and "2 vụ, 6 seed" in in_ra
    q.main(["--gop", "--out", str(out)])
    assert "thiếu 55/192 lượt" in capsys.readouterr().out
    q.chay(6, out, phan=(0, 2))
    capsys.readouterr()
    q.main(["--gop", "--seeds", "6", "--out", str(out)])
    assert "thiếu 0/192 lượt" in capsys.readouterr().out


def test_tuong_that_doi_duong_tuong_k_va_giu_nguyen_nen():
    """--tuong_that: 8 vụ còn tường lúc rút, đường tường và k đo ngay trước lúc rút, giờ giữ không kẹp 24–336."""
    m = pd.read_csv(q.FILE_MANH)
    m = m[(m.s_rut >= 1e-3) & (m.s_rut <= 4)]
    moi = {v["id"].removeprefix("VU_"): v for v in q.danh_sach_vu(1.01, tham_so="swap", tuong_that=True)}
    cu = {v["id"].removeprefix("VU_"): v for v in q.danh_sach_vu(1.01, tham_so="swap")}
    assert set(moi) == set(m.vu_id) and len(moi) == 8
    for ma, c in moi.items():
        g = m[m.vu_id == ma]
        giu, s = int(g.gio_giu.iloc[0]), g.s_rut.iloc[0]
        assert c["t_0"] - c["t_m"] == giu and c["steps"] == c["t_0"] + 72 and c["victim_delay"] == min(30, max(1, giu // 4))
        assert {k: c[k] for k in ("wall_schedule", "tuong_quay_vong")} == q.tuong_theo_manh(
            list(zip(g.tuoi_nap, g.tuoi_rut, g.ti_le)), giu, c["t_m"])
        assert c["k_that"] == pytest.approx(1 / (1 + s) ** 2, rel=1e-12)
        assert c["c_A_ty_le"] == cu[ma]["c_A_ty_le"]


def test_tuong_that_doi_don_vi_theo_do_day_tuong_luc_rut():
    """Bảng tham số chia mọi lượng cho L_A của Lu (đo lúc sập); mô phỏng --tuong_that lấy L_A là tường lúc rút. Nhân lại với đúng
    mẫu số thì nền, khối lượng farm và dòng sau sập phải bằng lượng thật."""
    m = pd.read_csv(q.FILE_MANH).groupby("vu_id").L_tuong.first()
    b = pd.read_csv(q.GOC / "tham_so_vu_swap.csv").set_index("vu_id")
    cu = {v["id"]: v for v in q.danh_sach_vu(1.01, True, tham_so="swap")}
    for v in q.danh_sach_vu(1.01, True, tham_so="swap", tuong_that=True):
        ma = v["id"][3:]
        ti = b.L_A[ma] / m[ma]
        that = [L * m[ma] for *_, L in v["bg_vi_the"]]
        assert that == pytest.approx([L * b.L_A[ma] for *_, L in cu[v["id"]]["bg_vi_the"]], rel=1e-9)
        assert v["Q"] / v["farm_phu"] * m[ma] == pytest.approx(b.farm_24h[ma] * v["L_A"] / 3 * b.L_A[ma], rel=1e-9)
        dong = q.cfg_chung(v, "int_nhanh", True, True, True, True)["dong_sau_sap"]
        assert dong == [[r, pytest.approx(y * ti, rel=1e-9)] for r, y in q.dong_cua_vu(v["id"])]


def test_tat_thuong_chi_chay_khi_goi_ten():
    assert q.BP_VU_PWR_H["tat_thuong"] == {"name": "cap", "ty_le": 0.0} and "tat_thuong" not in q.BP_VU_PWR


def test_tuong_that_can_tham_so_swap():
    with pytest.raises(ValueError):
        q.danh_sach_vu(0.99, tuong_that=True)


@pytest.mark.parametrize("ma", ["0x380a", "0x8a37", "0x430d_58118"])
def test_tuong_that_nan_nhan_dat_muc_that_va_ghi_cot(monkeypatch, tmp_path, ma):
    """Mọi vụ: L nạn nhân ngay trước lúc rút đúng mức thật, cả toàn tri và thích nghi có c_V gộp."""
    assert q.ten_file(True, "swap", True, True, True, True, tuong_that=True) == "kich_ban_vu_min_swap_cVgop_lu_dong_pwr_tuong.csv"
    vu = next(v for v in q.danh_sach_vu(1.01, tham_so="swap", tuong_that=True) if ma in v["id"])
    monkeypatch.setattr(q, "danh_sach_vu", lambda *a, **k: [vu])
    log = []
    import scenarios.quet_gd2 as g
    chay = g.run_frame
    monkeypatch.setattr(g, "run_frame", lambda c, s: (log.append(chay(c, s)), log[-1])[1])
    out = tmp_path / "a.csv"
    q.chay(1, out, tham_so="swap", bp=["khong"], tuong_that=True, theo_lu=True, c_V_gop=True)
    d = pd.read_csv(out)
    assert (d.tuong_that == 1).all() and (d.arb_truoc_nn == 1).all() and list(d.victim_type) == ["omniscient", "adaptive"]
    for df, sai in zip([x for x in log if x.attrs["meta"]["n_victims"]], (0.05, 0.35)):
        x = df.reset_index(drop=True)
        i = x.index[(x.kind == "burn") & (x.owner == "attacker:0") & (x.t == vu["t_0"])][0]
        v = x.iloc[:i]
        v = v[(v.role == "victim") & v.kind.isin(["mint", "burn"])]
        L = sum(l if k == "mint" else -l for k, l in zip(v.kind, v.liquidity.astype(float))) / vu["L_A"]
        assert L == pytest.approx(1 / math.sqrt(vu["k_that"]) - 1, rel=sai)
    with pytest.raises(ValueError):
        q.chay(1, out, tham_so="swap", bp=["khong"])


def test_do_he_so_truoc_o_vu_that(monkeypatch, tmp_path):
    vu = next(v for v in q.danh_sach_vu(1.01, tham_so="swap", tuong_that=True) if "0x8a37" in v["id"])
    monkeypatch.setattr(q, "danh_sach_vu", lambda *a, **k: [vu])
    co = ["--tham_so", "swap", "--tuong_that", "--theo_lu", "--c_V_gop", "--bp", "khong", "--seeds", "1", "--out", str(tmp_path / "a.csv")]
    q.main([*co, "--do_h", "1"])
    assert not (tmp_path / "a.csv").exists()
    monkeypatch.setattr(q, "ti_so_kich_ban", lambda *a, **k: pytest.fail("đo lại"))
    q.main(co)
    h = json.loads((tmp_path / "a_h.json").read_text(encoding="utf-8"))
    d = pd.read_csv(tmp_path / "a.csv").set_index("victim_type").he_so_c_V_thich_nghi
    assert d["adaptive"] == pytest.approx(h[vu["id"]]) and d["omniscient"] == 1


def test_moi_vu_con_tuong_deu_co_dong_sau_sap():
    for v in q.danh_sach_vu(1.01, tham_so="swap", tuong_that=True):
        assert len(q.dong_cua_vu(v["id"])) >= 30

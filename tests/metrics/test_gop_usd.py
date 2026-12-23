"""Gộp nhiều vụ thật (metrics/quy_mo_vu.py, ket_qua/that/doc_vu_pwr.py): thiệt hại của mỗi vụ đo bằng token1 mô phỏng của
riêng vụ đó, nên phải nhân hệ số USD từng vụ trước khi cộng. Viết trước khi cài."""
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from metrics import quy_mo_vu as qm
from scenarios.quet_vu_that import vu_con_tuong

GOC = Path(__file__).resolve().parents[2]
G = pd.DataFrame({"khong": [100.0, 10.0], "pwr": [0.0, 10.0]}, index=["A", "B"])


def test_nhan_he_so_truoc_khi_cong():
    """A: mất 100, pwr cắt hết, hệ số 1. B: mất 10, pwr không cắt gì, hệ số 100. Cộng thẳng: 1 − 10/110 = 90,9%.
    Đúng đơn vị: 1 − (0 + 1000)/(100 + 1000) = 9,1%."""
    assert qm.cat_gop_usd(G, pd.Series({"A": 1.0, "B": 1.0}))["pwr"] == pytest.approx(100 * 100 / 110)
    dung = qm.cat_gop_usd(G, pd.Series({"B": 100.0, "A": 1.0}))
    assert dung["pwr"] == pytest.approx(100 * 100 / 1100) and dung["khong"] == pytest.approx(0.0)


def test_mot_vu_thi_he_so_khong_doi_muc_cat():
    g = pd.DataFrame({"khong": [80.0], "pwr": [20.0]}, index=["A"])
    assert qm.cat_gop_usd(g, pd.Series({"A": 841.0}))["pwr"] == pytest.approx(75.0)


def test_ti_trong_usd():
    assert list(qm.ti_trong_usd(G["khong"], pd.Series({"A": 1.0, "B": 100.0}))) == pytest.approx([100 / 11, 1000 / 11])


@pytest.mark.parametrize("he_so", [{"A": 1.0, "B": float("nan")}, {"A": 1.0}])
def test_vu_khong_co_he_so_thi_bao_loi(he_so):
    with pytest.raises(ValueError, match="hệ số USD.*B"):
        qm.cat_gop_usd(G, pd.Series(he_so))
    with pytest.raises(ValueError, match="hệ số USD.*B"):
        qm.ti_trong_usd(G["khong"], pd.Series(he_so))


def test_vu_ngoai_nhom_khong_co_he_so_thi_khong_can_tro():
    assert qm.cat_gop_usd(G.loc[["A"]], pd.Series({"A": 1.0, "B": float("nan")}))["pwr"] == pytest.approx(100.0)


def test_thieu_so_lieu_cua_mot_bien_phap_thi_bao_loi():
    """Ô trống cộng vào thành 0 USD, tức là coi như cắt hết."""
    g = G.assign(pwr=[0.0, float("nan")])
    with pytest.raises(ValueError, match="thiếu số liệu.*B"):
        qm.cat_gop_usd(g, pd.Series({"A": 1.0, "B": 100.0}))


def _chay_script(tmp_path, vu, **cot):
    f = tmp_path / "thu.csv"
    pd.DataFrame([dict(scenario_id=f"VU_{v}", bp=bp, victim_type=vt, seed=0, loss_tu_lenh_sap=x, dc_excess=x, dc_farm_pnl=0.0, **cot)
                  for v, mat in vu.items() for bp, x in mat.items() for vt in ("adaptive", "omniscient")]).to_csv(f, index=False)
    return subprocess.run([sys.executable, str(GOC / "ket_qua" / "that" / "doc_vu_pwr.py"), str(f)], cwd=tmp_path,
                          capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def test_script_in_bon_nhom_theo_usd_va_khong_in_tong_usd(tmp_path):
    vu = {"0x9485_-59718": {"khong": 1000.0, "pwr": 0.0}, "0x380a_26369": {"khong": 1000.0, "pwr": 1000.0},
          "0x430d_59769": {"khong": 1000.0, "pwr": 500.0}}
    h = qm.he_so_usd(pd.read_csv(GOC / "ket_qua" / "that" / "tham_so_vu_swap.csv"))[list(vu)]
    ra = _chay_script(tmp_path, vu)
    assert ra.returncode == 0, ra.stderr
    dong = [d for d in ra.stdout.splitlines() if "tổng USD của mô phỏng" in d and d.startswith("  ")]
    a, b, c = h
    can = [100, 100 * (1 - (b + c / 2) / (b + c)), 100 * (1 - (b + c / 2) / (a + b + c)), 100 * (1 - c / 2 / (a + c))]
    assert len(dong) == 16
    for d, ten, x in zip(dong[:4], ("tường ≤ 168 giờ", "tường > 168 giờ", "cả 3 vụ", "cả 3 vụ trừ 0x380a_26369"), can):
        assert d.strip().startswith(ten + ",") and f"{{'pwr': {round(x)}}} | trung vị vụ" in d
    assert "ti_trong_usd" in ra.stdout
    for tong in (1000 * (a + b + c), 1000 * a, 1000 * b, 1000 * c):
        assert f"{tong:.0f}" not in ra.stdout and f"{tong:.1f}" not in ra.stdout


def test_he_so_usd_cua_tuong_that_theo_tuong_luc_rut():
    """--tuong_that đặt L_A mô phỏng bằng tường lúc rút (L_tuong), nên một token1 mô phỏng ứng với số USD gấp L_tuong / L_A của bảng."""
    ts = pd.read_csv(GOC / "ket_qua" / "that" / "tham_so_vu_swap.csv")
    con = {x["vu_id"]: x for x in vu_con_tuong()}
    moi = qm.tham_so_tuong_that(ts)
    assert set(moi.vu_id) == set(con) and len(moi) == len(con)
    cu, h = qm.he_so_usd(ts), qm.he_so_usd(moi)
    L = ts.set_index("vu_id").L_A
    for v, x in con.items():
        assert h[v] / cu[v] == pytest.approx(x["L_tuong"] / L[v])
        assert moi.set_index("vu_id").gio_giu[v] == x["giu"]


def test_script_bang_tuong_that_dung_don_vi_va_gio_giu_moi(tmp_path):
    ts = pd.read_csv(GOC / "ket_qua" / "that" / "tham_so_vu_swap.csv")
    con = {x["vu_id"]: x for x in vu_con_tuong()}
    a, b = "0x9485_-59718", next(v for v, x in con.items() if x["giu"] > 168)
    vu = {a: {"khong": 1000.0, "pwr": 0.0, "tat_thuong": 0.0}, b: {"khong": 1000.0, "pwr": 1000.0, "tat_thuong": 500.0}}
    h = qm.he_so_usd(qm.tham_so_tuong_that(ts))
    ra = _chay_script(tmp_path, vu, tuong_that=1)
    assert ra.returncode == 0, ra.stderr
    dong = next(d for d in ra.stdout.splitlines() if d.startswith("  cả 2 vụ,"))
    assert f"{{'pwr': {round(100 * h[a] / (h[a] + h[b]))}, 'tat_thuong': {round(100 * (1 - 500 * h[b] / (1000 * (h[a] + h[b]))))}}}" in dong
    hang = next(d.split() for d in ra.stdout.splitlines() if d.startswith(f"VU_{b}"))
    assert float(hang[1]) == con[b]["giu"]


def test_script_khong_tron_hai_don_vi(tmp_path):
    f = tmp_path / "thu.csv"
    pd.DataFrame([dict(scenario_id="VU_0x9485_-59718", bp=bp, victim_type=vt, seed=s, loss_tu_lenh_sap=1.0, dc_excess=1.0,
                       dc_farm_pnl=0.0, tuong_that=s) for bp in ("khong", "pwr") for vt in ("adaptive", "omniscient") for s in (0, 1)]).to_csv(f, index=False)
    ra = subprocess.run([sys.executable, str(GOC / "ket_qua" / "that" / "doc_vu_pwr.py"), str(f)], cwd=tmp_path,
                        capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert ra.returncode != 0 and "tuong_that" in ra.stderr


def test_script_vu_wbnb_bao_loi_ro(tmp_path):
    ts = pd.read_csv(GOC / "ket_qua" / "that" / "tham_so_vu_swap.csv")
    wbnb = ts.vu_id[ts.vu_id.str.startswith(qm.BE_WBNB)].iloc[0]
    ra = _chay_script(tmp_path, {"0x9485_-59718": {"khong": 1000.0, "pwr": 0.0}, wbnb: {"khong": 5.0, "pwr": 1.0}})
    assert ra.returncode != 0 and "hệ số USD" in ra.stderr and wbnb in ra.stderr


def _bang_seed(**doi):
    d = pd.DataFrame([dict(scenario_id="A", bp=b, victim_type="adaptive", seed=s, x=100.0) for b in ("khong", "pwr") for s in range(5)])
    for (b, s), x in doi.get("gia_tri", {}).items():
        d.loc[(d.bp == b) & (d.seed == s), "x"] = x
    bo = doi.get("bo", [])
    return d[~d.apply(lambda r: (r.bp, r.seed) in bo, axis=1)]


def test_du_seed_thi_qua():
    qm.kiem_du_luot(_bang_seed(), ["x"])


def test_thieu_seed_trong_hoac_trung_thi_bao_loi():
    """khong có seed 4 rất lớn mà pwr thiếu đúng seed đó: trung bình từng cột vẫn tính được và báo cắt 50%, thật ra 0%."""
    lon = {("khong", 4): 600.0}
    with pytest.raises(ValueError, match="thiếu seed.*pwr"):
        qm.kiem_du_luot(_bang_seed(gia_tri=lon, bo=[("pwr", 4)]), ["x"])
    with pytest.raises(ValueError, match="ô trống.*x"):
        qm.kiem_du_luot(_bang_seed(gia_tri={**lon, ("pwr", 4): float("nan")}), ["x"])
    d = _bang_seed()
    with pytest.raises(ValueError, match="trùng"):
        qm.kiem_du_luot(pd.concat([d, d.tail(1)]), ["x"])


def test_script_thieu_seed_thi_dung(tmp_path):
    f = tmp_path / "thu.csv"
    d = pd.DataFrame([dict(scenario_id="VU_0x9485_-59718", bp=b, victim_type=vt, seed=s, loss_tu_lenh_sap=1.0, dc_excess=1.0, dc_farm_pnl=0.0)
                      for b in ("khong", "pwr") for vt in ("adaptive", "omniscient") for s in range(2)])
    d.iloc[:-1].to_csv(f, index=False)
    ra = subprocess.run([sys.executable, str(GOC / "ket_qua" / "that" / "doc_vu_pwr.py"), str(f)], cwd=tmp_path,
                        capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert ra.returncode != 0 and "thiếu seed" in ra.stderr

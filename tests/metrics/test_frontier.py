"""Quét ρ cho RQ1 (TDSC Theorem 1(c), Eq. (3); experiment_guide E1 bước 5–6):
- mỗi kịch bản, co trần sao cho khối lượng farmer không phòng thủ còn ρ ∈ {0,1; …; 0,9};
- ρ quan sát = phí tick tường có / không phòng thủ; phần nạn nhân giữ lại = L_V có / không phòng thủ (ghép cặp seed);
- khớp một ρ* chung bằng bình phương tối thiểu theo Eq. (3) trên 30 kịch bản; frontR2, frontMAE, frontInScen
  (số kịch bản có MAE < 0,1), rhoStarFit."""
import importlib.util
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from metrics.frontier import diem_tu_bang, fit_rho_sao, khoa_frontier, ret_ly_thuyet, rho_sao_kich_ban

_MODEL = Path(os.environ.get("TDSC_MODEL", Path(__file__).resolve().parents[3] / "tdsc_overleaf" / "code" / "model.py"))


def _model():
    if not _MODEL.exists():
        pytest.skip(f"không thấy code/model.py của bài TDSC ở {_MODEL} (đặt TDSC_MODEL)")
    spec = importlib.util.spec_from_file_location("tdsc_model", _MODEL)
    md = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(md)
    return md


def test_ret_ly_thuyet_khop_model():
    model = _model()
    for rs in (0.0, 0.1, 0.3, 0.7):
        for rho in (0.05, 0.2, 0.5, 0.9, 1.0):
            assert ret_ly_thuyet(rho, rs) == pytest.approx(model.retained_victim_fraction(rho, rs))
    assert np.allclose(ret_ly_thuyet(np.array([0.1, 0.5]), 0.3),
                       [model.retained_victim_fraction(0.1, 0.3), model.retained_victim_fraction(0.5, 0.3)])


def test_fit_lay_lai_rho_sao_tu_du_lieu_dung():
    rho = np.tile(np.linspace(0.1, 0.9, 9), 5)
    assert fit_rho_sao(rho, ret_ly_thuyet(rho, 0.3)) == pytest.approx(0.3, abs=1e-4)
    assert fit_rho_sao(rho, ret_ly_thuyet(rho, 0.0)) == pytest.approx(0.0, abs=1e-4)


def diem(rs=0.3, lech=None):
    rows = []
    for s in range(30):
        for rho in np.linspace(0.1, 0.9, 9):
            ret = ret_ly_thuyet(rho, rs) + (lech if (lech is not None and s == 0) else 0.0)
            rows.append(dict(scenario_id=f"S{s}", rho_obs=rho, ret=ret))
    return pd.DataFrame(rows)


def test_khoa_frontier_du_lieu_dung():
    k = khoa_frontier(diem())
    assert k["rhoStarFit"] == pytest.approx(0.3, abs=1e-4)
    assert k["frontR2"] == pytest.approx(1.0) and k["frontMAE"] == pytest.approx(0.0, abs=1e-6)
    assert k["frontInScen"] == 30


def test_frontin_dem_kich_ban_lech():
    k = khoa_frontier(diem(lech=0.3))
    assert k["frontInScen"] == 29 and k["frontR2"] < 1.0 and k["frontMAE"] > 0


def test_diem_tu_bang_ghep_cap_seed():
    rows = []
    for e in range(2):
        rows.append(dict(scenario_id="A", rho_muc=1.0, seed=e, phi_tuong=10.0 * (e + 1), LV_chia_LA=2.0 * (e + 1)))
        rows.append(dict(scenario_id="A", rho_muc=0.5, seed=e, phi_tuong=6.0 * (e + 1), LV_chia_LA=1.0 * (e + 1)))
    d = diem_tu_bang(pd.DataFrame(rows))
    assert len(d) == 1
    r = d.iloc[0]
    assert r.rho_obs == pytest.approx(0.6) and r.ret == pytest.approx(0.5) and r.rho_muc == 0.5


def test_main_ghi_jsonl_e1(tmp_path, monkeypatch):
    import json
    from metrics import frontier
    rows = []
    for s in range(3):
        for e in range(2):
            rows.append(dict(scenario_id=f"S{s}", rho_muc=1.0, seed=e, phi_tuong=10.0, LV_chia_LA=2.0))
            for m in (0.4, 0.7):
                rows.append(dict(scenario_id=f"S{s}", rho_muc=m, seed=e, phi_tuong=10.0 * m,
                                 LV_chia_LA=2.0 * ret_ly_thuyet(m, 0.3)))
    bang = tmp_path / "rho.csv"
    pd.DataFrame(rows).to_csv(bang, index=False)
    monkeypatch.setattr(frontier, "commit_sach", lambda repo: "abc1234")
    ra = tmp_path / "E1" / "e1.jsonl"
    frontier.main([str(bang), "--ra", str(ra), "--machine", "may-thu", "--diem", str(tmp_path / "diem.csv")])
    dong = [json.loads(x) for x in ra.read_text(encoding="utf-8").splitlines()]
    assert {d["key"] for d in dong} == {"rhoStarFit", "frontR2", "frontMAE", "frontInScen"}
    assert all(d["exp"] == "E1" and d["commit"] == "abc1234" and d["machine"] == "may-thu" for d in dong)
    assert next(d for d in dong if d["key"] == "rhoStarFit")["value"] == pytest.approx(0.3, abs=1e-3)
    assert next(d for d in dong if d["key"] == "frontInScen")["value"] == 3
    assert len(pd.read_csv(tmp_path / "diem.csv")) == 6


def test_rho_sao_kich_ban_la_k_khong_doc_nguoc_tu_L_V():
    """ρ* = c_V·L_A/(f·V) = k của kịch bản. L_V đo được lệch khỏi 1/√k − 1 (nạn nhân nạp thiếu) không được làm ρ* đổi."""
    b = pd.DataFrame([dict(scenario_id=s, k=k, seed=sd, rho_muc=r, LV_chia_LA=0.5 * (k ** -0.5 - 1))
                      for s, k in (("A", 0.64), ("B", 0.95)) for sd in range(2) for r in (1.0, 0.5)])
    assert rho_sao_kich_ban(b).to_dict() == {"A": 0.64, "B": 0.95}


def test_rho_sao_kich_ban_mot_kich_ban_hai_k_thi_bao_loi():
    b = pd.DataFrame(dict(scenario_id=["A", "A"], k=[0.64, 0.8]))
    with pytest.raises(ValueError, match="A"):
        rho_sao_kich_ban(b)

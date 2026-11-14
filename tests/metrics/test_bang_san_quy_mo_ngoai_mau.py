import math

import numpy as np
import pandas as pd

from metrics import bang_san, ngoai_mau_rq1 as nm, quy_mo_vu as qm


def _du_lieu_san() -> pd.DataFrame:
    dong = []
    for ds in ("ghim", "100000.0"):
        for vt in ("omniscient", "adaptive"):
            for v in range(6):
                for s in range(3):
                    for bp, x in (("khong", 100.0), ("cap50", 60.0), ("warn15", 0.0)):
                        dong.append(dict(do_sau=ds, bg_nhan=1.0, bp=bp, victim_type=vt, vu=f"V{v}", seed=s,
                                         loi_tang_them=x))
    dong += [dict(do_sau="100000.0", bg_nhan=1.0, bp="khong", victim_type="adaptive", vu="V9", seed=0, loi_tang_them=0.0),
             dict(do_sau="100000.0", bg_nhan=1.0, bp="cap50", victim_type="adaptive", vu="V9", seed=0, loi_tang_them=5.0)]
    return pd.DataFrame(dong)


def test_bang_san_trung_vi_va_bo_ghim():
    b, thieu = bang_san.bang(_du_lieu_san(), 1.0, B=100)
    assert "delay168" in thieu and "cap05" in thieu
    assert set(b["do_sau"]) == {100000.0}
    r = b[(b["victim_type"] == "adaptive") & (b["bp"] == "cap50")].iloc[0]
    assert math.isclose(r["trung_vi_pct"], -40.0) and r["n_cap"] == 18 and r["n_loai"] == 1
    assert r["ci_lo"] <= -40.0 <= r["ci_hi"]
    assert b[b["bp"] == "warn15"]["trung_vi_pct"].eq(-100.0).all()


def test_bang_san_latex():
    b, _ = bang_san.bang(_du_lieu_san(), 1.0, B=50)
    tex = bang_san.ra_latex(b)
    assert "\\toprule" in tex and "\\bottomrule" in tex and "cap50" in tex and "$-40$ [$-40$; $-40$]" in tex


def test_quy_mo_vu_ghep_va_ty_so():
    sim = pd.DataFrame(dict(scenario_id=["VU_0xaaaa_1"] * 4, bp=["khong"] * 4, victim_type=["omniscient"] * 4,
                            seed=[0, 1, 2, 3], k_that=0.5, victim_loss_full=[10.0, 20.0, 30.0, 1000.0]))
    that = pd.DataFrame(dict(vu_id=["0xaaaa_1"], n_victim=[2], thiet_hai_that_usd=[1000.0], chinh_xac=[True]))
    b = qm.bang(sim, that)
    assert len(b) == 1 and b["thiet_hai_sim_token1"].iloc[0] == 25.0 and math.isclose(b["ty_so"].iloc[0], 0.025)
    assert math.isnan(qm.spearman(pd.Series([1, 2]), pd.Series([2, 1])))


def test_ks_va_ty_so_cua_so():
    d, p = nm.ks_hai_mau([1, 2, 3, 4], [1, 2, 3, 4])
    assert d == 0.0 and p == 1.0
    d, p = nm.ks_hai_mau(np.arange(50), np.arange(50) + 100)
    assert d == 1.0 and p < 0.01
    vol = pd.Series({h: 2.0 for h in range(-7, -1)} | {h: 1.0 for h in range(-13, -7)})
    assert nm.ty_so_hai_cua_so(vol) == 2.0
    r = nm.so_sanh(pd.Series([1.0, 2.0, 3.0]), pd.Series([2.0, 2.0]), "x", True)
    assert r["sim_trung_vi_trong_khoang_that"] and r["ty_le_sim_trong_IQR_that"] == 1.0

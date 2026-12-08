"""Phân tích E2 của bài TDSC (Sec. 6.4, experiment_guide.md E2):
- hiệu ứng biện pháp ghép cặp (cùng kịch bản, seed): mức giảm tương đối của trung bình = 1 − mean(có)/mean(không);
- khoảng 95% bootstrap cụm hai tầng: lấy lại kịch bản, rồi lấy lại seed trong từng kịch bản; B = 2000, seed 2026;
- volLossAtt* so với bể bị tấn công không phòng thủ, volLossNo* so với cùng bể không kẻ tấn công, cả hai trên khối
  lượng farmer vol_farmer (Đức chốt 07/12); rewSaved* trên subsidy_total, nạn nhân fee-chasing (adaptive);
- JSONL một dòng mỗi khoá, có commit và machine, run = 1."""
import json
import math
import subprocess

import numpy as np
import pandas as pd
import pytest

from metrics.e2_tdsc import commit_sach, ghi_jsonl, giam_ghep_cap, khoa_e2, mau_cum_hai_tang


def bang(n_kb: int = 3, n_sd: int = 2) -> pd.DataFrame:
    rows = []
    for s in range(n_kb):
        for e in range(n_sd):
            for vt in ("omniscient", "adaptive"):
                # hai loại nạn nhân khác mức (cùng tỉ lệ cắt) để bắt nhầm loại
                he = 1.0 if vt == "omniscient" else 5.0
                d0 = he * (100.0 * (s + 1) + 10 * e)
                v0 = he * (1e5 * (s + 1) + e)
                sap0, sap1 = (-0.45, -0.5) if vt == "omniscient" else (-0.16, -0.2)
                for co in (1, 0):
                    g = dict(scenario_id=f"S{s}", seed=e, victim_type=vt, ke_tan_cong=co)
                    tc = co == 1
                    # phí tường, phần PWR giữ lại (bóng) chỉ ở lượt bị tấn công; fee-chasing 9/10, informed 1/10
                    them0 = dict(phi_tuong=he * 10.0 * (s + 1) if tc else math.nan,
                                 pwr_giu_tuong=(9.0 if vt == "adaptive" else 1.0) if tc else math.nan,
                                 pwr_giu_tong=10.0 if tc else math.nan)
                    rows.append(dict(g, bp="khong", **them0, loi_tang_them=d0 if tc else math.nan,
                                     victim_loss_full=he * 50.0 * (s + 1) if tc else math.nan, subsidy_total=1000.0 * he,
                                     vol_tong=v0 if tc else 2 * v0, vol_farmer=v0 / 10 if tc else v0 / 5,
                                     do_sap=sap0 if tc else math.nan,
                                     dc_paper=he * 18000.0 + s if tc else math.nan))
                    cat = 0.0 if vt == "omniscient" else 0.68  # bản hội nghị: cap50 cắt 100% Δ informed
                    rows.append(dict(g, bp="cap50", phi_tuong=0.75 * them0["phi_tuong"],
                                     loi_tang_them=cat * d0 if tc else math.nan,
                                     victim_loss_full=0.65 * he * 50.0 * (s + 1) if tc else math.nan,
                                     subsidy_total=560.0 * he, vol_tong=0.75 * v0 if tc else 0.9 * 2 * v0,
                                     vol_farmer=0.55 * v0 / 10 if tc else 0.65 * v0 / 5,
                                     do_sap=sap1 if tc else math.nan, dc_paper=17000.0 if tc else math.nan))
            # wallGainShare: lượt bỏ nạn nhân (bp khong_nn), metric = 3% metric có nạn nhân của nạn nhân informed
            rows.append(dict(scenario_id=f"S{s}", seed=e, victim_type="omniscient", ke_tan_cong=1, bp="khong_nn",
                             dc_paper=0.03 * (18000.0 + s)))
    return pd.DataFrame(rows)


# --- bootstrap cụm hai tầng ---

def test_mau_hai_tang_dung_cau_truc():
    kb = np.array(["A"] * 3 + ["B"] * 2 + ["C"] * 4)
    mau = mau_cum_hai_tang(kb, B=200, seed=2026)
    assert len(mau) == 200
    for idx in mau:
        assert len(idx) == 9 or len(idx) in {3 * a + 2 * b + 4 * c for a in range(4) for b in range(4) for c in range(4)
                                              if a + b + c == 3}
        for k, n in (("A", 3), ("B", 2), ("C", 4)):
            assert (kb[idx] == k).sum() % n == 0
    lai = mau_cum_hai_tang(kb, B=200, seed=2026)
    assert all(np.array_equal(a, b) for a, b in zip(mau, lai))
    assert not all(np.array_equal(a, b) for a, b in zip(mau, mau_cum_hai_tang(kb, B=200, seed=7)))


def test_hai_tang_lay_lai_ca_seed_trong_kich_ban():
    # trung bình kịch bản bằng nhau, chỉ seed dao động: lấy lại kịch bản thôi thì khoảng rỗng, hai tầng thì không
    kb = np.repeat(["A", "B", "C", "D"], 5)
    x = np.tile(np.arange(5.0), 4)
    tk = np.array([x[i].mean() for i in mau_cum_hai_tang(kb, B=500, seed=2026)])
    assert np.quantile(tk, 0.975) - np.quantile(tk, 0.025) > 0.5


# --- mức giảm ghép cặp ---

def test_giam_ghep_cap_ty_le_hang():
    d = bang()
    diem, lo, hi = giam_ghep_cap(d, "loi_tang_them", "cap50", "adaptive", ke_tan_cong=1, B=300)
    assert diem == pytest.approx(0.32) and lo == pytest.approx(0.32) and hi == pytest.approx(0.32)


def test_giam_ghep_cap_la_ty_le_cua_trung_binh_khong_phai_trung_binh_ty_le():
    d = pd.DataFrame([dict(scenario_id="A", seed=0, victim_type="adaptive", ke_tan_cong=1, bp="khong", x=100.0),
                      dict(scenario_id="A", seed=0, victim_type="adaptive", ke_tan_cong=1, bp="p", x=0.0),
                      dict(scenario_id="B", seed=0, victim_type="adaptive", ke_tan_cong=1, bp="khong", x=1.0),
                      dict(scenario_id="B", seed=0, victim_type="adaptive", ke_tan_cong=1, bp="p", x=1.0)])
    assert giam_ghep_cap(d, "x", "p", "adaptive", B=50)[0] == pytest.approx(1 - 1.0 / 101.0)


def test_giam_ghep_cap_gia_tri_rong_bao_loi_tru_khi_bo_nan():
    d = bang()
    chon = (d.bp == "cap50") & (d.victim_type == "adaptive") & (d.ke_tan_cong == 1) & (d.scenario_id == "S2")
    d.loc[chon, "victim_loss_full"] = math.nan
    with pytest.raises(ValueError, match="rỗng"):
        giam_ghep_cap(d, "victim_loss_full", "cap50", "adaptive", B=0)
    # bỏ cặp S2: (0,65·50 + 0,65·50 + 0,65·100 + 0,65·100) / (50 + 50 + 100 + 100) → cắt 0,35
    assert giam_ghep_cap(d, "victim_loss_full", "cap50", "adaptive", B=0, bo_nan=True)[0] == pytest.approx(0.35)
    d.loc[chon, "victim_loss_full"] = 0.0
    d.loc[chon & (d.seed == 0), "victim_loss_full"] = math.nan
    assert khoa_e2(d, B=50)["lossCutCfifty"] != pytest.approx(0.35)


def test_ci_bo_mau_bootstrap_co_goc_bang_0():
    # mẫu chỉ rút kịch bản B có trung bình gốc 0 → 0/0; bỏ mẫu đó như bản hội nghị (metrics/gd2._ci)
    d = pd.DataFrame([dict(scenario_id=s, seed=0, victim_type="adaptive", ke_tan_cong=1, bp=bp, x=x)
                      for s, bp, x in (("A", "khong", 10.0), ("A", "p", 5.0), ("B", "khong", 0.0), ("B", "p", 0.0))])
    diem, lo, hi = giam_ghep_cap(d, "x", "p", "adaptive", B=200)
    assert diem == pytest.approx(0.5) and lo == pytest.approx(0.5) and hi == pytest.approx(0.5)


def test_giam_ghep_cap_thieu_cap_bao_loi():
    d = bang()
    d = d[~((d.bp == "khong") & (d.scenario_id == "S1") & (d.seed == 0))]
    with pytest.raises(ValueError, match="cặp"):
        giam_ghep_cap(d, "loi_tang_them", "cap50", "adaptive", B=50)


# --- các khoá ---

def test_khoa_e2_tren_bang_tong_hop():
    k = khoa_e2(bang(), B=300)
    assert k["cutAdaptCfifty"] == pytest.approx(0.32)
    assert k["cutOmniCfifty"] == pytest.approx(1.0)
    assert k["ciLoCfifty"] == pytest.approx(0.32) and k["ciHiCfifty"] == pytest.approx(0.32)
    assert k["lossCutCfifty"] == pytest.approx(0.35)
    assert k["rewSavedCfifty"] == pytest.approx(0.44)
    assert k["volLossAttCfifty"] == pytest.approx(0.45)
    assert k["volLossNoCfifty"] == pytest.approx(0.35)
    assert k["crashCfifty"] == pytest.approx(0.2) and k["crashNone"] == pytest.approx(0.16)
    assert k["deltaMed"] == pytest.approx(205.0) and k["deltaPos"] == 6
    assert 100.0 <= k["deltaLo"] <= 205.0 <= k["deltaHi"] <= 310.0
    assert k["grossMed"] == pytest.approx(18001.0) and k["lossMed"] == pytest.approx(100.0)
    assert not any(x.endswith("Pwr") for x in k)  # chỉ khoá của biện pháp có trong bảng
    assert k["obsRetCfifty"] == pytest.approx(0.75)
    assert k["rewSavedPwrManuf"] == pytest.approx(0.9)
    assert k["wallGainShare"] == pytest.approx(0.03)


# --- JSONL ---

def test_ghi_jsonl_mot_dong_moi_khoa(tmp_path):
    p = tmp_path / "E2" / "e2.jsonl"
    ghi_jsonl({"cutAdaptCfifty": 0.32, "deltaPos": 293}, p, commit="a1b2c3d", machine="laptop-duc", note="thu")
    dong = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
    assert [d["key"] for d in dong] == ["cutAdaptCfifty", "deltaPos"]
    for d in dong:
        assert d["commit"] == "a1b2c3d" and d["machine"] == "laptop-duc" and d["run"] == 1 and d["exp"] == "E2"
    assert dong[1]["value"] == 293


@pytest.mark.parametrize("commit, machine", [("", "laptop-duc"), ("a1b2c3d", ""), (None, "x")])
def test_ghi_jsonl_tu_choi_thieu_commit_machine(tmp_path, commit, machine):
    with pytest.raises(ValueError):
        ghi_jsonl({"x": 1.0}, tmp_path / "e.jsonl", commit=commit, machine=machine)


def test_ghi_jsonl_tu_choi_gia_tri_khong_huu_han(tmp_path):
    with pytest.raises(ValueError, match="cutAdaptPwr"):
        ghi_jsonl({"cutAdaptPwr": math.nan}, tmp_path / "e.jsonl", commit="a1b2c3d", machine="m")


def test_commit_sach_tu_choi_cay_ban(tmp_path):
    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)
    git("init", "-q")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    git("add", "a.py")
    git("commit", "-q", "-m", "a")
    h = commit_sach(tmp_path)
    assert len(h) >= 7
    (tmp_path / "ket_qua" / "gd2").mkdir(parents=True)
    (tmp_path / "ket_qua" / "gd2" / "tomtat.csv").write_text("a\n1\n", encoding="utf-8")
    assert commit_sach(tmp_path) == h          # kết quả đo mới trong ket_qua/ không phải mã đo
    (tmp_path / "b.py").write_text("y = 1\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="commit"):
        commit_sach(tmp_path)                  # mã mới chưa commit thì chặn
    (tmp_path / "b.py").unlink()
    (tmp_path / "a.py").write_text("x = 2\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="commit"):
        commit_sach(tmp_path)


# --- khối tường cũ ---

def test_khoa_e2_cu():
    from metrics.e2_tdsc import khoa_e2_cu
    cat = {"khong": 0.0, "pwr": 0.44, "pwrd": 0.86, "pwrd_rua": 0.48}
    rows = [dict(scenario_id=f"V{s}", seed=e, victim_type=vt, ke_tan_cong=1, bp=bp,
                 loi_tang_them=(1 - c) * 100.0 * (s + 1) * (1 if vt == "adaptive" else 0.0))
            for s in range(3) for e in range(2) for vt in ("adaptive", "omniscient") for bp, c in cat.items()]
    import pandas as pd
    k = khoa_e2_cu(pd.DataFrame(rows), B=200)
    for ten, c in (("cutAdaptPwrOld", 0.44), ("cutAdaptPwrdOld", 0.86), ("cutAdaptPwrdOldLaun", 0.48)):
        assert k[ten] == pytest.approx(c) and k[ten + "Lo"] == pytest.approx(c) and k[ten + "Hi"] == pytest.approx(c)



# --- hai lựa chọn thời hạn cờ PWR+D (Đức 08/12): chọn biến thể nào báo thành khoá *Pwrd ---

def bang_hai_pwrd():
    b = bang()
    pw = b[b.bp == "cap50"].copy()
    pw["bp"] = "pwrd"                      # cắt Δ fee-chasing 0,32
    p1 = b[b.bp == "khong"].copy()
    p1["bp"] = "pwrd1d"
    p1["loi_tang_them"] = 0.5 * p1["loi_tang_them"]  # cắt 0,5
    return pd.concat([b, pw, p1], ignore_index=True)


def test_khoa_e2_chon_bien_the_pwrd():
    df = bang_hai_pwrd()
    k = khoa_e2(df, B=50)
    assert k["cutAdaptPwrd"] == pytest.approx(0.32)
    assert not any("1d" in x for x in k)
    assert khoa_e2(df, B=50, pwrd="pwrd1d")["cutAdaptPwrd"] == pytest.approx(0.5)
    with pytest.raises(ValueError):
        khoa_e2(df, B=50, pwrd="pwrd2d")


def test_main_e2_co_co_pwrd(tmp_path, monkeypatch):
    import json
    from metrics import e2_tdsc
    df = bang_hai_pwrd()
    df["breached"] = 1
    vao = tmp_path / "tdsc.csv"
    df.to_csv(vao, index=False)
    monkeypatch.setattr(e2_tdsc, "commit_sach", lambda repo: "abc1234")
    ra = tmp_path / "e2.jsonl"
    e2_tdsc.main(["--vao", str(vao), "--ra", str(ra), "--machine", "m", "--B", "50", "--pwrd", "pwrd1d"])
    dong = {d["key"]: d for d in map(json.loads, ra.read_text(encoding="utf-8").splitlines())}
    assert dong["cutAdaptPwrd"]["value"] == pytest.approx(0.5)
    assert "pwrd1d" in dong["cutAdaptPwrd"]["note"]

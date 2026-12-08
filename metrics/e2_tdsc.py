"""Phân tích E2 của bài TDSC (Table 2, Sec. 6.4) từ bảng tóm tắt của `scenarios/quet_gd2.py --tdsc`.

- Hiệu ứng ghép cặp: mỗi lượt có phòng thủ so với lượt không phòng thủ cùng kịch bản và seed; con số báo là mức giảm
  tương đối của trung bình, 1 − mean(có)/mean(không), một số cho cả lưới.
- Khoảng 95%: bootstrap cụm hai tầng (lấy lại kịch bản, rồi lấy lại seed trong từng kịch bản), B = 2000, seed 2026.
- Ánh xạ cột (khớp bản hội nghị, kiểm trên lượt thử 30 kịch bản × seed 0):
  cut* / ciLo*, ciHi*: `loi_tang_them` (Δ); lossCut*: `victim_loss_full`, chỉ các cặp mà cả hai lượt đều sập ≥ 10%
  (lượt không sập để trống, như bản hội nghị); rewSaved*: `subsidy_total`; volLossAtt* / volLossNo*: `vol_farmer` (khối
  lượng do thưởng tạo ra; Đức chốt 07/12, khác cột Volume = vol_tong của bản hội nghị vì ở bể không kẻ tấn công dòng nền
  lấn át vol_tong), so bể bị tấn công / cùng bể không kẻ tấn công; các khoá này trên nạn nhân fee-chasing
  (`adaptive`) như bảng bản hội nghị; cutOmni* trên nạn nhân informed (`omniscient`).
  crash*: −trung vị `do_sap`, fee-chasing (bản hội nghị: "median adaptive crash 16% → 47% under warn40").
  obsRet*: phí trong tick tường (`phi_tuong`) có / không phòng thủ, fee-chasing (Def. observed fee retention).
  rewSavedPwrManuf: luật PWR áp lên dòng không phòng thủ (`pwr_giu_tuong` / `pwr_giu_tong`, tổng trên lưới):
  phần thưởng PWR giữ lại do lot của tường khớp (trong lượt PWR farmer gần như ngừng mua vào tường nên phần giữ lại
  thật ≈ 0). wallGainShare: trung vị dc_paper(bỏ nạn nhân) / dc_paper(có nạn nhân informed), cùng kịch bản và seed.
  deltaMed/Lo/Hi/Pos, grossMed (`dc_paper`), lossMed: lượt không phòng thủ của nạn nhân informed (seed 0 cho 322 và
  160 token1, bản hội nghị 365 và 177); đối chiếu lại trên lưới đủ 10 seed.
- JSONL: một dòng mỗi khoá, có `commit` (cây làm việc phải sạch) và `machine`, `run` = 1.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

B_E2, SEED_E2 = 2000, 2026
BP_GOC = "khong"
BP_KHONG_NN = "khong_nn"  # lượt không phòng thủ bỏ nạn nhân (wallGainShare, supp S2)
KHOA_GHEP = ["scenario_id", "seed"]
TEN_BP = {"cap50": "Cfifty", "cap05": "Cfive", "delay168": "Dly", "warn40": "Wrn", "dyncap": "Dyn", "pen168": "Pen",
          "width": "Wid", "pwr": "Pwr", "pwrd": "Pwrd"}
FEE_CHASING, INFORMED = "adaptive", "omniscient"
# Đức 08/12: hai lựa chọn thời hạn cờ PWR+D chạy song song; `pwrd` = đến khi tường rút, `pwrd1d` = một ngày
BIEN_THE_PWRD = {"pwrd": "flag until wall withdrawal", "pwrd1d": "flag 24 h"}


def mau_cum_hai_tang(kb, B: int = B_E2, seed: int = SEED_E2) -> list[np.ndarray]:
    kb = np.asarray(kb)
    rng = np.random.default_rng(seed)
    nhom = [np.flatnonzero(kb == k) for k in pd.unique(kb)]
    out = []
    for _ in range(B):
        chon = rng.integers(0, len(nhom), len(nhom))
        out.append(np.concatenate([nhom[c][rng.integers(0, len(nhom[c]), len(nhom[c]))] for c in chon]))
    return out


def _loc(df: pd.DataFrame, loai: str, ke_tan_cong: int) -> pd.DataFrame:
    d = df[df.victim_type == loai]
    if "ke_tan_cong" in d.columns:
        return d[d.ke_tan_cong.astype(int) == ke_tan_cong]
    if ke_tan_cong != 1:
        raise ValueError("bảng không có cột ke_tan_cong (lượt không kẻ tấn công)")
    return d


def giam_ghep_cap(df: pd.DataFrame, cot: str, bp: str, loai: str, ke_tan_cong: int = 1, B: int = B_E2,
                  seed: int = SEED_E2, bo_nan: bool = False) -> tuple[float, float, float]:
    d = _loc(df, loai, ke_tan_cong)
    a = d[d.bp == bp].set_index(KHOA_GHEP)[cot].astype(float)
    b = d[d.bp == BP_GOC].set_index(KHOA_GHEP)[cot].astype(float)
    if a.index.duplicated().any() or b.index.duplicated().any():
        raise ValueError(f"trùng (kịch bản, seed) ở {bp}/{loai}")
    if set(a.index) != set(b.index):
        raise ValueError(f"thiếu cặp {bp}/{BP_GOC} ({loai}, ke_tan_cong={ke_tan_cong}): "
                         f"{sorted(set(a.index) ^ set(b.index))[:5]}")
    b = b.loc[a.index]
    ok = ~(a.isna().to_numpy() | b.isna().to_numpy())
    if not ok.all() and not bo_nan:
        raise ValueError(f"{cot} rỗng ở {int((~ok).sum())} cặp {bp}/{loai}")
    xa, xb = a.to_numpy()[ok], b.to_numpy()[ok]
    diem = 1.0 - xa.mean() / xb.mean()
    if B <= 0:
        return diem, math.nan, math.nan
    kb = a.index.get_level_values("scenario_id").to_numpy()[ok]
    with np.errstate(divide="ignore", invalid="ignore"):
        tk = np.array([1.0 - xa[i].mean() / xb[i].mean() for i in mau_cum_hai_tang(kb, B, seed)])
    tk = tk[np.isfinite(tk)]  # mẫu có trung bình gốc 0 không cho tỉ lệ; bỏ như metrics/gd2._ci
    return diem, float(np.quantile(tk, 0.025)), float(np.quantile(tk, 0.975))


def khoa_e2(df: pd.DataFrame, B: int = B_E2, seed: int = SEED_E2, pwrd: str = "pwrd") -> dict[str, float]:
    if pwrd not in BIEN_THE_PWRD:
        raise ValueError(f"biến thể PWR+D không có: {pwrd} (chọn {sorted(BIEN_THE_PWRD)})")
    if pwrd != "pwrd" and pwrd not in set(df.bp):
        raise ValueError(f"bảng không có lượt {pwrd}")
    ten_bp = {(pwrd if bp == "pwrd" else bp): ten for bp, ten in TEN_BP.items()}
    k: dict[str, float] = {}
    co_khong_att = "ke_tan_cong" in df.columns and (df.ke_tan_cong.astype(int) == 0).any()
    for bp, ten in ten_bp.items():
        if bp not in set(df.bp):
            continue
        k[f"cutOmni{ten}"] = giam_ghep_cap(df, "loi_tang_them", bp, INFORMED, B=0)[0]
        k[f"cutAdapt{ten}"], k[f"ciLo{ten}"], k[f"ciHi{ten}"] = giam_ghep_cap(df, "loi_tang_them", bp, FEE_CHASING,
                                                                            B=B, seed=seed)
        k[f"lossCut{ten}"] = giam_ghep_cap(df, "victim_loss_full", bp, FEE_CHASING, B=0, bo_nan=True)[0]
        k[f"rewSaved{ten}"] = giam_ghep_cap(df, "subsidy_total", bp, FEE_CHASING, B=0)[0]
        k[f"volLossAtt{ten}"] = giam_ghep_cap(df, "vol_farmer", bp, FEE_CHASING, B=0)[0]
        if co_khong_att:
            k[f"volLossNo{ten}"] = giam_ghep_cap(df, "vol_farmer", bp, FEE_CHASING, ke_tan_cong=0, B=0)[0]
        d = _loc(df, FEE_CHASING, 1)
        k[f"crash{ten}"] = -float(d[d.bp == bp].do_sap.median())
        if "phi_tuong" in df.columns:
            k[f"obsRet{ten}"] = 1.0 - giam_ghep_cap(df, "phi_tuong", bp, FEE_CHASING, B=0)[0]
    d = _loc(df, FEE_CHASING, 1)
    k["crashNone"] = -float(d[d.bp == BP_GOC].do_sap.median())
    g = _loc(df, INFORMED, 1)
    g = g[g.bp == BP_GOC]
    dl = g.loi_tang_them.to_numpy(float)
    k["deltaMed"] = float(np.median(dl))
    tk = [np.median(dl[i]) for i in mau_cum_hai_tang(g.scenario_id.to_numpy(), B, seed)]
    k["deltaLo"], k["deltaHi"] = float(np.quantile(tk, 0.025)), float(np.quantile(tk, 0.975))
    k["deltaPos"] = int((dl > 0).sum())
    k["grossMed"] = float(g.dc_paper.median())
    k["lossMed"] = float(g.victim_loss_full.median())
    d = _loc(df, FEE_CHASING, 1)
    d = d[d.bp == BP_GOC]
    if "pwr_giu_tong" in d.columns and d.pwr_giu_tong.notna().any():
        k["rewSavedPwrManuf"] = float(d.pwr_giu_tuong.sum() / d.pwr_giu_tong.sum())
    nn = df[df.bp == BP_KHONG_NN]
    if len(nn):
        co = g.set_index(KHOA_GHEP).dc_paper.astype(float)
        bo = nn.set_index(KHOA_GHEP).dc_paper.astype(float)
        if set(co.index) != set(bo.index) or bo.index.duplicated().any():
            raise ValueError("lượt bỏ nạn nhân không ghép đủ cặp với lượt không phòng thủ (informed)")
        k["wallGainShare"] = float((bo / co.loc[bo.index]).median())
    return k


def khoa_e2_cu(df: pd.DataFrame, B: int = B_E2, seed: int = SEED_E2) -> dict[str, float]:
    """Khối tường cũ (quet_gd2 --tdsc_cu): mức cắt Δ ghép cặp cho nạn nhân fee-chasing, khoảng bootstrap cụm hai tầng."""
    k: dict[str, float] = {}
    for bp, ten in (("pwr", "cutAdaptPwrOld"), ("pwrd", "cutAdaptPwrdOld"), ("pwrd_rua", "cutAdaptPwrdOldLaun")):
        if bp in set(df.bp):
            k[ten], k[ten + "Lo"], k[ten + "Hi"] = giam_ghep_cap(df, "loi_tang_them", bp, FEE_CHASING, B=B, seed=seed)
    return k


def ghi_jsonl(khoa: dict, path, commit: str, machine: str, note: str = "", exp: str = "E2") -> Path:
    if not commit or not isinstance(commit, str) or not machine or not isinstance(machine, str):
        raise ValueError("cần commit và machine (kit95 ingest từ chối dòng thiếu)")
    dong = []
    for ten, v in khoa.items():
        if isinstance(v, (bool, np.bool_)) or not np.isfinite(v):
            raise ValueError(f"giá trị không hữu hạn: {ten} = {v}")
        v = int(v) if isinstance(v, (int, np.integer)) else float(v)
        dong.append(json.dumps({"key": ten, "value": v, "commit": commit, "machine": machine, "run": 1, "exp": exp,
                                "note": note}, ensure_ascii=False))
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(dong) + "\n", encoding="utf-8")
    return p


def commit_sach(repo) -> str:
    def git(*a: str) -> str:
        return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True).stdout.strip()
    # kết quả đo (ket_qua/) là dữ liệu, không phải mã đo; mọi thay đổi khác (kể cả file mã chưa theo dõi) thì chặn
    ban = "\n".join(d for d in git("status", "--porcelain", "--untracked-files=all").splitlines()
                    if not d[3:].strip('"').startswith("ket_qua/"))
    if ban:
        raise RuntimeError("cây làm việc còn thay đổi chưa commit; commit mã đo trước khi ghi số vào bài:\n" + ban)
    return git("rev-parse", "--short", "HEAD")


def main(argv=None) -> Path:
    from metrics.gd2 import them_cot
    ap = argparse.ArgumentParser(description="E2 TDSC: bảng tóm tắt --tdsc → JSONL cho kit95 ingest")
    ap.add_argument("--vao", default="ket_qua/gd2/tomtat_tdsc_f001.csv")
    ap.add_argument("--ra", required=True, help="vd ../tdsc_overleaf/results/E2/e2.jsonl")
    ap.add_argument("--machine", required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--B", type=int, default=B_E2)
    ap.add_argument("--cu", default=None, help="bảng khối tường cũ (quet_gd2 --tdsc_cu), nếu đã chạy")
    ap.add_argument("--pwrd", default="pwrd", choices=sorted(BIEN_THE_PWRD),
                    help="biến thể báo thành khoá *Pwrd: pwrd (cờ đến khi tường rút) hoặc pwrd1d (cờ một ngày)")
    a = ap.parse_args(argv)
    commit = commit_sach(Path(__file__).resolve().parents[1])
    df = them_cot(pd.read_csv(a.vao))
    n_kb, n_sd = df.scenario_id.nunique(), df.seed.nunique()
    note = (a.note or f"{n_kb} scen x {n_sd} seeds, paired, cluster bootstrap B={a.B} seed {SEED_E2}") +         f"; PWR+D = {a.pwrd} ({BIEN_THE_PWRD[a.pwrd]})"
    khoa = khoa_e2(df, B=a.B, pwrd=a.pwrd)
    if a.cu:
        khoa.update(khoa_e2_cu(them_cot(pd.read_csv(a.cu)), B=a.B))
    return ghi_jsonl(khoa, a.ra, commit=commit, machine=a.machine, note=note)


if __name__ == "__main__":
    print(main())

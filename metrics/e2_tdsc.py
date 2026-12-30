"""Phân tích E2 của bài TDSC (Table 2, Sec. 6.4) từ bảng tóm tắt của `scenarios/quet_gd2.py --tdsc`.

- Hiệu ứng ghép cặp: mỗi lượt có phòng thủ so với lượt không phòng thủ cùng kịch bản và seed; con số báo là mức giảm
  tương đối của trung bình, 1 − mean(có)/mean(không), một số cho cả lưới.
- Khoảng 95%: bootstrap cụm hai tầng (lấy lại kịch bản, rồi lấy lại seed trong từng kịch bản), B = 2000, seed 2026.
- Ánh xạ cột (khớp bản hội nghị, kiểm trên lượt thử 30 kịch bản × seed 0):
  cut* / ciLo*, ciHi*: `loi_tang_them` (Δ); lossCut*: `victim_loss_full`, chỉ các cặp mà cả hai lượt đều sập ≥ 10%
  (lượt không sập để trống, như bản hội nghị); lossTick*: `thiet_hai_ca_tick`, dùng thay lossCut* khi tường nhỏ hơn cỡ đầy đủ; rewSaved*: `subsidy_total`; volLossAtt* / volLossNo*: `vol_farmer` (khối
  lượng do thưởng tạo ra; Đức chốt 07/12, khác cột Volume = vol_tong của bản hội nghị vì ở bể không kẻ tấn công dòng nền
  lấn át vol_tong), so bể bị tấn công / cùng bể không kẻ tấn công; các khoá này trên nạn nhân fee-chasing
  (`adaptive`) như bảng bản hội nghị; volIndNo*: `mat_do_thuong`, chỉ có khi bảng có mốc `tat_thuong` (25/12, đề xuất
  thay volLossNo*, chờ chốt); cutOmni* trên nạn nhân informed (`omniscient`).
  crash*: −trung vị `do_sap`, fee-chasing (bản hội nghị: "median adaptive crash 16% → 47% under warn40").
  obsRet*: phí trong tick tường (`phi_tuong`) có / không phòng thủ, fee-chasing (Def. observed fee retention).
  rewSavedPwrManuf: luật PWR áp lên dòng không phòng thủ (`pwr_giu_tuong` / `pwr_giu_tong`, tổng trên lưới):
  phần thưởng PWR giữ lại do lot của tường khớp (trong lượt PWR farmer gần như ngừng mua vào tường nên phần giữ lại
  thật ≈ 0). wallGainShare: trung vị loi_tang_them(bỏ nạn nhân) / loi_tang_them(có nạn nhân informed), cùng kịch bản và seed.
  deltaMed/Lo/Hi/Pos, grossMed (`dc_paper`), lossMed: lượt không phòng thủ của nạn nhân informed (seed 0 cho 322 và
  160 token1, bản hội nghị 365 và 177); đối chiếu lại trên lưới đủ 10 seed.
- JSONL: một dòng mỗi khoá, có `commit` (cây làm việc phải sạch) và `machine`, `run` = 1.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from metrics.gd2 import thiet_hai_ca_tick

B_E2, SEED_E2 = 2000, 2026
BP_GOC = "khong"
BP_KHONG_NN = "khong_nn"
BP_TAT = "tat_thuong"
KHOA_GHEP = ["scenario_id", "seed"]
TEN_BP = {"cap50": "Cfifty", "cap05": "Cfive", "delay168": "Dly", "warn40": "Wrn", "dyncap": "Dyn", "pen168": "Pen",
          "width": "Wid", "pwr": "Pwr", "pwrd": "Pwrd"}
FEE_CHASING, INFORMED = "adaptive", "omniscient"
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
    tk = tk[np.isfinite(tk)]
    return diem, float(np.quantile(tk, 0.025)), float(np.quantile(tk, 0.975))


def mat_do_thuong(df: pd.DataFrame, bp: str) -> float:
    """Phần khối lượng do thưởng tạo ra mà bp làm mất ở bể không có kẻ tấn công: (không phòng thủ − bp) / (không phòng thủ − tắt
    thưởng), tính trên khối lượng cả bể. vol_farmer không dùng được vì farmer cũng mua chênh giá, việc đó không cần thưởng."""
    x, tat = (giam_ghep_cap(df, "vol_tong", b, FEE_CHASING, ke_tan_cong=0, B=0)[0] for b in (bp, BP_TAT))
    return x / tat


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
        if {"LV_chia_LA", "L_A", "do_sap"} <= set(df.columns):
            k[f"lossTick{ten}"] = giam_ghep_cap(df.assign(loss_ca_tick=thiet_hai_ca_tick(df)), "loss_ca_tick", bp, FEE_CHASING, B=0)[0]
        k[f"rewSaved{ten}"] = giam_ghep_cap(df, "subsidy_total", bp, FEE_CHASING, B=0)[0]
        k[f"volLossAtt{ten}"] = giam_ghep_cap(df, "vol_farmer", bp, FEE_CHASING, B=0)[0]
        if co_khong_att:
            k[f"volLossNo{ten}"] = giam_ghep_cap(df, "vol_farmer", bp, FEE_CHASING, ke_tan_cong=0, B=0)[0]
            if BP_TAT in set(df.bp):
                k[f"volIndNo{ten}"] = mat_do_thuong(df, bp)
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
        co = g.set_index(KHOA_GHEP).loi_tang_them.astype(float)
        bo = nn.set_index(KHOA_GHEP).loi_tang_them.astype(float)
        if set(co.index) != set(bo.index) or bo.index.duplicated().any():
            raise ValueError("lượt bỏ nạn nhân không ghép đủ cặp với lượt không phòng thủ (informed)")
        k["wallGainShare"] = float((bo / co.loc[bo.index]).median())
    return k


def chon_tuong(df: pd.DataFrame) -> pd.DataFrame:
    """Bảng đo ở nhiều cỡ tường (cột m_LA): ở mỗi (kịch bản, biện pháp, loại nạn nhân), kẻ tấn công lấy cỡ có Δ trung bình cao nhất
    trên nửa đầu số seed; trả về các lượt cỡ đó ở nửa seed còn lại."""
    seed = sorted(df.seed.unique())
    if len(seed) < 2:
        raise ValueError("cần ít nhất 2 seed để chọn cỡ tường và đo trên hai nửa khác nhau")
    khoa = ["scenario_id", "bp", "victim_type"]
    co = df.groupby(khoa).m_LA.agg(lambda x: tuple(sorted(set(x))))
    if co.nunique() != 1:
        raise ValueError(f"các biện pháp đo ở những cỡ tường khác nhau: {sorted(set(co))[:3]}")
    tb = df[df.seed.isin(seed[:len(seed) // 2])].groupby(khoa + ["m_LA"]).loi_tang_them.mean()
    chon = pd.MultiIndex.from_tuples(tb.groupby(khoa).idxmax(), names=khoa + ["m_LA"]).to_frame(index=False)
    return df[df.seed.isin(seed[len(seed) // 2:])].merge(chon, on=khoa + ["m_LA"]).assign(ke_tan_cong=1)


def khoa_e2_chon(chon, vao, B: int = B_E2, seed: int = SEED_E2, pwrd: str = "pwrd") -> dict[str, float]:
    """Như khoa_e2 nhưng mọi cột có kẻ tấn công lấy ở cỡ tường kẻ tấn công tự chọn (các file --F, --F_pwr); chỉ lượt bể không kẻ tấn
    công lấy từ file --tdsc `vao`. Biện pháp chưa đo ở nhiều cỡ tường thì không có khóa, không lấy số ở cỡ cố định bù vào."""
    from metrics.gd2 import them_cot
    t = chon_tuong(them_cot(pd.concat([pd.read_csv(f, low_memory=False) for f in chon], ignore_index=True)))
    v = them_cot(pd.read_csv(vao, low_memory=False))
    v = v[(v.ke_tan_cong.astype(int) == 0) & v.bp.isin([*t.bp.unique(), BP_TAT])]
    return khoa_e2(pd.concat([t, v], ignore_index=True), B=B, seed=seed, pwrd=pwrd)


def khoa_wid(chon, vao, B: int = B_E2, seed: int = SEED_E2) -> dict[str, dict[str, float]]:
    """Hàng phí theo độ rộng: mỗi ô (α, w0) một bộ khóa *Wid ở cỡ tường kẻ tấn công tự chọn (file --F_wid `chon`), lượt bể không kẻ tấn công lấy từ
    file --tdsc_wid `vao`. Mốc là lượt không phòng thủ của chính hai lưới này, vì ở đó nạn nhân tự chọn độ rộng, khác lưới chung của Bảng 2."""
    from metrics.gd2 import them_cot
    t = chon_tuong(them_cot(pd.concat([pd.read_csv(f, low_memory=False) for f in chon], ignore_index=True)))
    v = them_cot(pd.read_csv(vao, low_memory=False))
    d = pd.concat([t, v[v.ke_tan_cong.astype(int) == 0]], ignore_index=True)
    return {o: khoa_e2(d[d.bp.isin([BP_GOC, o])].replace({"bp": {o: "width"}}), B=B, seed=seed) for o in t.bp.unique() if o != BP_GOC}


def khoa_e2_cu(df: pd.DataFrame, B: int = B_E2, seed: int = SEED_E2) -> dict[str, float]:
    """Khối tường cũ (quet_gd2 --tdsc_cu): mức cắt Δ ghép cặp cho nạn nhân fee-chasing, khoảng bootstrap cụm hai tầng."""
    k: dict[str, float] = {}
    for bp, ten in (("pwr", "cutAdaptPwrOld"), ("pwrd", "cutAdaptPwrdOld"), ("pwrd_rua", "cutAdaptPwrdOldLaun")):
        if bp in set(df.bp):
            k[ten], k[ten + "Lo"], k[ten + "Hi"] = giam_ghep_cap(df, "loi_tang_them", bp, FEE_CHASING, B=B, seed=seed)
    return k


HE_SO_GOC = 4.0
BP_CU_HE_SO = (BP_GOC, "pwr", "pwrd")
CHI_SO_HE_SO = {"cut": ("loi_tang_them", 1, False), "lossCut": ("victim_loss_full", 1, True),
                "volLossAtt": ("vol_farmer", 1, False), "volLossNo": ("vol_farmer", 0, False)}


def he_so_cua_bp(bp: str) -> float | None:
    """Hệ số cảnh báo của biện pháp trong lưới độ nhạy PWR+D: pwr = 1 (PWR+D với he_so 1 cho nạn nhân thấy đúng chi
    phí của PWR), pwrd = 4 (bài TDSC), pwrd<n> = n / 10 (quet_gd2.bien_phap_he_so); biện pháp khác: None."""
    if bp == "pwr":
        return 1.0
    if bp == "pwrd":
        return HE_SO_GOC
    m = re.fullmatch(r"pwrd(\d+)", bp)
    return int(m.group(1)) / 10 if m else None


def _giam_mau(x: np.ndarray, x0: np.ndarray) -> float:
    ok = ~(np.isnan(x) | np.isnan(x0))
    with np.errstate(divide="ignore", invalid="ignore"):
        return 1.0 - x[ok].mean() / x0[ok].mean() if ok.any() else math.nan


def _ti_so(g: dict, b: str) -> tuple[float, float]:
    """so_4 = g(b) / g(4); them_pwr = (g(b) − g(PWR)) / (g(4) − g(PWR))."""
    mau = g["pwrd"] - g["pwr"]
    with np.errstate(divide="ignore", invalid="ignore"):
        return (g[b] / g["pwrd"] if g["pwrd"] != 0 else math.nan,
                (g[b] - g["pwr"]) / mau if abs(mau) > 1e-12 else math.nan)


def bang_he_so(cu: pd.DataFrame, moi: pd.DataFrame, B: int = B_E2, seed: int = SEED_E2) -> pd.DataFrame:
    """Độ nhạy PWR+D theo hệ số cảnh báo: `moi` (quet_gd2 --tdsc_heso, pwrd15/20/100…) ghép với hàng khong/pwr/pwrd
    của `cu` (quet_gd2 --tdsc), cả hai đã qua them_cot. Mỗi loại nạn nhân × chỉ số × hệ số: mức giảm ghép cặp và khoảng
    95% như Table 2 (giam_ghep_cap), cộng so_4 = mức(h)/mức(4) và them_pwr = (mức(h) − mức(PWR))/(mức(4) − mức(PWR)),
    khoảng của hai tỉ số lấy từ cùng một mẫu bootstrap cụm hai tầng cho mọi hệ số."""
    if not set(BP_CU_HE_SO) <= set(cu.bp):
        raise ValueError(f"file --tdsc thiếu {sorted(set(BP_CU_HE_SO) - set(cu.bp))}")
    trung = set(moi.bp) & set(BP_CU_HE_SO)
    if trung:
        raise ValueError(f"file --tdsc_heso có {sorted(trung)}; các lượt này lấy từ file --tdsc")
    la = sorted(b for b in set(moi.bp) if he_so_cua_bp(b) is None)
    if la:
        raise ValueError(f"biện pháp không phải PWR+D theo hệ số: {la}")
    df = pd.concat([cu[cu.bp.isin(BP_CU_HE_SO)], moi], ignore_index=True)
    hs = {b: he_so_cua_bp(b) for b in pd.unique(df.bp) if b != BP_GOC}
    if len(set(hs.values())) != len(hs):
        raise ValueError(f"trùng he_so giữa các biện pháp: {hs}")
    bps = sorted(hs, key=hs.get)
    dong = []
    for loai in (FEE_CHASING, INFORMED):
        for chi_so, (cot, ktc, bo_nan) in CHI_SO_HE_SO.items():
            muc = {b: giam_ghep_cap(df, cot, b, loai, ke_tan_cong=ktc, B=B, seed=seed, bo_nan=bo_nan) for b in bps}
            d = _loc(df, loai, ktc)
            W = d.pivot(index=KHOA_GHEP, columns="bp", values=cot).astype(float)
            x0 = W[BP_GOC].to_numpy()
            mau = [] if B <= 0 else mau_cum_hai_tang(W.index.get_level_values("scenario_id").to_numpy(), B, seed)
            tk = {b: [] for b in bps}
            for i in mau:
                g = {b: _giam_mau(W[b].to_numpy()[i], x0[i]) for b in bps}
                for b in bps:
                    tk[b].append(_ti_so(g, b))
            diem = {b: muc[b][0] for b in bps}
            for b in bps:
                s4, th = _ti_so(diem, b)
                r = dict(loai=loai, chi_so=chi_so, bp=b, he_so=hs[b], diem=muc[b][0], lo=muc[b][1], hi=muc[b][2],
                         n_cap=int((W[b].notna() & W[BP_GOC].notna()).sum()), so_4=s4, them_pwr=th)
                for ten, j in (("so_4", 0), ("them_pwr", 1)):
                    v = np.array([t[j] for t in tk[b]], dtype=float)
                    v = v[np.isfinite(v)]
                    r[f"{ten}_lo"], r[f"{ten}_hi"] = ((float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975)))
                                                      if len(v) else (math.nan, math.nan))
                dong.append(r)
    return pd.DataFrame(dong)


def main_he_so(argv=None) -> pd.DataFrame:
    from metrics.gd2 import them_cot
    ap = argparse.ArgumentParser(description="Độ nhạy PWR+D theo hệ số cảnh báo: file --tdsc_heso ghép file --tdsc")
    ap.add_argument("--he_so", required=True, help="vd ket_qua/gd2/tomtat_tdsc_heso_f001.csv")
    ap.add_argument("--vao", default="ket_qua/gd2/tomtat_tdsc_f001_v2.csv", help="file --tdsc cùng nền")
    ap.add_argument("--B", type=int, default=B_E2)
    ap.add_argument("--bang_ra", default=None, help="ghi bảng ra CSV")
    a = ap.parse_args(argv)
    b = bang_he_so(them_cot(pd.read_csv(a.vao)), them_cot(pd.read_csv(a.he_so)), B=a.B)
    if a.bang_ra:
        Path(a.bang_ra).parent.mkdir(parents=True, exist_ok=True)
        b.to_csv(a.bang_ra, index=False)
    return b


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
    ban = "\n".join(d for d in git("status", "--porcelain", "--untracked-files=all").splitlines()
                    if not d[3:].strip('"').startswith("ket_qua/"))
    if ban:
        raise RuntimeError("cây làm việc còn thay đổi chưa commit; commit mã đo trước khi ghi số vào bài:\n" + ban)
    return git("rev-parse", "--short", "HEAD")


def main(argv=None) -> Path:
    from metrics.gd2 import them_cot
    ap = argparse.ArgumentParser(description="E2 TDSC: bảng tóm tắt --tdsc → JSONL cho kit95 ingest")
    ap.add_argument("--vao", default="ket_qua/gd2/tomtat_tdsc_f001_v2.csv")
    ap.add_argument("--ra", required=True, help="vd ../07_paper/journal/results/E2/e2.jsonl")
    ap.add_argument("--machine", required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--B", type=int, default=B_E2)
    ap.add_argument("--chon", nargs="+", default=None,
                    help="các file --F, --F_pwr cùng nền: mọi khóa có kẻ tấn công lấy ở cỡ tường kẻ tấn công tự chọn")
    ap.add_argument("--cu", default=None, help="bảng khối tường cũ (quet_gd2 --tdsc_cu), nếu đã chạy")
    ap.add_argument("--pwrd", default="pwrd", choices=sorted(BIEN_THE_PWRD),
                    help="biến thể báo thành khoá *Pwrd: pwrd (cờ đến khi tường rút) hoặc pwrd1d (cờ một ngày)")
    a = ap.parse_args(argv)
    commit = commit_sach(Path(__file__).resolve().parents[1])
    df = them_cot(pd.read_csv(a.vao))
    n_kb, n_sd = df.scenario_id.nunique(), df.seed.nunique()
    note = (a.note or f"{n_kb} scen x {n_sd} seeds, paired, cluster bootstrap B={a.B} seed {SEED_E2}") +         f"; PWR+D = {a.pwrd} ({BIEN_THE_PWRD[a.pwrd]})"
    khoa = khoa_e2_chon(a.chon, a.vao, B=a.B, pwrd=a.pwrd) if a.chon else khoa_e2(df, B=a.B, pwrd=a.pwrd)
    note += "; wall size chosen by the attacker" if a.chon else "; wall size fixed at the scenario value"
    if a.cu:
        khoa.update(khoa_e2_cu(them_cot(pd.read_csv(a.cu)), B=a.B))
    return ghi_jsonl(khoa, a.ra, commit=commit, machine=a.machine, note=note)


if __name__ == "__main__":
    import sys
    if "--he_so" in sys.argv:
        pd.set_option("display.width", 250, "display.max_columns", 20)
        print(main_he_so().round(3).to_string(index=False))
    else:
        print(main())

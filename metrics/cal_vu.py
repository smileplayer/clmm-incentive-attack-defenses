"""Bảng hiệu chỉnh từng vụ của E7 (bài TDSC, Table 4): mô phỏng các vụ thật rồi so lỗ nạn nhân với số USD Lu et al. đo.

Một token1 của mô phỏng ứng với số USD khác nhau tùy vụ, nên đổi ra USD từng vụ trước khi cộng (`quy_mo_vu.he_so_usd`). Lỗ của mỗi vụ là trung bình các seed.
Khóa: calPredUSD (tổng lỗ mô phỏng, USD), luLossUSD (tổng lỗ thật của cùng các vụ), calMedRelErr (trung vị |mô phỏng − thật| / thật), calSpear (tương quan
hạng theo vụ), histCutLoss, histCutLossUSD (phần lỗ PWR cắt được). Một vụ chiếm phần lớn tổng USD nên kèm tiTrongLonNhat và histCutLossBoLonNhat (bỏ vụ đó).

Chạy: python -m metrics.cal_vu [--vao file.csv]"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from metrics.quy_mo_vu import doc_thiet_hai_that, he_so_usd, kiem_du_luot, spearman, tham_so_tuong_that

GOC = Path(__file__).resolve().parents[1] / "ket_qua" / "that"
VAO = GOC / "kich_ban_vu_min_swap_cVgop_lu_dong_pwr_tuong_v2_2chieu_s5_gx_10seed.csv"
VAO_CU = GOC / "kich_ban_vu.csv"
COT = ("loss_theo_lo_1h", "loss_tu_lenh_sap", "loss_hai_gio")


def _lo(d: pd.DataFrame, that: pd.DataFrame, cot: str, vt: str) -> pd.DataFrame:
    """Hàng = vụ, cột = biện pháp: lỗ trung bình các seed, token1 mô phỏng; cột that = lỗ thật, USD."""
    d = d[d.victim_type == vt].assign(vu_id=lambda x: x.scenario_id.str.replace("VU_", "", regex=False))
    kiem_du_luot(d, [cot])
    g = d.pivot_table(index="vu_id", columns="bp", values=cot, aggfunc="mean")
    g["that"] = that.set_index("vu_id").thiet_hai_that_usd.reindex(g.index)
    if g.that.isna().any():
        raise ValueError(f"không có lỗ thật của vụ {list(g.index[g.that.isna()])}")
    return g


def bang_cal(d: pd.DataFrame, that: pd.DataFrame, he_so: pd.Series, cot: str, vt: str, bp: str = "khong") -> pd.DataFrame:
    g = _lo(d, that, cot, vt)
    h = he_so.reindex(g.index)
    if h.isna().any():
        raise ValueError(f"không có hệ số USD của vụ {list(g.index[h.isna()])}")
    b = pd.DataFrame(dict(that_usd=g.that, mo_phong_usd=g[bp] * h, pwr_usd=g.pwr * h if "pwr" in g else float("nan")))
    return b.assign(sai_so=(b.mo_phong_usd - b.that_usd).abs() / b.that_usd)


def khoa_cal(d: pd.DataFrame, that: pd.DataFrame, he_so: pd.Series, cot: str, vt: str) -> dict[str, float]:
    b = bang_cal(d, that, he_so, cot, vt)
    tong, con, lon = b.mo_phong_usd.sum(), b.pwr_usd.sum(), b.mo_phong_usd.idxmax()
    bo = b.drop(index=lon)
    return dict(calPredUSD=tong, luLossUSD=b.that_usd.sum(), calMedRelErr=b.sai_so.median(), calSpear=spearman(b.mo_phong_usd, b.that_usd),
                histCutLossUSD=tong - con, histCutLoss=1 - con / tong, tiTrongLonNhat=b.mo_phong_usd[lon] / tong,
                histCutLossBoLonNhat=1 - bo.pwr_usd.sum() / bo.mo_phong_usd.sum())


def spear_don_vi_mo_hinh(d: pd.DataFrame, that: pd.DataFrame, cot: str, vt: str) -> float:
    """calSpearConf: cùng tương quan hạng nhưng lỗ mô phỏng để nguyên đơn vị mô hình (trung vị các seed), như bản hội nghị. Lượt không sập là lỗ 0."""
    d = d[(d.victim_type == vt) & (d.bp == "khong")]
    lo = d[cot].where(d.breached.astype(bool), 0.0)
    if lo.isna().any():
        raise ValueError(f"lượt có sập mà trống lỗ ở {sorted(set(d.scenario_id[lo.isna()]))}")
    g = lo.groupby(d.scenario_id.str.replace("VU_", "", regex=False)).median()
    return spearman(g, that.set_index("vu_id").thiet_hai_that_usd.reindex(g.index))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vao", default=str(VAO))
    ap.add_argument("--vao_cu", default=str(VAO_CU), help="lưới từng vụ của bản hội nghị, để tính calSpearConf")
    a = ap.parse_args(argv)
    d, cu, that = pd.read_csv(a.vao, low_memory=False), pd.read_csv(a.vao_cu, low_memory=False), doc_thiet_hai_that()
    h = he_so_usd(tham_so_tuong_that(pd.read_csv(GOC / "tham_so_vu_swap.csv"), moc_ben=True))
    cu = cu[cu.scenario_id.isin(d.scenario_id.unique()) & (cu.bp == "khong")]
    for vt in ("adaptive", "omniscient"):
        print(f"\n== nạn nhân {vt}, {d.scenario_id.nunique()} vụ, {d.seed.nunique()} seed ==")
        print(pd.DataFrame({c: khoa_cal(d, that, h, c, vt) for c in COT}).round(3).to_string())
        print("calSpearConf:", round(spear_don_vi_mo_hinh(cu, that, "victim_loss_full", vt), 3))
        print(bang_cal(d, that, h, COT[0], vt).round(2).to_string())


if __name__ == "__main__":
    main()

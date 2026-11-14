from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd

from metrics.danh_gia_vu_that import doan_doi_chung_co_du_lieu
from metrics.phat_hien_that import gio_block
from scenarios.tai_vu_that import GOC, BANG_DOI_CHUNG, BANG_VU, doc_bang_vu, doc_doi_chung, ke_hoach

NGUONG_DONG = 0.9
COT = ["doan", "owner", "tick_lower", "tick_upper", "do_rong", "do_rong_boi", "block_mint", "block_dong", "dong",
       "giu_gio", "tre_rut_gio"]


def ghep_vi_the(ev: pd.DataFrame) -> pd.DataFrame:
    e = ev[ev["kind"].isin(["mint", "burn"])].copy()
    e["liquidity"] = pd.to_numeric(e["liquidity"], errors="coerce").astype(float)
    e = e[e["liquidity"] > 0].sort_values(["block", "tx_index", "log_index"], kind="stable")
    rows = []
    for (ow, tl, tu), g in e.groupby(["owner", "tick_lower", "tick_upper"], sort=False):
        lo: list[list] = []
        for r in g.itertuples():
            if r.kind == "mint":
                lo.append([int(r.block), r.liquidity, 0.0, None])
                continue
            con = r.liquidity
            for x in lo:
                if con <= 0:
                    break
                if x[3] is not None or x[2] >= x[1]:
                    continue
                lay = min(con, x[1] - x[2])
                x[2] += lay
                con -= lay
                if x[3] is None and x[2] >= NGUONG_DONG * x[1]:
                    x[3] = int(r.block)
        for bm, L0, _, bd in lo:
            rows.append(dict(owner=ow, tick_lower=int(tl), tick_upper=int(tu), block_mint=bm,
                             block_dong=float(bd) if bd is not None else math.nan, dong=bd is not None))
    return pd.DataFrame(rows, columns=["owner", "tick_lower", "tick_upper", "block_mint", "block_dong", "dong"])


def them_thoi_gian(vt: pd.DataFrame, swap: pd.DataFrame, moc: pd.DataFrame, tick_spacing: int) -> pd.DataFrame:
    vt = vt.copy()
    vt["do_rong"] = vt["tick_upper"] - vt["tick_lower"]
    vt["do_rong_boi"] = vt["do_rong"] / tick_spacing if tick_spacing > 0 else math.nan
    s = swap.sort_values("block", kind="stable")
    sb, st = s["block"].to_numpy(float), s["tick"].to_numpy(float)
    giu, tre = [], []
    for r in vt.itertuples():
        if not r.dong:
            giu.append(math.nan)
            tre.append(math.nan)
            continue
        giu.append(float(gio_block([r.block_dong], moc)[0] - gio_block([r.block_mint], moc)[0]))
        i, j = np.searchsorted(sb, r.block_mint, "left"), np.searchsorted(sb, r.block_dong, "right")
        ngoai = (st[i:j] < r.tick_lower) | (st[i:j] >= r.tick_upper)
        if ngoai.any():
            k = i + int(np.argmax(ngoai))
            tre.append(max(0.0, float(gio_block([r.block_dong], moc)[0] - gio_block([sb[k]], moc)[0])))
        else:
            tre.append(math.nan)
    vt["giu_gio"], vt["tre_rut_gio"] = giu, tre
    return vt


def _roi_khoang(vt: pd.DataFrame, swap: pd.DataFrame) -> np.ndarray:
    s = swap.sort_values("block", kind="stable")
    sb, st = s["block"].to_numpy(float), s["tick"].to_numpy(float)
    cuoi = sb[-1] if len(sb) else 0.0
    kq = []
    for r in vt.itertuples():
        den = r.block_dong if r.dong else cuoi
        i, j = np.searchsorted(sb, r.block_mint, "left"), np.searchsorted(sb, den, "right")
        kq.append(bool(((st[i:j] < r.tick_lower) | (st[i:j] >= r.tick_upper)).any()))
    return np.array(kq, dtype=bool)


def hanh_vi_thu_muc(ten: str, ra: Path) -> pd.DataFrame:
    ev, swap, moc = (pd.read_csv(ra / f) for f in ("su_kien.csv", "swap.csv", "moc.csv"))
    ev = ev.drop_duplicates(subset=[c for c in ("block", "tx_index", "log_index", "kind") if c in ev.columns])
    swap = swap.drop_duplicates(subset=[c for c in ("block", "tx_index", "log_index") if c in swap.columns])
    if ev.empty or swap.empty or len(moc) < 2:
        return pd.DataFrame(columns=COT + ["roi_khoang"])
    ticks = pd.concat([ev["tick_lower"], ev["tick_upper"]]).dropna().astype(int).abs()
    ts = int(np.gcd.reduce(ticks.to_numpy())) if len(ticks) else 0
    vt = them_thoi_gian(ghep_vi_the(ev), swap, moc, ts)
    vt["roi_khoang"] = _roi_khoang(vt, swap) if len(vt) else []
    vt.insert(0, "doan", ten)
    return vt[COT + ["roi_khoang"]]


def tom_tat(vt: pd.DataFrame) -> dict:
    q = [10, 25, 50, 75, 90]
    ph = {c: {f"p{p}": float(np.nanpercentile(vt[c].dropna(), p)) if vt[c].notna().any() else math.nan for p in q}
          for c in ("do_rong", "giu_gio", "tre_rut_gio")}
    roi = vt[vt["roi_khoang"].astype(bool)]
    ty = {f"rut_{h}h": float((roi["tre_rut_gio"] <= h).sum() / len(roi)) if len(roi) else math.nan for h in (1, 6, 24)}
    return dict(so_vi_the=len(vt), so_dong=int(vt["dong"].sum()), so_roi_khoang=len(roi), phan_vi=ph, ty_le=ty)


def chay(thu_muc: list[tuple[str, Path]], ra_csv: Path = GOC / "hanh_vi_lp.csv") -> pd.DataFrame:
    ds = [hanh_vi_thu_muc(t, p) for t, p in thu_muc]
    vt = pd.concat([d for d in ds if len(d)], ignore_index=True) if any(len(d) for d in ds) else pd.DataFrame(columns=COT + ["roi_khoang"])
    ra_csv.parent.mkdir(parents=True, exist_ok=True)
    vt.to_csv(ra_csv, index=False, encoding="utf-8-sig")
    return vt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--vao", nargs="*", default=None, help="thư mục dữ liệu (mặc định: mọi đoạn đối chứng có dữ liệu)")
    a = ap.parse_args()
    if a.vao:
        tm = [(Path(p).name, Path(p)) for p in a.vao]
    else:
        ke = ke_hoach(doc_bang_vu(BANG_VU), doc_doi_chung(BANG_DOI_CHUNG))
        tm = [(f"{t}:{p.name}", p) for t, p in doan_doi_chung_co_du_lieu(ke)]
    print("Thư mục:", ", ".join(p.as_posix() for _, p in tm) or "(không có)")
    vt = chay(tm)
    if vt.empty:
        raise SystemExit("Không có vị thế nào (chưa có dữ liệu đối chứng).")
    t = tom_tat(vt)
    print(f"Vị thế (lô mint): {t['so_vi_the']}, đã đóng: {t['so_dong']}, giá từng rời khoảng: {t['so_roi_khoang']}")
    print(pd.DataFrame(t["phan_vi"]).T.round(2).to_string())
    print("Tỷ lệ rút trong X giờ sau khi giá rời khoảng (mẫu số = vị thế giá từng rời khoảng):",
          {k: round(v, 3) for k, v in t["ty_le"].items()})
    print(f"→ {GOC / 'hanh_vi_lp.csv'}")

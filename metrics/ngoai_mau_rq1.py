from __future__ import annotations

import argparse
import glob
import json
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd

from metrics.phases import phases
from metrics.thoi_gian_block import block_cach, gio_giua, gio_tuong_doi

GOC = Path(__file__).resolve().parents[1]
SIM = GOC / "ket_qua" / "rq1_tohop"
THAT = GOC / "ket_qua" / "that"
RA = GOC / "ket_qua" / "rq1" / "ngoai_mau.csv"
TRUOC = (-7, -1)
THAM_CHIEU = (-13, -7)


def ks_hai_mau(a, b) -> tuple[float, float]:
    a, b = np.sort(np.asarray(a, float)), np.sort(np.asarray(b, float))
    if len(a) == 0 or len(b) == 0:
        return math.nan, math.nan
    x = np.concatenate([a, b])
    d = float(np.max(np.abs(np.searchsorted(a, x, "right") / len(a) - np.searchsorted(b, x, "right") / len(b))))
    n = len(a) * len(b) / (len(a) + len(b))
    lam = (math.sqrt(n) + 0.12 + 0.11 / math.sqrt(n)) * d
    if lam < 0.2:
        return d, 1.0
    p = 2 * sum((-1) ** (j - 1) * math.exp(-2 * j * j * lam * lam) for j in range(1, 101))
    return d, float(min(1.0, max(0.0, p)))


def ty_so_hai_cua_so(vol: pd.Series, a: tuple[int, int] = TRUOC, b: tuple[int, int] = THAM_CHIEU) -> float:
    ta = np.mean([vol.get(h, 0.0) for h in range(*a)])
    tb = np.mean([vol.get(h, 0.0) for h in range(*b)])
    return float(ta / tb) if tb > 0 else math.nan


def ho_so(vol: pd.Series) -> dict:
    ref = np.mean([vol.get(h, 0.0) for h in range(*THAM_CHIEU)])
    return {f"h{h}": (vol.get(h, 0.0) / ref if ref > 0 else math.nan) for h in range(-7, -1)}


def doc_mo_phong(thu_muc: Path = SIM) -> pd.DataFrame:
    dong = []
    for f in sorted(glob.glob(str(Path(thu_muc) / "*.csv"))):
        meta = json.load(open(f[:-4] + ".meta.json", encoding="utf-8"))
        df = pd.read_csv(f)
        df.attrs["meta"] = meta
        try:
            p = phases(df)
        except ValueError:
            continue
        if not p.get("breached") or p.get("t_b") is None:
            continue
        sw = df[df["kind"] == "swap"].assign(v=lambda x: x["amount1"].abs())
        vol = sw.groupby("t")["v"].sum()
        vol.index = vol.index - int(p["t_b"])
        vm = df[(df["kind"] == "mint") & (df["role"] == "victim")]
        r = dict(vu=meta.get("scenario_id"), seed=meta.get("seed"),
                 tre_nan_nhan_gio=float(vm["t"].min() - p["t_m"]) if len(vm) else math.nan,
                 so_nan_nhan=int(meta.get("n_victims", vm["owner"].nunique())),
                 ty_so_truoc_sap=ty_so_hai_cua_so(vol))
        r.update(ho_so(vol))
        dong.append(r)
    return pd.DataFrame(dong)


def _doc_json(f) -> dict:
    return json.load(open(f, encoding="utf-8"))


def doc_that(that: Path = THAT, vu_goc: Path | None = None) -> pd.DataFrame:
    lt = pd.read_csv(Path(that) / "phan_phoi" / "lich_tan_cong.csv")
    dong = []
    for r in lt.itertuples():
        dr = Path(vu_goc or Path(that) / "vu") / os.path.basename(str(r.thu_muc).rstrip("/\\"))
        moc = pd.read_csv(dr / "moc.csv") if (dr / "moc.csv").exists() else None
        out = dict(vu_id=r.vu_id, so_nan_nhan=int(r.n_victim), tre_nan_nhan_gio=math.nan, ty_so_truoc_sap=math.nan)
        out.update({f"h{h}": math.nan for h in range(-7, -1)})
        pv = dr / f"phan_vai_{r.vu_id}.csv"
        pv = pv if pv.exists() else dr / "phan_vai.csv"
        if pv.exists():
            cv = pd.read_csv(pv, dtype=str)
            cand = set(cv[cv["nhom"] == "nan_nhan_ung_vien"]["vi"].str.lower())
            vl = [pd.read_csv(f, dtype=str) for f in sorted(dr.glob("vi_lenh*.csv"))]
            if vl and cand:
                v = pd.concat(vl).drop_duplicates("tx_hash")
                v["block"] = v["block"].astype(int)
                v["vi"] = v["from"].str.lower()
                v = v[(v["loai_npm"] == "tang") & v["vi"].isin(cand)]
                dau = v.groupby("vi")["block"].min()
                dau = dau[(dau >= r.t_m) & (dau <= r.t_b)]
                if len(dau):
                    out["tre_nan_nhan_gio"] = float(gio_giua(r.t_m, dau.min(), moc))
        ts = dr / f"tom_tat_vu_{r.vu_id}.json"
        ts = ts if ts.exists() else dr / "tom_tat_vu.json"
        sf = dr / "swap_day_du.csv"
        if ts.exists() and sf.exists():
            xa = _doc_json(ts).get("token_bi_xa")
            s = pd.read_csv(sf, usecols=["block", "amount0", "amount1"], dtype=str)
            s["block"] = s["block"].astype(int)
            phu = s["block"].min() <= block_cach(r.t_b, THAM_CHIEU[0] * 3600, moc) and s["block"].max() >= block_cach(r.t_b, -3600, moc)
            if xa in (0, 1) and phu:
                q = "amount1" if xa == 0 else "amount0"
                s["v"] = s[q].astype(float).abs()
                s["h"] = np.floor(gio_tuong_doi(s["block"].to_numpy(), r.t_b, moc) + 1e-9).astype(int)
                vol = s.groupby("h")["v"].sum()
                out["ty_so_truoc_sap"] = ty_so_hai_cua_so(vol)
                out.update(ho_so(vol))
        dong.append(out)
    return pd.DataFrame(dong)


def so_sanh(that: pd.Series, sim: pd.Series, ten: str, ap_dat: bool, ghi_chu: str = "") -> dict:
    a, b = that.dropna().to_numpy(float), sim.dropna().to_numpy(float)
    d, p = ks_hai_mau(a, b)

    def q(x, u):
        return float(np.quantile(x, u)) if len(x) else math.nan

    q1, q3 = q(a, 0.25), q(a, 0.75)
    return dict(thong_ke=ten, ap_dat_trong_sim=ap_dat, n_that=len(a), n_sim=len(b),
                that_trung_vi=q(a, .5), that_q1=q1, that_q3=q3, sim_trung_vi=q(b, .5), sim_q1=q(b, .25), sim_q3=q(b, .75),
                KS_D=d, KS_p=p,
                ty_le_sim_trong_IQR_that=float(np.mean((b >= q1) & (b <= q3))) if len(a) and len(b) else math.nan,
                sim_trung_vi_trong_khoang_that=bool(len(a) and len(b) and a.min() <= np.median(b) <= a.max()),
                ghi_chu=ghi_chu)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", default=str(SIM))
    ap.add_argument("--ra", default=str(RA))
    ap.add_argument("--that", default=str(THAT), help="thư mục có phan_phoi/lich_tan_cong.csv")
    ap.add_argument("--vu_goc", default=None, help="thư mục chứa các thư mục vụ (mặc định <that>/vu); chỉ đọc")
    a = ap.parse_args(argv)
    sim, that = doc_mo_phong(Path(a.sim)), doc_that(Path(a.that), Path(a.vu_goc) if a.vu_goc else None)
    kq = pd.DataFrame([
        so_sanh(that["tre_nan_nhan_gio"], sim["tre_nan_nhan_gio"], "tre_nan_nhan_gio", True,
                "sim = victim_delay 30 áp đặt; thật chỉ tính ví ứng viên mint đầu trong cửa sổ tải >= t_m"),
        so_sanh(that["so_nan_nhan"].astype(float), sim["so_nan_nhan"].astype(float), "so_nan_nhan", True,
                "sim n_victims = 1 áp đặt; thật theo bảng bài gốc"),
        so_sanh(that["ty_so_truoc_sap"], sim["ty_so_truoc_sap"], "ty_so_truoc_sap", False,
                "KL TB/giờ [-7,-2) / [-13,-7) so với t_b; bỏ giờ -1, 0 (cú xả); thật chỉ vụ có cửa sổ swap phủ; n_sim là lượt chạy (30 kịch bản x seed), p của KS bị thổi phồng vì seed cùng kịch bản gần như trùng"),
    ])
    Path(a.ra).parent.mkdir(parents=True, exist_ok=True)
    kq.to_csv(a.ra, index=False)
    hs = pd.DataFrame({"gio": list(range(-7, -1)),
                       "that_trung_vi": [that[f"h{h}"].median() for h in range(-7, -1)],
                       "sim_trung_vi": [sim[f"h{h}"].median() for h in range(-7, -1)]})
    hs.to_csv(Path(a.ra).with_name("ngoai_mau_hoso.csv"), index=False)
    pd.set_option("display.width", 250)
    print(kq.drop(columns="ghi_chu").round(3).to_string(index=False))
    print(hs.round(3).to_string(index=False))


if __name__ == "__main__":
    main()

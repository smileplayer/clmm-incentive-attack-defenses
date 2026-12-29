"""Phần thanh khoản mà PWR giữ thưởng (vị thế dưới 168 giờ tuổi và hẹp dưới 10 tick) ở tick đang hoạt động của các vụ còn tường
lúc rút: 48 giờ trước khi có tường, và trong lúc tường đứng (tới lúc rút hẳn, manh_tuong.csv). Simulator coi nền là vị thế cũ,
nên cần biết thật ra bao nhiêu.

python ket_qua/that/phan_ung_lp/do_nen_tre_hep.py   (thư mục 04_clmm_simulator)

Dựng từ lịch sử từng vị thế NFT (03_empirical/subgraph_analysis/s6_vi_the.py) từ lúc tạo bể, lấy mẫu mỗi giờ ở tick của swap cuối
giờ. `phu` là tổng L phát lại chia cho liquidity_active ghi trong swap (chỉ có ở các giờ quanh cú sập). Phần L có trong swap mà không
có trong lịch sử vị thế tính là cũ.
Đầu ra: nen_tre_hep.csv."""
from collections import defaultdict
from pathlib import Path
import importlib.util
import sys

import numpy as np
import pandas as pd

DAY = Path(__file__).resolve().parent
H, W_MIN, TRUOC = 168, 10, 48


def _nap(ten: str, f: Path):
    s = importlib.util.spec_from_file_location(ten, f)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


dmt = _nap("do_manh_tuong", DAY / "do_manh_tuong.py")


def lat(d: pd.DataFrame, mau, nhom, H: float = H, w_min: int = W_MIN) -> list[dict]:
    """d: (ts, id, d, tickLower, tickUpper) theo thời gian; mau: (ts, tick); nhom: mã vị thế -> tên nhóm. Mỗi mẫu trả tổng L phủ
    tick của từng nhóm, và phần trẻ-hẹp của nhóm đó (khóa có đuôi _th)."""
    if any(a[0] > b[0] for a, b in zip(mau, mau[1:])):
        raise ValueError("mẫu phải xếp theo thời gian")
    tick = {i: (lo, hi) for i, lo, hi in zip(d.id, d.tickLower, d.tickUpper)}
    m = pd.DataFrame([(*tick[i], nhom(i), a, np.inf if b is None else b, float(x)) for i, a, b, x in dmt.cat_manh(d)],
                     columns=["lo", "hi", "nhom", "a", "b", "L"])
    ra = []
    for t, tick in mau:
        x = m[(m.lo <= tick) & (tick < m.hi) & (m.a <= t) & (t < m.b)]
        r = defaultdict(float, x.groupby("nhom").L.sum())
        th = x[(x.hi - x.lo < w_min) & (t - x.a < H * 3600)]
        r.update({g + "_th": v for g, v in th.groupby("nhom").L.sum().items()})
        ra.append(r)
    return ra


def mot_vu(x: tuple) -> dict:
    V, vu_id, thu_muc = x
    V = dict(V, t_0=int(pd.read_csv(DAY / "manh_tuong.csv").groupby("vu").t_rut.first()[V["vu"]]))
    rp = _nap("rut_phan_phoi", DAY.parent / "wall_an_theo" / "rut_phan_phoi.py")
    e = dmt.doc_vi_the(V["pool"])
    att = dmt.vi_the_ke(e, rp.mb_be(V["pool"]), V["attackers"])
    q = e[(e.ts <= V["t_oot"]) & (e.tickLower == V["tl"]) & (e.tickUpper == V["tl"] + 1)].groupby("id").d.sum()
    nn = set(q.index[q > 0]) - att
    e = e[e.ts < V["t_0"]]
    s = pd.read_csv(Path(thu_muc) / "swap_day_du.csv", usecols=["block", "tick", "liquidity_active"],
                    dtype={"liquidity_active": float}).dropna().drop_duplicates("block", keep="last").sort_values("block")
    s["ts"] = np.interp(s.block, e.block, e.ts)
    s = s[(s.ts >= V["t_m"] - TRUOC * 3600) & (s.ts < V["t_0"]) & s.block.between(e.block.min(), e.block.max())]
    mau = []
    for g in range(int(V["t_m"] // 3600) - TRUOC, int(V["t_0"] // 3600) + 1):
        ten = pd.Timestamp(g * 3600, unit="s").strftime("%Y-%m-%d_%H") + ".csv.gz"
        f = next((f for t in ("tho_swap_du", "tho_swap") if (f := rp.KQ / t / V["pool"][:10] / ten).exists()), None)
        x = pd.read_csv(f) if f is not None else pd.DataFrame(columns=["ts", "tick"])
        x = x[x.ts < V["t_0"]] if "tick" in x else x.iloc[:0]
        if len(x):
            mau.append((int(x.ts.iloc[-1]), int(x.tick.iloc[-1]), np.nan))
    mau = sorted(mau + [(t, int(k), L) for t, k, L in s.groupby((s.ts // 3600).astype(int)).last()[["ts", "tick", "liquidity_active"]].itertuples(index=False)])
    nhom = lambda i: "tuong" if i in att else "nan_nhan" if i in nn else "khac"
    r = pd.DataFrame(lat(e, [x[:2] for x in mau], nhom)).reindex(
        columns=[a + b for a in ("tuong", "nan_nhan", "khac") for b in ("", "_th")]).fillna(0.0)
    r["ts"], r["tick"], r["L_swap"] = zip(*mau)
    r["tong"] = r[["tuong", "nan_nhan", "khac"]].sum(axis=1)
    r["L"] = r[["tong", "L_swap"]].max(axis=1)
    r = r[r.L > 0]
    r["pi"] = r[["tuong_th", "nan_nhan_th", "khac_th"]].sum(axis=1) / r.L
    r["khac_day_du"] = r.L - r.tuong - r.nan_nhan
    truoc, giu = r[r.ts < V["t_m"]], r[(r.ts >= V["t_m"]) & (r.tick == V["tl"])]

    def tom(q, ten):
        return {f"{ten}_mau": len(q), f"{ten}_tre_hep_p10": q.pi.quantile(.1), f"{ten}_tre_hep": q.pi.median(),
                f"{ten}_tre_hep_p90": q.pi.quantile(.9), f"{ten}_khac_tre_hep": q.khac_th.sum() / q.khac_day_du.sum()}
    c = r[r.L_swap.notna()]
    return dict(vu=V["vu"], vu_id=vu_id, phu=(c.tong / c.L_swap).median(), phu_mau=len(c), **tom(truoc, "truoc"), **tom(giu, "giu"),
                giu_tuong=(giu.tuong / giu.L).median(), giu_nan_nhan=(giu.nan_nhan / giu.L).median())


def main() -> None:
    from multiprocessing import Pool
    sys.path.insert(0, str(DAY.parents[2]))
    from metrics.tham_so_vu import bang_vu, vu_goc
    from scenarios.quet_vu_that import vu_con_tuong
    rp = _nap("rut_phan_phoi", DAY.parent / "wall_an_theo" / "rut_phan_phoi.py")
    con, th = {x["vu"]: x["vu_id"] for x in vu_con_tuong()}, bang_vu().set_index("vu_id").thu_muc
    viec = [(V, con[V["vu"]], str(vu_goc() / th[con[V["vu"]]])) for V in rp.doc_vu() if V["vu"] in con]
    with Pool(4) as p:
        d = pd.DataFrame(p.map(mot_vu, viec, chunksize=1)).sort_values("vu")
    d.round(4).to_csv(DAY / "nen_tre_hep.csv", index=False)
    print(d.round(3).to_string(index=False))


if __name__ == "__main__":
    main()

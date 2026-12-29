"""Thanh khoản ở tick giá hiện tại trong 48 giờ trước khi dựng tường (t_m của Lu), 8 vụ còn tường lúc rút, đơn vị L tường lúc rút.

python ket_qua/that/phan_ung_lp/do_L_truoc_tuong.py   (thư mục 04_clmm_simulator; cần do_moc_roi.py chạy trước)

Trần động so thanh khoản mỗi giờ với trung vị 24 giờ trước, nên cần biết bể dày bao nhiêu trước khi có tường. Hai cách đo độc lập:
`vi_the`: cuối mỗi giờ, tổng L của các vị thế NFT phủ tick của swap gần nhất trước đó (đúng cách trần động lấy mẫu trong mô phỏng);
`swap`: trung vị |Δy| / |Δ√P| giữa hai swap liền nhau cùng tick trong giờ đó, không có cặp nào thì None.
Phần tử thứ h ứng với giờ h của mô phỏng (0..47, tường dựng ở giờ 48). `tick`: tick lúc lấy mẫu trừ tick tường.
`giu_ngoai`: cũng cách đo `vi_the` nhưng ở từng giờ tường đứng (0 .. giờ giữ − 1, căn theo lúc rút như các mảnh tường), chỉ ghi giờ mà giá nằm ngoài
tick tường, còn lại None. Mô phỏng giữ giá ở tick tường suốt, nên giờ đó phải bù thanh khoản của tick mà giá thật đang đứng.
Đầu ra: L_truoc_tuong.json."""
from pathlib import Path
import importlib.util
import json
import sys

import numpy as np
import pandas as pd

DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parents[2]))

SO_GIO, GIO = 48, 3600


def _nap(ten: str, f: Path):
    s = importlib.util.spec_from_file_location(ten, f)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


dmr = _nap("do_moc_roi", DAY / "do_moc_roi.py")


def theo_vi_the(d: pd.DataFrame, ts: np.ndarray, tick: np.ndarray, t_m: int, so_gio: int = SO_GIO) -> tuple[list[float], list[int]]:
    """L và tick giá hiện tại ở cuối từng giờ của so_gio giờ kết thúc tại t_m."""
    L, k = [], []
    for h in range(so_gio):
        t = t_m - (so_gio - 1 - h) * GIO - 1
        c = int(tick[max(np.searchsorted(ts, t, side="right") - 1, 0)])
        L.append(float(sum(d.d[(d.ts <= t) & (d.tickLower <= c) & (c < d.tickUpper)])))
        k.append(c)
    return L, k


def theo_swap(s: pd.DataFrame, t_m: int) -> list[float | None]:
    p, y, k = s.sqrt_price.to_numpy(float), s.amount1.abs().to_numpy(float), s.tick.to_numpy()
    dp = np.abs(np.diff(p))
    dung = (k[1:] == k[:-1]) & (dp / p[1:] > 1e-9) & (y[1:] > 1)
    gio = (s.ts.to_numpy()[1:] - (t_m - SO_GIO * GIO)) // GIO
    L = pd.Series(y[1:][dung] / dp[dung] * 1e18).groupby(gio[dung]).median()
    return [float(L[h]) if h in L.index else None for h in range(SO_GIO)]


def main() -> None:
    rp = _nap("rut_phan_phoi", DAY.parent / "wall_an_theo" / "rut_phan_phoi.py")
    m = pd.read_csv(DAY / "manh_tuong_v2.csv").drop_duplicates("vu").set_index("vu")
    kq = {}
    for V in sorted((V for V in rp.doc_vu() if V["vu"] in m.index), key=lambda V: V["vu"]):
        t_m, r = int(V["t_m"]), m.loc[V["vu"]]
        s = pd.read_parquet(dmr.SWAP / f"{V['pool']}.parquet", columns=["ts", "block", "log_index", "amount1", "sqrt_price", "tick"],
                            filters=[("ts", ">=", t_m - SO_GIO * GIO), ("ts", "<", int(r.t_rut))]).sort_values(["block", "log_index"], kind="stable")
        d = dmr.dmt.doc_vi_the(V["pool"])
        L_giu, k_giu = theo_vi_the(d, s.ts.to_numpy(), s.tick.to_numpy(), int(r.t_rut), int(r.gio_giu))
        s = s[s.ts < t_m]
        L, k = theo_vi_the(d, s.ts.to_numpy(), s.tick.to_numpy(), t_m)
        w = theo_swap(s, t_m)
        kq[r.vu_id] = dict(vi_the=[x / r.L_tuong for x in L], swap=[None if x is None else x / r.L_tuong for x in w], tick=[c - V["tl"] for c in k],
                          giu_ngoai=[x / r.L_tuong if c != V["tl"] else None for x, c in zip(L_giu, k_giu)])
        a, b = np.array(kq[r.vu_id]["vi_the"]), np.array([np.nan if x is None else x for x in kq[r.vu_id]["swap"]])
        co = (a > 1e-3) & (b > 1e-3)
        lech = np.abs(np.log(a[co] / b[co])) if co.any() else np.array([np.nan])
        print(f"vụ {V['vu']}: {len(s)} swap, {int((~np.isnan(b)).sum())} giờ có số đo từ swap; trung vị {np.median(a):.3f} (vị thế) / {np.nanmedian(b):.3f} (swap), giờ thấp "
              f"nhất và cao nhất {a.min():.3f}–{a.max():.3f}, 24 giờ cuối {np.median(a[24:]):.3f}, giờ cuối {a[-1]:.3f}; tỉ số hai cách ở từng giờ lệch trung vị "
              f"{100 * np.expm1(np.median(lech)):.1f}%, p90 {100 * np.expm1(np.quantile(lech, 0.9)):.0f}%; lúc tường đứng, giá ở ngoài tick tường {sum(x is not None for x in kq[r.vu_id]['giu_ngoai'])}/{int(r.gio_giu)} giờ", flush=True)
    (DAY / "L_truoc_tuong.json").write_text(json.dumps(kq, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

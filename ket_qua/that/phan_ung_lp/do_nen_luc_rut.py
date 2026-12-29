"""Nền và khối lượng quanh tường ở 8 vụ còn tường lúc rút, đo ở lúc rút (manh_tuong.csv) thay vì lúc giá thủng.

python ket_qua/that/phan_ung_lp/do_nen_luc_rut.py   (thư mục 04_clmm_simulator; cần do_manh_tuong.py và 03_empirical/subgraph_analysis/s6_vi_the.py chạy trước)

Nền là mọi vị thế trừ các lô một tick ở đúng tick tường (những lô đó là tường hoặc nạn nhân), dựng từ lịch sử vị thế NFT.
`manh`: từng lô phủ tick tường, [tick dưới, tick trên, giờ nạp, giờ rút, L]. Tick tính theo trục của mô phỏng (tường [0, 1), giá sập đi
xuống), giờ tính từ lúc tường rút. Ở vụ 7, 8, 23 các lô này dày hơn cả tường nhưng vào ra liên tục (vụ 23: 0,04 lần tường lúc bắt đầu, 1,45 ngày
cuối; vụ 8: 1,77 trong giờ cuối rồi rút cùng tường), nên không thể thay bằng một lớp đứng yên. Lô rút trong giờ cuối mà còn ở lúc đo
tường (t_do) thì tính là rút ở giờ 0, cùng quy ước với các mảnh tường; lô còn tới lúc giá rời tick (t_oot) thì không có giờ rút.
`nen_*`, `rut_*`: L trung bình từng dải `mep` của các vị thế không phủ tick tường, phần còn đứng ở t_oot và phần có ở t_do mà rút trước t_oot.
Phía `xa` là phía giá đi khi sập.

`farm_24h`, `khac_24h`: khối lượng khứ hồi (quote / 2) ở tick tường trong 24 giờ trước lúc rút, của ví cày thưởng và của các ví còn lại,
chia cho `gio_co_tuong` để ra khối lượng của một ngày có tường. Ví cày là ví có mua và bán Alpha khớp nhau từ 90%, hoặc lệch không quá một
lệnh (24 giờ cắt ngang một vòng mua bán). Phần lớn ví "khác" cũng mua bán hai chiều, nên `khac_24h` có thể còn lẫn ví cày; `mot_chieu_24h` là ví
chỉ mua hoặc chỉ bán. Hai số theo hai quy tắc nhận ví, không phải cận trên và cận dưới: khớp từ 95% thì phần "khác" trung bình 45% thay vì 20%, và
ở vụ 23 thì 96% khối lượng là mua rồi bán trong cùng một giao dịch, chưa rõ có vì thưởng không. `gio_co_tuong` là phần của 24 giờ đó mà các lô một tick ở tick tường (tường và nạn
nhân) còn từ 1/5 tường lúc rút: bằng 1 ở bảy vụ, 0,37 ở vụ 16 (98,5% khối lượng ở tick tường của vụ này rơi vào lúc có tường; lúc tường vắng giá nằm ở tick khác). Mọi
lượng chia cho L tường lúc rút; khối lượng chia thêm cho √P.
Đầu ra: nen_luc_rut.json."""
from pathlib import Path
import importlib.util
import json
import math
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parents[2]))
from engine.tick_math import MAX_TICK, MIN_TICK
from metrics.tham_so_vu import ho_so_nen

RA = DAY / "nen_luc_rut.json"
MEP = [0, 1, 2, 3, 5, 10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000, MAX_TICK]
TRUOC, NHO, GIO, KHOP, DUNG = 48, 0.001, 3600, 0.9, 0.2


def _nap(ten: str, f: Path):
    s = importlib.util.spec_from_file_location(ten, f)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


dmt = _nap("do_manh_tuong", DAY / "do_manh_tuong.py")


def phu(d: pd.DataFrame, tl: int) -> pd.Series:
    return (d.tickLower <= tl) & (tl < d.tickUpper)


def ban_do(d: pd.DataFrame, t: float) -> tuple[np.ndarray, np.ndarray]:
    """Bản đồ thanh khoản sau mọi thay đổi tới giây t: mép tick và L từ mép đó."""
    net: dict = {}
    for lo, hi, x in d.loc[d.ts <= t, ["tickLower", "tickUpper", "d"]].itertuples(index=False):
        net[lo] = net.get(lo, 0) + x
        net[hi] = net.get(hi, 0) - x
    mep = sorted(net)
    return np.array(mep, float), np.array(np.cumsum([net[k] for k in mep], dtype=object), float)


def nen_quanh_tuong(d: pd.DataFrame, tl: int, huong: int, t_do: float, t_oot: float, L_tuong: float) -> dict:
    d = d[~phu(d, tl)]
    o, luc_do = ([np.array(x) / L_tuong for x in ho_so_nen(*ban_do(d, t), tl, huong, mep_dung=True, cac_mep=MEP)] for t in (t_oot, t_do))
    return dict(mep=MEP, nen_xa=o[0].tolist(), nen_kia=o[1].tolist(),
                rut_xa=np.maximum(luc_do[0] - o[0], 0).tolist(), rut_kia=np.maximum(luc_do[1] - o[1], 0).tolist())


def manh_nen(d: pd.DataFrame, tl: int, huong: int, t_rut: float, t_do: float, t_oot: float, L_tuong: float, giu: int) -> list[list]:
    d = d[phu(d, tl) & (d.tickUpper - d.tickLower > 1) & (d.ts <= t_oot)]
    truc = {i: (max(lo - tl, MIN_TICK), min(hi - tl, MAX_TICK)) if huong < 0 else (max(tl + 1 - hi, MIN_TICK), min(tl + 1 - lo, MAX_TICK))
            for i, lo, hi in d[["id", "tickLower", "tickUpper"]].drop_duplicates("id").itertuples(index=False)}
    truoc = lambda t: -max(math.ceil((t_rut - t) / GIO), 1)
    tong: dict = defaultdict(float)
    for i, a, b, x in dmt.cat_manh(d):
        vao = truoc(a) if a <= t_do else max(math.ceil((a - t_rut) / GIO), 0)
        ra = None if b is None else truoc(b) if b <= t_do else max(math.floor((b - t_rut) / GIO), 0)
        if ra is None or ra > max(vao, -giu - TRUOC):
            tong[(*truc[i], vao, ra)] += float(x) / L_tuong
    return [[*k, x] for k, x in sorted(tong.items(), key=lambda m: (m[0][2], m[0][0], m[0][1], math.inf if m[0][3] is None else m[0][3])) if x >= NHO]


def phan_gio_co_tuong(d: pd.DataFrame, tl: int, t: float, L_tuong: float) -> float:
    w = d[(d.tickLower == tl) & (d.tickUpper == tl + 1) & (d.ts <= t)].groupby("ts").d.sum().cumsum()
    L = np.array([0.0, *(float(x) for x in w)])
    phut = np.arange(t - 24 * GIO, t, 60)
    return float((L[np.searchsorted(w.index.to_numpy(), phut, side="right")] >= DUNG * L_tuong).mean())


def khoi_luong(s: pd.DataFrame, tl: int, huong: int, t: float, L_tuong: float) -> dict:
    s = s[(s.ts < t) & (s.ts >= t - 24 * GIO)]
    quote, alpha = (s.amount1, s.amount0) if huong < 0 else (s.amount0, s.amount1)
    quote, alpha = quote.astype(float), alpha.astype(float).abs()
    mua, ban = (alpha.where(dau, 0.0).groupby(s.origin).sum() for dau in (quote > 0, quote < 0))
    hai_chieu = np.minimum(mua, ban) > 0
    cay = (np.minimum(mua, ban) >= KHOP * np.maximum(mua, ban)) | hai_chieu & ((mua - ban).abs() <= 1.01 * alpha.groupby(s.origin).max())
    trong = s.tick == tl
    q = quote.abs()[trong].groupby(s.origin[trong]).sum()
    dv = 2 * 1.0001 ** ((tl if huong < 0 else -tl - 1) / 2) * L_tuong / 1e18
    cay, hai_chieu = cay.reindex(q.index), hai_chieu.reindex(q.index)
    return dict(farm_24h=float(q[cay].sum() / dv), khac_24h=float(q[~cay].sum() / dv), mot_chieu_24h=float(q[~hai_chieu].sum() / dv))


def doc_swap(kq: Path, pool: str, t: float) -> pd.DataFrame:
    ds = []
    for g in range(int((t - 24 * GIO) // GIO), int(t // GIO) + 1):
        f = kq / "tho_swap_du" / pool[:10] / f"{pd.Timestamp(g * GIO, unit='s'):%Y-%m-%d_%H}.csv.gz"
        x = pd.read_csv(f, usecols=lambda c: c in ("ts", "origin", "amount0", "amount1", "tick"))
        if len(x):
            ds.append(x)
    return pd.concat(ds, ignore_index=True)


def mot_vu(x: tuple) -> tuple[str, dict]:
    V, r, huong, kq = x
    d = dmt.doc_vi_the(V["pool"])
    co = phan_gio_co_tuong(d, V["tl"], r["t_rut"], r["L_tuong"])
    kl = khoi_luong(doc_swap(kq, V["pool"], r["t_rut"]), V["tl"], huong, r["t_rut"], r["L_tuong"])
    return r["vu_id"], dict(nen_quanh_tuong(d, V["tl"], huong, r["t_do"], V["t_oot"], r["L_tuong"]),
                            manh=manh_nen(d, V["tl"], huong, r["t_rut"], r["t_do"], V["t_oot"], r["L_tuong"], int(r["gio_giu"])),
                            gio_co_tuong=co, **{k: x / co for k, x in kl.items()})


def main() -> None:
    from concurrent.futures import ProcessPoolExecutor
    from scenarios.quet_vu_that import vu_con_tuong
    rp = _nap("rut_phan_phoi", DAY.parent / "wall_an_theo" / "rut_phan_phoi.py")
    con = {x["vu"] for x in vu_con_tuong()}
    m = pd.read_csv(DAY / "manh_tuong.csv").drop_duplicates("vu").set_index("vu")
    huong = pd.read_csv(DAY.parent / "tham_so_vu_swap.csv").set_index("vu_id").huong
    viec = [(V, r := m.loc[V["vu"]].to_dict(), int(huong[r["vu_id"]]), rp.KQ) for V in rp.doc_vu() if V["vu"] in con]
    with ProcessPoolExecutor(4) as p:
        kq = dict(p.map(mot_vu, viec))
    RA.write_text(json.dumps(kq, indent=1), encoding="utf-8")
    for vu, r in kq.items():
        L = [sum(x for *_, vao, ra, x in r["manh"] if vao <= g and (ra is None or ra > g)) for g in (-72, -24, -1)]
        print(f"{vu}: {len(r['manh'])} lô nền phủ tick tường, L lúc 72 / 24 / 1 giờ trước khi rút {L[0]:.3f} / {L[1]:.3f} / {L[2]:.3f}, còn tới lúc giá rời "
              f"tick {sum(x for *_, ra, x in r['manh'] if ra is None):.3f}; cày {r['farm_24h']:.4f}, khác {r['khac_24h']:.4f} (một chiều "
              f"{r['mot_chieu_24h']:.4f}), có tường {r['gio_co_tuong']:.2f}")


if __name__ == "__main__":
    main()

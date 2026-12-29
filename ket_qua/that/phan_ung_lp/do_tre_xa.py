"""Đo độ trễ thật từ lúc attacker rút tường tới lúc xả (dump) trên 29 vụ BSC của Lu et al.

Chạy (thư mục 04_clmm_simulator):  PYTHONIOENCODING=utf-8 python ket_qua/that/phan_ung_lp/do_tre_xa.py
Chỉ đọc đĩa: nhãn Lu (1_role_outputs/*.json), Mint/Burn thô (02_data/raw/subgraph/tho_mb), swap đủ cột
(02_data/raw/subgraph/tho_swap_du, một file mỗi giờ). Không gọi mạng. Khoảng 1 phút.

Định nghĩa (mọi mốc là giây unix, trễ đổi ra giờ):
  L_att(t)    tổng L của các ví attacker (nhãn Lu) ở đúng vị thế một tick [tl, tl+1], replay theo (block, logIndex),
              L kẹp ≥ 0 như role_replay.py. Đỉnh L_att tính trong [t_m, t_b].
  t_rut       burn của attacker làm L_att đi từ > 5% xuống ≤ 5% của max L_att trong 24 giờ trước (tường coi như
              rút hết); nhiều lần thì lấy lần gần t_0 nhất. Phụ: t_rut50 tương tự với ngưỡng 50%,
              t_burn_cuoi = burn cuối của attacker có lượng ≥ 10% đỉnh trong [t_m, t_b + 1 ngày].
  "bán"       swap đưa token alpha vào bể (amount_alpha > 0); cỡ = lượng non-alpha nhận ra (|amount_non_alpha|).
  xả attacker swap bán của ví attacker (attackers ∪ main_attacker của Lu) trong [t_rut − 6 giờ, t_rut + 72 giờ].
              xa_dau = swap bán đầu tiên ≥ 1% tổng bán attacker trong cửa sổ, sau t_rut (≥ t_rut).
              xa_lon = swap bán lớn nhất trong cửa sổ (có thể trước t_rut).
              xa_50  = lúc lũy kế bán attacker (từ t_rut − 6 giờ) đạt 50% tổng cửa sổ.
  giá         tick cuối mỗi giờ; "giờ biến động" = giờ có bước tick lớn nhất theo chiều alpha mất giá trong
              [t_rut, t_rut + 72 giờ] (bước so với giờ liền trước). Đây là thay thế khi không thấy attacker bán.
  bán thị trường  mọi ví: giờ có tổng bán alpha (cỡ non-alpha) lớn nhất trong [t_rut, t_rut + 72 giờ].
Đơn vị bước: bước mô phỏng = 1 giờ; tre_xa(bước) = round(giờ) (≥ 0). So sánh với t_oot − t_0 của Lu.

Đầu ra (thư mục này): do_tre_xa_theo_vu.csv (một dòng mỗi vụ), in phân vị.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import math
from collections import defaultdict
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DAY = Path(__file__).resolve().parent
sys.path.append(str(Path(__file__).resolve().parents[3]))
from metrics import ngoai_repo  # noqa: E402
SW = ngoai_repo.RAW_SUBGRAPH / "tho_swap_du"
TRUOC, SAU = 6 * 3600, 72 * 3600


def _rp():
    f = DAY.parent / "wall_an_theo" / "rut_phan_phoi.py"
    spec = importlib.util.spec_from_file_location("rut_phan_phoi", f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def swap_khoang(pool: str, t_lo: int, t_hi: int) -> pd.DataFrame:
    thu = SW / pool[:10]
    ds = []
    for g in range(t_lo // 3600 * 3600, t_hi + 1, 3600):
        x = dt.datetime.fromtimestamp(g, dt.timezone.utc)
        f = thu / f"{x:%Y-%m-%d_%H}.csv.gz"
        if f.exists() and f.stat().st_size > 0:
            ds.append(pd.read_csv(f, usecols=["ts", "origin", "amount0", "amount1", "block", "log_index", "tick"]))
    if not ds:
        return pd.DataFrame(columns=["ts", "origin", "amount0", "amount1", "block", "log_index", "tick"])
    s = pd.concat(ds, ignore_index=True)
    s["origin"] = s.origin.str.lower()
    s = s[(s.ts >= t_lo) & (s.ts <= t_hi)]
    return s.sort_values(["block", "log_index"]).reset_index(drop=True)


def L_att_chuoi(ev: pd.DataFrame, tl: int, t_m: int, t_het: int, att: set) -> list[tuple[int, float, float]]:
    """(ts, L_att sau sự kiện, ΔL) cho mọi sự kiện của attacker ở tick tường."""
    e = ev[(ev.tickLower == tl) & (ev.tickUpper == tl + 1) & (ev.ts >= t_m) & (ev.ts <= t_het)]
    cur: dict = defaultdict(int)
    tong, ra = 0, []
    for r in e.itertuples():
        a = r.origin
        moi = max(cur[a] + (r.Lint if r.kind == "mint" else -r.Lint), 0)
        if a in att:
            tong += moi - cur[a]
            ra.append((int(r.ts), float(tong), float(moi - cur[a])))
        cur[a] = moi
    return ra


def moc_rut(chuoi, t_0: int, t_b: int):
    """Lần rút tường: sự kiện burn làm L_att đi từ > 5% xuống ≤ 5% của đỉnh cục bộ (max L_att trong 24 giờ trước).
    Nhiều lần (attacker dựng-rút nhiều vòng) thì lấy lần gần t_0 nhất. t_rut50 tương tự với ngưỡng 50%."""
    trong = [x for x in chuoi if x[0] <= t_b + 3600]
    if not trong:
        return None
    dinh = max(x[1] for x in trong)
    if dinh <= 0:
        return None

    def cat(nguong):
        ds = []
        for i, (t, L, dL) in enumerate(trong):
            if dL >= 0:
                continue
            truoc = L - dL
            M = max([x[1] for x in trong[:i] if x[0] >= t - 86400] + [truoc])
            if M > 0 and L <= nguong * M < truoc:
                ds.append(t)
        return min(ds, key=lambda t: abs(t - t_0)) if ds else None
    lon = [x[0] for x in chuoi if x[2] <= -0.10 * dinh]
    return dict(L_dinh=dinh, t_rut=cat(0.05), t_rut50=cat(0.5), t_burn_cuoi=max(lon) if lon else None)


def h(a, b):
    return (a - b) / 3600 if a is not None and b is not None and not (isinstance(a, float) and math.isnan(a)) else math.nan


def do_vu(V: dict, rp) -> dict:
    att = set(V["attackers"]) | ({V["main"]} if V["main"] else set())
    chuoi = L_att_chuoi(rp.mb_be(V["pool"]), V["tl"], V["t_m"], V["t_b"] + 86400, V["attackers"])
    m = moc_rut(chuoi, V["t_0"], V["t_b"])
    r = dict(vu=V["vu"], pool=V["pool"][:10], tl=V["tl"], alpha=V["alpha"], n_att=len(V["attackers"]),
             t0_toot_h=h(V["t_oot"], V["t_0"]), toot_tb_h=h(V["t_b"], V["t_oot"]))
    if m is None or m["t_rut"] is None:
        r["ghi_chu"] = "không thấy attacker rút về ≤5% đỉnh"
        if m is None:
            return r
    r.update(rut_t0_h=h(m["t_rut"], V["t_0"]), rut50_t0_h=h(m["t_rut50"], V["t_0"]),
             burn_cuoi_t0_h=h(m["t_burn_cuoi"], V["t_0"]))
    t_rut = m["t_rut"] if m["t_rut"] is not None else m["t_rut50"]
    if t_rut is None:
        return r
    r["toot_rut_h"] = h(V["t_oot"], t_rut)
    s = swap_khoang(V["pool"], t_rut - TRUOC, t_rut + SAU)
    r["n_swap"] = len(s)
    if not len(s):
        r["ghi_chu"] = "không có swap trong cửa sổ"
        return r
    ca, cn = ("amount1", "amount0") if V["alpha"] == "token1" else ("amount0", "amount1")
    ban = s[s[ca] > 0].assign(co=lambda x: x[cn].abs())
    ba = ban[ban.origin.isin(att)]
    r["n_ban_att"] = len(ba)
    r["ban_att_co"] = float(ba.co.sum())
    r["ty_ban_att_thi_truong"] = float(ba.co.sum() / ban.co.sum()) if ban.co.sum() > 0 else math.nan
    if len(ba):
        tong = ba.co.sum()
        sau = ba[(ba.ts >= t_rut) & (ba.co >= 0.01 * tong)]
        r["xa_dau_h"] = h(int(sau.ts.iloc[0]), t_rut) if len(sau) else math.nan
        r["xa_lon_h"] = h(int(ba.loc[ba.co.idxmax(), "ts"]), t_rut)
        lk = ba.co.cumsum()
        r["xa_50_h"] = h(int(ba.ts[lk >= 0.5 * tong].iloc[0]), t_rut)
        r["ty_ban_att_truoc_rut"] = float(ba.co[ba.ts < t_rut].sum() / tong)
    # giá theo giờ (tick cuối giờ), chiều alpha mất giá: token1 -> tick tăng; token0 -> tick giảm
    dau = 1 if V["alpha"] == "token1" else -1
    g = s.assign(gio=s.ts // 3600 * 3600).groupby("gio").tick.last()
    gio_sau = g[g.index >= t_rut // 3600 * 3600]
    if len(gio_sau) >= 2:
        buoc = (gio_sau.diff() * dau).iloc[1:]
        r["bien_dong_h"] = h(int(buoc.idxmax()) + 3600, t_rut)   # cuối giờ có bước lớn nhất
        r["bien_dong_tick"] = float(buoc.max())
        lech = (gio_sau - V["tl"]) * dau
        ra_tick = lech[lech > 1]
        r["roi_tick_h"] = h(int(ra_tick.index[0]) + 3600, t_rut) if len(ra_tick) else math.nan
    bs = ban[ban.ts >= t_rut]
    if len(bs):
        gb = bs.assign(gio=bs.ts // 3600 * 3600).groupby("gio").co.sum()
        r["ban_tt_lon_h"] = h(int(gb.idxmax()) + 1800, t_rut)    # giữa giờ bán nhiều nhất
    return r


def tom(d: pd.DataFrame, cot: list[str]) -> pd.DataFrame:
    ra = []
    for c in cot:
        x = d[c].dropna()
        b = x.clip(lower=0).round()
        ra.append(dict(dai_luong=c, n=len(x), p25=x.quantile(.25), p50=x.median(), p75=x.quantile(.75),
                       p90=x.quantile(.9), ty_duoi_05h=float((x < 0.5).mean()) if len(x) else None,
                       buoc_p25=b.quantile(.25), buoc_p50=b.median(), buoc_p75=b.quantile(.75)))
    return pd.DataFrame(ra)


def main():
    rp = _rp()
    vu = rp.doc_vu()
    d = pd.DataFrame([do_vu(V, rp) for V in vu])
    # tin cậy: thấy lần rút về ≤5% gần t_0 (|t_rut − t_0| ≤ 48 giờ) và t_oot không sớm hơn t_rut quá 30 phút
    d["tin_cay"] = (d.rut_t0_h.abs() <= 48) & (d.toot_rut_h >= -0.5)
    d["id_mp"] = d.pool.str[:6] + "_" + d.tl.astype(str)
    d.to_csv(DAY / "do_tre_xa_theo_vu.csv", index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    print(d.round(2).to_string(index=False))
    cot = ["t0_toot_h", "rut_t0_h", "toot_rut_h", "xa_dau_h", "xa_lon_h", "xa_50_h", "bien_dong_h", "roi_tick_h",
           "ban_tt_lon_h", "ty_ban_att_truoc_rut"]
    t = pd.concat([tom(d, cot).assign(mau="tat_ca"), tom(d[d.tin_cay], cot).assign(mau="tin_cay")])
    t.to_csv(DAY / "do_tre_xa_tom_tat.csv", index=False)
    print(t.round(3).to_string(index=False))


if __name__ == "__main__":
    main()

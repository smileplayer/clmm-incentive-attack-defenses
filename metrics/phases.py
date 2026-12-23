from __future__ import annotations

import math

import numpy as np
import pandas as pd

CO_SO = 1.0001
PHA = ("Before", "Prep", "Attack", "Post")


def tick_tham_chieu(meta: dict, lo: int, hi: int) -> int:
    """Tick tham chiếu của tường: meta["wall_tick"] nếu nằm trong [lo, hi), ngược lại lo."""
    wt = (meta or {}).get("wall_tick")
    return int(wt) if wt is not None and lo <= int(wt) < hi else int(lo)


def mask_tuong(df: pd.DataFrame, lo: int, hi: int, wt: int) -> pd.Series:
    """Mint/burn ở tường [lo, hi): nằm trọn trong [lo, hi) và phủ tick tham chiếu wt. Tường một tick: đúng (lo, hi). Thanh khoản nền
    của mô phỏng (chủ "bg:") không phải tường hay nạn nhân dù trùng khoảng."""
    return (~df["owner"].astype(str).str.startswith("bg:") & df["kind"].isin(["mint", "burn"]) & (df["tick_lower"] >= lo) & (df["tick_upper"] <= hi)
            & (df["tick_lower"] <= wt) & (df["tick_upper"] > wt)).fillna(False).astype(bool)


def khoang_tuong(ph: dict) -> tuple[int, int, int]:
    lo, hi = int(ph["wall_tick_lower"]), int(ph["wall_tick_upper"])
    return lo, hi, int(ph.get("wall_tick_ref", lo))


def wall_liquidity(df: pd.DataFrame, width: int = 1, wall: tuple[int, int] | None = None,
                   wt: int | None = None) -> pd.DataFrame:
    """Không có wall: các vị thế rộng đúng width, cộng dồn theo tick_lower. Có wall: các vị thế ở tường
    (mask_tuong, tick tham chiếu wt, mặc định wall[0]), cộng dồn chung một đường. Cộng qua groupby vì pandas cộng bù sai số
    ở đó, nên tường một tick trùng từng bit với cách cũ."""
    if wall is not None:
        lo, hi = int(wall[0]), int(wall[1])
        mb = df[mask_tuong(df, lo, hi, lo if wt is None else int(wt))].copy().sort_values(["t", "seq"])
        mb["dL"] = np.where(mb["kind"] == "mint", 1.0, -1.0) * mb["liquidity"].astype(float)
        mb["L_wall"] = mb.groupby(np.zeros(len(mb), dtype=int))["dL"].cumsum()
        return mb[["t", "seq", "tick_lower", "tick_upper", "dL", "L_wall"]].reset_index(drop=True)
    mb = df[df["kind"].isin(["mint", "burn"])].copy()
    mb = mb[(mb["tick_upper"] - mb["tick_lower"]) == width].sort_values(["t", "seq"])
    mb["dL"] = np.where(mb["kind"] == "mint", 1.0, -1.0) * mb["liquidity"].astype(float)
    mb["L_wall"] = mb.groupby("tick_lower")["dL"].cumsum()
    return mb[["t", "seq", "tick_lower", "tick_upper", "dL", "L_wall"]].reset_index(drop=True)


def _gia_ky(df: pd.DataFrame) -> pd.Series:
    s = df[df["kind"] == "step"].sort_values(["t", "seq"]).groupby("t").last()
    return s["sqrt_price_after"].astype(float) ** 2


def phases(df: pd.DataFrame, width: int = 1, W: int = 24, breach: float = 0.10,
           wall: tuple[int, int] | None = None) -> dict:
    """t_0: lần đầu L ở tường tụt dưới 95% đỉnh. Tường nhỏ so với phần của nạn nhân thì lúc rút L không tụt đủ 5%, nên khi
    log có meta["t_rut"] (giờ kẻ tấn công rút) và mốc đo được trống hoặc muộn hơn thì t_0 lấy theo t_rut. Tường có mảnh rút
    rồi nạp lại (meta["tuong_quay_vong"]) thì L tụt nhiều lần trước khi rút hẳn, t_0 cũng lấy theo t_rut."""
    meta = df.attrs.get("meta", {}) or {}
    if wall is None and meta.get("wall_range") is not None:
        wall = (int(meta["wall_range"][0]), int(meta["wall_range"][1]))
        width = wall[1] - wall[0]
    if wall is None:
        wl = wall_liquidity(df, width)
        if wl.empty:
            raise ValueError(f"log không có mint/burn nào rộng {width} tick")
        lo = int(wl.groupby("tick_lower")["L_wall"].max().idxmax())
        hi = lo + width
        wt = lo
        e = wl[wl["tick_lower"] == lo].reset_index(drop=True)
    else:
        lo, hi = int(wall[0]), int(wall[1])
        wt = tick_tham_chieu(meta, lo, hi)
        e = wall_liquidity(df, hi - lo, wall=(lo, hi), wt=wt)
        if e.empty:
            raise ValueError(f"log không có mint/burn nào ở tường [{lo}, {hi}) phủ tick {wt}")
    peak = float(e["L_wall"].max())

    t_m = int(e["t"].iloc[0])
    i_peak = int(e["L_wall"].idxmax())
    t_peak = int(e.loc[i_peak, "t"])
    t_50 = int(e.loc[(e["L_wall"] >= 0.5 * peak).idxmax(), "t"])
    sau = e.loc[i_peak + 1:]
    tut = sau[sau["L_wall"] < 0.95 * peak]
    t_0 = int(tut["t"].iloc[0]) if len(tut) else None
    t_rut = meta.get("t_rut")
    if t_rut is not None and (t_0 is None or t_0 > int(t_rut) or meta.get("tuong_quay_vong")):
        t_0 = int(t_rut)
    burns = e[e["dL"] < 0]
    t_0_burn = int(burns.loc[burns["dL"].idxmin(), "t"]) if len(burns) else None

    t_oot = seq_oot = t_b = None
    if t_0 is not None:
        sw = df[(df["kind"] == "swap") & (df["t"] >= t_0)].sort_values(["t", "seq"])
        ra = sw[sw["tick_after"] < lo]
        if len(ra):
            t_oot, seq_oot = int(ra["t"].iloc[0]), int(ra["seq"].iloc[0])
        gia = _gia_ky(df)
        nguong = (1 - breach) * CO_SO ** lo
        sap = gia[(gia.index >= t_0) & (gia <= nguong)]
        if len(sap):
            t_b = int(sap.index[0])

    out = dict(
        wall_tick_lower=lo, wall_tick_upper=hi, wall_tick_ref=wt, peak_liquidity=peak,
        t_m=t_m, t_50=t_50, t_peak=t_peak, t_0=t_0, t_0_burn=t_0_burn,
        t_oot=t_oot, seq_oot=seq_oot, t_b=t_b, breached=t_b is not None, W=W,
        delta_build=None if t_0 is None else t_0 - t_m,
        delta_extract=None if t_b is None else t_b - t_0,
        delta_oot=None if (t_b is None or t_oot is None) else t_b - t_oot,
    )
    out["windows"] = phase_windows(out)
    return out


def phase_windows(ph: dict) -> dict[str, tuple[int, int] | None]:
    t_m, t_0, t_b, W = ph["t_m"], ph["t_0"], ph["t_b"], ph["W"]
    win: dict[str, tuple[int, int] | None] = {"Before": (max(0, t_m - W), t_m - 1) if t_m > 0 else None}
    win["Prep"] = (t_m, t_0 - 1) if t_0 is not None else None
    win["Attack"] = (t_0, t_b) if t_b is not None else None
    win["Post"] = (t_b + 1, t_b + W) if t_b is not None else None
    return win


def label_phases(ts: pd.DataFrame, ph: dict) -> pd.Series:
    nhan = pd.Series(np.nan, index=ts.index, dtype=object, name="phase")
    for ten, w in ph["windows"].items():
        if w is not None:
            nhan[(ts.index >= w[0]) & (ts.index <= w[1])] = ten
    return nhan

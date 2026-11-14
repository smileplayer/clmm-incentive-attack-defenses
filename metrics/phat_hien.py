from __future__ import annotations

import math
import statistics

import pandas as pd

from defenses.tran_dong import TranDong


def chuoi_L(df: pd.DataFrame) -> pd.Series:
    s = df[df["kind"] == "step"].sort_values(["t", "seq"]).groupby("t").last()
    return s["liquidity_active_after"].astype(float)


def cac_buoc_bao(L: pd.Series, m: float = 3.0, N: int = 24) -> list[int]:
    td = TranDong(Q=1.0, m=m, N=N)
    return [int(t) for t, x in L.items() if td.quan_sat(int(t), float(x))]


def danh_gia(df: pd.DataFrame, m: float = 3.0, N: int = 24) -> dict:
    meta = df.attrs["meta"]
    t_m, t_rut = int(meta["t_m"]), meta.get("t_rut")
    L = chuoi_L(df)
    bao = cac_buoc_bao(L, m, N)
    sau = [t for t in bao if t >= t_m]
    t_bao = sau[0] if sau else None
    vm = df[(df["kind"] == "mint") & (df["role"] == "victim")]["t"]
    t_victim = int(vm.min()) if len(vm) else None
    nen = statistics.median(L.loc[max(0, t_m - N):t_m - 1])
    co_rut = t_rut is not None
    bat = t_bao is not None and (not co_rut or t_bao < int(t_rut))
    return dict(
        t_m=t_m, t_rut=t_rut, t_bao=t_bao, t_victim=t_victim, bat_truoc_rut=bool(bat),
        som_hon_rut=float(int(t_rut) - t_bao) if bat and co_rut else math.nan,
        som_hon_victim=float(t_victim - t_bao) if bat and t_victim is not None else math.nan,
        bao_nham=sum(t < t_m for t in bao), gio_nen=max(0, t_m - N),
        ty_so=float(L.loc[t_m]) / nen if nen > 0 else math.inf,
    )


def ne_tu_tu(ty_so: float, m: float = 3.0, N: int = 24, an_toan: float = 0.999) -> int:
    if ty_so <= 1:
        return 0
    td = TranDong(Q=1.0, m=m, N=N)
    for t in range(N):
        td.quan_sat(t, 1.0)
    t, L = N, 1.0
    while L < ty_so:
        L = min(ty_so, an_toan * m * statistics.median(td._nen))
        if td.quan_sat(t, L):
            raise RuntimeError("đường dựng từng nấc chạm ngưỡng")
        t += 1
        if t > N + 100_000:
            raise RuntimeError("không hội tụ")
    return t - N

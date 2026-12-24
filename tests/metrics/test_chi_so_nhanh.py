"""Hai chỉ số viết lại bằng mảng phải trùng từng bit với cách tính theo nhóm pandas ban đầu."""
from __future__ import annotations

import math
import random

import numpy as np
import pytest

from engine.pool_int import PoolInt
from metrics import pnl
from scenarios.quet_gd2 import von_gio_tuong


def _nhat_ky(seed, chu=("attacker:0", "bg:1", "lp:2")):
    r, p, ma = random.Random(seed), PoolInt(0.0001, 1.0, 1), []
    p.mint("bg:1", -4000, 4000, 1e5)
    for t in range(60):
        p.t = t
        for _ in range(r.randint(0, 4)):
            x = r.random()
            if ma and x < 0.35:
                pid = r.choice(ma)
                if r.random() < 0.5:
                    p.burn(pid)
                    ma.remove(pid)
                else:
                    p.burn(pid, p._positions[pid].pos.liquidity * r.random())
            elif x < 0.7:
                lo = r.randint(-6, 4)
                ma.append(p.mint(r.choice(chu), lo, lo + r.randint(1, 5), 10 ** r.uniform(1, 6))[0])
            else:
                p.swap("farmer:0", r.random() < 0.5, amount_in=10 ** r.uniform(0, 3))
    return p.log.to_frame()


def _von_goc(df, owner):
    a = df[(df.owner == owner) & df.kind.isin(["mint", "burn"])]
    if not len(a):
        return 0.0
    t_cuoi, tong = int(df.t.max()), 0.0
    for _, g in a.groupby("position_id"):
        mi, bu = g[g.kind == "mint"], g[g.kind == "burn"]
        t_ra = int(bu.t.max()) if len(bu) else t_cuoi
        for r in mi.itertuples(index=False):
            tong += (float(r.amount1) + float(r.amount0) * float(r.sqrt_price_after) ** 2) * max(t_ra - int(r.t), 0)
    return tong


@pytest.mark.parametrize("seed", range(12))
def test_von_gio_tuong_trung_cach_cu(seed):
    df = _nhat_ky(seed)
    for o in ("attacker:0", "lp:2", "khong:co"):
        assert von_gio_tuong(df, o) == _von_goc(df, o)
    con = df[~((df.owner == "attacker:0") & (df.kind == "mint") & (df.position_id < 9))]
    assert von_gio_tuong(con) == _von_goc(con, "attacker:0")


@pytest.mark.parametrize("seed", range(12))
def test_vi_the_con_lai_trung_cach_cu(seed):
    df = _nhat_ky(seed).iloc[:140]
    mb = df[df["kind"].isin(["mint", "burn"])].copy()
    dL = np.where(mb["kind"] == "mint", 1.0, -1.0) * mb["liquidity"].astype(float)
    mb["dL"] = dL
    mong = [(float(g["dL"].sum()), int(g["tick_lower"].iloc[0]), int(g["tick_upper"].iloc[0]), str(g["owner"].iloc[0]),
             float(g["liquidity"].abs().max())) for _, g in mb.groupby("position_id")]
    ra = pnl.vi_the_con_lai(mb)
    assert ra == mong and len(ra) > 20 and all(math.isfinite(x[0]) for x in ra)

"""Đo dòng giao dịch thật trong một giờ kể từ t_b của từng vụ, để simulator phát lại (khóa `dong_sau_sap` của run.py).

Cửa sổ là [t_b, t_b + 1 giờ], đúng cửa sổ Lu dùng để định giá thiệt hại. Chia cửa sổ thành các ô đều theo block; mỗi ô giữ
[giá trung bình theo khối lượng / giá trước sập, khối lượng quote / (L_A·√P0)]. Cách chuẩn hóa này giống cột farm_24h của
tham_so_vu.py, nên nhân với L_A và √P0 của simulator là ra khối lượng mô phỏng. Lệnh làm sập thật vẫn nằm trong dòng (chiếm
nhiều nhất 14% khối lượng ở 8 vụ đang dùng).

Chạy: python -m metrics.dong_sau_sap  → ket_qua/that/dong_sau_sap.json"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

SO_O = 60
RA = Path(__file__).resolve().parents[1] / "ket_qua" / "that" / "dong_sau_sap.json"


def do_dong(sw: pd.DataFrame, b_dau: float, b_cuoi: float, huong: int, can_p0: float, L_A: float,
            so_o: int = SO_O) -> list[list[float]]:
    """sw: block, a0, a1. huong < 0: Alpha là token0. can_p0 = √(giá Alpha trước sập, tính bằng token kia)."""
    s = sw[(sw["block"] >= b_dau) & (sw["block"] <= b_cuoi)]
    alpha, kia = (s["a0"], s["a1"]) if huong < 0 else (s["a1"], s["a0"])
    o = np.minimum(((s["block"] - b_dau) / (b_cuoi - b_dau) * so_o).astype(int), so_o - 1)
    g = pd.DataFrame(dict(x=alpha.abs(), y=kia.abs())).groupby(o.to_numpy()).sum()
    g = g[(g["x"] > 0) & (g["y"] > 0)]
    return [[float(r.y / r.x / can_p0 ** 2), float(r.y / can_p0 / L_A)] for r in g.itertuples()]


def _mot_thu_muc(viec: tuple[str, list[dict]]) -> dict:
    from metrics.tham_so_vu import CUA_SO_VWAP, doc_moc
    from metrics.thoi_gian_block import block_cach
    th, vu = viec
    s = pd.read_csv(Path(th) / "swap_day_du.csv", usecols=lambda c: c in ("block", "tx_index", "log_index", "amount0", "amount1"),
                    dtype={"amount0": float, "amount1": float})
    s = s.drop_duplicates([c for c in ("block", "tx_index", "log_index") if c in s]).rename(columns={"amount0": "a0", "amount1": "a1"})
    moc, ra = doc_moc(Path(th)), {}
    for v in vu:
        b1 = block_cach(v["t_b"], CUA_SO_VWAP, moc)
        w = s[(s["block"] >= v["t_b"]) & (s["block"] <= b1)]
        x, y = (w["a0"], w["a1"]) if v["huong"] < 0 else (w["a1"], w["a0"])
        gia_goc = float(y.abs().sum() / x.abs().sum()) / (1 + v["sap_vwap1h"])
        ra[v["vu_id"]] = dict(o=do_dong(s, v["t_b"], b1, v["huong"], math.sqrt(gia_goc), v["L_A"]), n_swap=int(len(w)),
                              sap_vwap1h=v["sap_vwap1h"])
    return ra


def chay(ra: Path = RA, k_max: float = 0.99, tien_trinh: int = 6) -> dict:
    """Các vụ có k < k_max và các vụ còn tường lúc rút (quet_vu_that --tuong_that)."""
    from multiprocessing import Pool

    from metrics.tham_so_vu import bang_vu, duong_dan, vu_goc
    from scenarios.quet_vu_that import vu_con_tuong
    con = {x["vu_id"] for x in vu_con_tuong()}
    b = pd.read_csv(duong_dan("cu", "swap")["ra"])
    b = b[((b["k"] < k_max) | b.vu_id.isin(con)) & (b["sap_400"] < 0)].merge(bang_vu()[["vu_id", "t_b"]], on="vu_id")
    viec = [(str(vu_goc() / th), g[["vu_id", "t_b", "huong", "L_A", "sap_vwap1h"]].to_dict("records")) for th, g in b.groupby("thu_muc")]
    with Pool(min(tien_trinh, len(viec))) as p:
        kq = {k: v for d in p.map(_mot_thu_muc, viec) for k, v in d.items()}
    ra.write_text(json.dumps(kq), encoding="utf-8")
    return kq


if __name__ == "__main__":
    for ten, v in chay().items():
        y = sum(b for _, b in v["o"])
        vw = y / sum(b / a for a, b in v["o"]) - 1
        print(f"{ten}: {v['n_swap']} swap, {len(v['o'])} ô có giao dịch, khối lượng {y:.3g} L_A·√P0, giá TB {vw:+.1%} "
              f"(tham_so_vu: {v['sap_vwap1h']:+.1%}), thấp nhất {min(a for a, _ in v['o']) - 1:+.1%}, ô cuối {v['o'][-1][0] - 1:+.1%}")

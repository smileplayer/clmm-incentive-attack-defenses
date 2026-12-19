"""Quy đổi block BSC → thời gian.

Ưu tiên timestamp thật: nội suy tuyến tính trên bảng `moc` (cột block, ts) tải kèm dữ liệu vụ (`moc.csv`, mỗi
5.000 block một điểm). Ngoài khoảng của `moc`, hoặc khi không có `moc`, dùng giây/block theo mốc nâng cấp.

Mốc nâng cấp Maxwell (1,5 → 0,75 giây/block) ước từ 7.751 điểm block–timestamp trong
`04_Simulator/ket_qua/that/vu/*/moc.csv` (10/12/2026): đoạn 50.257.695–52.335.504 có 1,5 giây/block
(24/05–30/06/2025), đoạn 52.340.504–62.286.899 có 0,75 giây/block (30/06–24/09/2025); giải hai đoạn thẳng
qua block 52.332.719 và 52.345.504 cho block chuyển ≈ 52.337.194 (30/06/2025 khoảng 02:31 UTC). Dữ liệu trong máy
không có đoạn 3 giây/block (trước Lorentz), nên mọi block trước mốc Maxwell được tính 1,5 giây.
Kiểm: 29 vụ của bài gốc khớp `4_time_metrics.json` tới dưới 1 giây khi có moc (tests/metrics/test_thoi_gian_block.py).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

BLOCK_MAXWELL = 52_337_194
GIAY_TRUOC_MAXWELL = 1.5
GIAY_SAU_MAXWELL = 0.75


def giay_giua(b0: float, b1: float) -> float:
    """Số giây từ block b0 tới b1 theo mốc nâng cấp (âm nếu b1 < b0)."""
    if b1 < b0:
        return -giay_giua(b1, b0)
    truoc = max(0.0, min(b1, BLOCK_MAXWELL) - b0)
    sau = max(0.0, b1 - max(b0, BLOCK_MAXWELL))
    return truoc * GIAY_TRUOC_MAXWELL + sau * GIAY_SAU_MAXWELL


def _moc_sach(moc: pd.DataFrame | None) -> pd.DataFrame | None:
    if moc is None or len(moc) == 0:
        return None
    m = moc[["block", "ts"]].dropna().astype(float).drop_duplicates("block").sort_values("block")
    return m if len(m) else None


def ts_cua_block(b: float, moc: pd.DataFrame | None) -> float:
    """Timestamp (giây) của block b: nội suy trong moc, ngoại suy theo mốc nâng cấp từ điểm moc gần nhất.
    Không có moc thì trả thời gian tương đối tính từ block 0 theo mốc nâng cấp (chỉ dùng cho hiệu)."""
    m = _moc_sach(moc)
    if m is None:
        return giay_giua(0, b)
    bl, ts = m["block"].to_numpy(), m["ts"].to_numpy()
    if b < bl[0]:
        return float(ts[0] - giay_giua(b, bl[0]))
    if b > bl[-1]:
        return float(ts[-1] + giay_giua(bl[-1], b))
    return float(np.interp(b, bl, ts))


def gio_giua(b0: float, b1: float, moc: pd.DataFrame | None = None) -> float:
    """Số giờ từ block b0 tới b1."""
    return (ts_cua_block(b1, moc) - ts_cua_block(b0, moc)) / 3600


def _block_cach_moc_nang_cap(b0: float, giay: float) -> float:
    """Block cách b0 đúng `giay` giây (âm: lùi) theo mốc nâng cấp, nghịch đảo đúng của giay_giua."""
    if giay >= 0:
        if b0 < BLOCK_MAXWELL:
            toi_moc = (BLOCK_MAXWELL - b0) * GIAY_TRUOC_MAXWELL
            if giay <= toi_moc:
                return b0 + giay / GIAY_TRUOC_MAXWELL
            return BLOCK_MAXWELL + (giay - toi_moc) / GIAY_SAU_MAXWELL
        return b0 + giay / GIAY_SAU_MAXWELL
    lui = -giay
    if b0 > BLOCK_MAXWELL:
        toi_moc = (b0 - BLOCK_MAXWELL) * GIAY_SAU_MAXWELL
        if lui <= toi_moc:
            return b0 - lui / GIAY_SAU_MAXWELL
        return BLOCK_MAXWELL - (lui - toi_moc) / GIAY_TRUOC_MAXWELL
    return b0 - lui / GIAY_TRUOC_MAXWELL


def block_cach(b0: float, giay: float, moc: pd.DataFrame | None = None) -> int:
    """Block (làm tròn) cách block b0 một khoảng `giay` giây; âm là lùi về trước.
    Có moc và điểm đích nằm trong khoảng moc: nội suy ngược trên timestamp thật; ngoài ra theo mốc nâng cấp.
    Dùng để đổi các cửa sổ định nghĩa bằng thời gian (2 giờ, 15 phút…) ra block cho đúng ở cả hai giai đoạn."""
    m = _moc_sach(moc)
    if m is not None:
        bl, ts = m["block"].to_numpy(), m["ts"].to_numpy()
        dich = ts_cua_block(b0, m) + giay
        if ts[0] <= dich <= ts[-1] and np.all(np.diff(ts) > 0):
            return int(round(float(np.interp(dich, ts, bl))))
    return int(round(_block_cach_moc_nang_cap(float(b0), float(giay))))


def gio_tuong_doi(blocks, b_goc: float, moc: pd.DataFrame | None = None) -> np.ndarray:
    """Số giờ của từng block so với b_goc (vector)."""
    x = np.asarray(blocks, dtype=float)
    m = _moc_sach(moc)
    g0 = ts_cua_block(b_goc, m)
    if m is None:
        return np.array([giay_giua(b_goc, b) for b in x]) / 3600 if x.size else np.zeros(0)
    bl, ts = m["block"].to_numpy(), m["ts"].to_numpy()
    t = np.interp(x, bl, ts)
    ngoai = (x < bl[0]) | (x > bl[-1])
    if ngoai.any():
        t[ngoai] = [ts_cua_block(b, m) for b in x[ngoai]]
    return (t - g0) / 3600

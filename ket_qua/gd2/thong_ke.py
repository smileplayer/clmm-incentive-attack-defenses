"""Phần tính chung của các script đọc bảng lưới. Lợi của kẻ tấn công ở đây luôn là lợi tăng thêm dc_excess + dc_farm_pnl, do script gọi
tự tính; module này không chọn thước đo thiệt hại (doc_F_at.py và doc_tn_that.py có thước đo riêng và giữ hàm riêng)."""
import numpy as np
import pandas as pd


def lay_mau(rng: np.random.Generator, n: int, B: int) -> np.ndarray:
    """B lần lấy mẫu lại n kịch bản có hoàn lại, mỗi dòng là số lần từng kịch bản được chọn."""
    return rng.multinomial(n, np.ones(n) / n, B)


def ktc_muc_cat(p: np.ndarray, k: np.ndarray, W: np.ndarray) -> np.ndarray:
    """KTC 95% của 100·(trung bình p / trung bình k − 1), p và k cùng thứ tự kịch bản."""
    return np.percentile(100 * ((W @ p) / (W @ k) - 1), [2.5, 97.5])


def co_loi_nhat(x: pd.DataFrame, tu: float = 0.0) -> pd.DataFrame:
    """Lợi ở cỡ tường lợi nhất của từng (kịch bản, biện pháp), chỉ xét m_LA ≥ tu. Chọn cỡ trên seed 0–4, tính lợi trên seed 5–9, để
    mức tốt nhất không bị thổi lên do chọn theo may rủi. x có cột loi."""
    x = x[x.m_LA >= tu]
    chon = x[x.seed < 5].groupby(["scenario_id", "bp", "m_LA"]).loi.mean().groupby(["scenario_id", "bp"]).idxmax()
    return x[x.seed >= 5].groupby(["scenario_id", "bp", "m_LA"]).loi.mean().loc[chon.to_list()].reset_index()

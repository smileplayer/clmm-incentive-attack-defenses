"""Lệnh bán làm giá sập, và tác nhân bán phần của cả thị trường.

Ngoài đời giá sập vì tường biến mất trong lúc cả thị trường vẫn bán; kẻ tấn công chỉ bán một phần nhỏ
(03_empirical/subgraph_analysis/ket_qua/AI_BAN_SAU_RUT.md). Khóa cfg `ti_phan_ban_att` = s chia tổng lượng bán của mỗi bước xả: kẻ tấn công bán
s phần trước, tác nhân này bán phần còn lại ngay sau đó. Tổng lượng bán và đường giá không phụ thuộc s. None hoặc 1: kẻ
tấn công bán hết như trước."""
from __future__ import annotations

from typing import Any, Iterator

CHU_BAN = "bg:ban_sap"


def doc_ti_phan(s: Any) -> float:
    if s is None:
        return 1.0
    if isinstance(s, (int, float)) and 0.0 <= s <= 1.0:
        return float(s)
    raise ValueError(f"ti_phan_ban_att phải trong [0, 1], nhận {s!r}")


def ban_xuong(pool: Any, chu: str, luong: float, z_dung: float, z_10: float) -> Iterator[float]:
    """Bán `luong` token0 tới giá dừng z_dung, trả lượng đã bán của từng lệnh; tách thêm một lệnh ở mốc z_10 nếu đi qua."""
    if z_dung < z_10 < pool.sqrt_price:
        r = pool.swap(chu, zero_for_one=True, amount_in=luong, sqrt_price_limit=z_10)
        yield r.amount_in
        luong -= r.amount_in
        if luong <= 0:
            return
    yield pool.swap(chu, zero_for_one=True, amount_in=luong, sqrt_price_limit=z_dung if z_dung > 0 else None).amount_in


class BanThiTruong:
    """Bán nốt phần kẻ tấn công chưa bán trong bước xả (att.con_ban), trừ vào kho chung att.kho."""

    owner = CHU_BAN

    def __init__(self, att: Any):
        self.att = att

    def act(self, t: int, pool: Any, market: Any) -> None:
        luong, self.att.con_ban = self.att.con_ban, 0.0
        if luong <= 0 or pool.sqrt_price <= (z_dung := self.att.z_dung(pool)):
            return
        for x in ban_xuong(pool, self.owner, luong, z_dung, self.att.z_10()):
            self.att.kho -= x

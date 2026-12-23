"""Khối lượng không nhạy thưởng ở tick tường. Trên chuỗi, 0,4–41% khối lượng ở tick tường trong 24 giờ trước lúc tường rút không phải của ví
cày thưởng, mua và bán cân nhau. Mỗi vòng tác nhân này mua một lượng cố định rồi arbitrageur bán lại, như
vòng của farmer, nhưng không nhìn thưởng nên không đổi theo biện pháp. Lệnh dừng ở biên trên của tick chứa giá ngoài.

Ngừng mua khi thanh khoản dưới `L_min` (mô phỏng đặt 1/5 L_A, cùng ngưỡng với lúc coi là tường rút): ở vụ 16 tường vắng 63% ngày
cuối và 98,5% khối lượng ở tick tường rơi vào lúc có tường; sau cú sập, giao dịch thật đã có trong dong_sau_sap."""
from __future__ import annotations

import math
from typing import Any

from agents.base import Market
from engine import sqrt_price_at_tick, tick_at_sqrt_price

CHU = "bg:khoi_luong"


class KhoiLuongNen:

    def __init__(self, moi_vong: float, L_min: float = 0.0):
        self.owner = CHU
        self.moi_vong, self.L_min = moi_vong, L_min

    def act(self, t: int, pool: Any, market: Market) -> None:
        bien = sqrt_price_at_tick(tick_at_sqrt_price(math.sqrt(market.external_price(t))) + 1)
        if pool.liquidity > 0 and pool.liquidity >= self.L_min and pool.sqrt_price < bien:
            pool.swap(self.owner, zero_for_one=False, amount_in=self.moi_vong, sqrt_price_limit=bien)

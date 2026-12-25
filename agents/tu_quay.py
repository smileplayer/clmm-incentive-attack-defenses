"""Kẻ tấn công tự tạo khối lượng: mỗi vòng mua từ giá hiện tại tới tối đa mép trên tick tường rồi bán lại đúng số token vừa mua, nên giá về
chỗ cũ và chỉ tốn phí hai lượt. Không xin thưởng, nên bỏ thưởng hay hạ trần không chặn được; nạn nhân chạy theo phí không phân biệt được phí này
với phí của người giao dịch thật.

Chi phí ghi trọn hai lượt phí, dù phần lớn chảy về chính tường của kẻ tấn công, vì phí của tường không được tính vào Δ ở đâu cả; đây là
cách tính bất lợi cho kẻ tấn công. Chỉ quay khi tường đang dựng và giá đang ở trong tick tường."""
from __future__ import annotations

from typing import Any

from agents.base import tick_chua_gia
from engine import sqrt_price_at_tick

CHU = "bg:tu_quay"
VONG_TOI_DA = 50


class TuQuay:

    def __init__(self, moi_luot: float):
        self.owner = CHU
        self.moi_luot = moi_luot
        self.chi_phi = self.khoi_luong = 0.0

    def act(self, pool: Any, tick_tuong: int) -> None:
        con = self.moi_luot
        mep = sqrt_price_at_tick(tick_tuong + 1)
        for _ in range(VONG_TOI_DA):
            if con <= 1e-9 or pool.liquidity <= 0 or tick_chua_gia(pool) != tick_tuong or pool.sqrt_price >= mep * (1 - 1e-12):
                return
            mua = pool.swap(self.owner, zero_for_one=False, amount_in=con, sqrt_price_limit=mep)
            if mua.amount_in <= 0 or mua.amount_out <= 0:
                return
            ban = pool.swap(self.owner, zero_for_one=True, amount_in=mua.amount_out)
            con -= mua.amount_in
            self.khoi_luong += mua.amount_in
            self.chi_phi += mua.amount_in - ban.amount_out

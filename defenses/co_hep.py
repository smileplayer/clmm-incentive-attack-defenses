"""Cờ của PWR+D xét ngay lúc LP hỏi: ngoài ví của LP, các vị thế hẹp có giữ từ `theta` thanh khoản ở mức giá LP sắp nạp không.

Ví u định nạp vào [lo, hi). Xét tick j trong khoảng gần tick đang chứa giá nhất (khoảng chứa giá thì j là tick đang có giá).
Vị thế hẹp: (tick trên − tick dưới) / tick spacing < W. Cờ bật khi vị thế hẹp giữ từ theta tổng thanh khoản phủ j, không kể ví u.
Không xét tuổi, không giữ cờ. Nền `bg:` luôn tính là rộng vì mỗi dải nền gộp nhiều vị thế, độ rộng của dải không phải độ rộng thật.
Khóa cấu hình: {"name": "pwr", ..., "co_hep": {"W": 10, "theta": 0.75, "he_so": 4.0}}."""
from __future__ import annotations

from typing import Any

from agents.base import tick_chua_gia

THETA, HE_SO = 0.75, 4.0


class CoHep:

    def __init__(self, W: int, theta: float = THETA, he_so: float = HE_SO):
        if isinstance(W, bool) or not isinstance(W, int) or W < 2:
            raise ValueError(f"W phải là số nguyên ≥ 2: {W!r}")
        if not 0 < theta <= 1:
            raise ValueError(f"theta phải trong (0, 1]: {theta!r}")
        if he_so < 1:
            raise ValueError(f"he_so phải ≥ 1: {he_so!r}")
        self.W, self.theta, self.he_so = W, float(theta), float(he_so)

    @classmethod
    def tu_defense(cls, defense: dict | None) -> "CoHep | None":
        x = (defense or {}).get("co_hep")
        if x is None:
            return None
        if defense.get("name") != "pwr" or defense.get("canh_bao", 1.0) != 1.0:
            raise ValueError("co_hep chỉ đi cùng name = pwr và không kèm canh_bao")
        if "W" not in x or set(x) - {"W", "theta", "he_so"}:
            raise ValueError(f"co_hep cần W, có thể thêm theta, he_so: {x!r}")
        return cls(**x)

    def bat(self, pool: Any, lo: int, hi: int, chu: str) -> bool:
        j = min(max(tick_chua_gia(pool), lo), hi - 1)
        rong = self.W * getattr(pool, "tick_spacing", 1)
        song = getattr(pool, "_song", None)
        tong = hep = 0
        for st in (pool._positions if song is None else song).values():
            p = st.pos
            if p.liquidity > 0 and p.tick_lower <= j < p.tick_upper and p.owner != chu:
                tong += p.liquidity
                if p.tick_upper - p.tick_lower < rong and not p.owner.startswith("bg:"):
                    hep += p.liquidity
        return tong > 0 and hep >= self.theta * tong

    def he_so_cong_bo(self, pool: Any, lo: int, hi: int, chu: str) -> float:
        return self.he_so if self.bat(pool, lo, hi, chu) else 1.0


class DemHoi:
    """Đếm ngoài log của pool, chỉ cho ví nghe cảnh báo: số lần hỏi, số lần thấy cảnh báo, số lần cờ W = 10 tính ngầm bật.
    thay_san: cảnh báo luôn hiện, hệ số đã nhân sẵn vào c_V nên mỗi lần hỏi là một lần thấy."""

    def __init__(self, thay_san: bool = False):
        self.thay_san, self._ngam = thay_san, CoHep(10)
        self.hoi = self.thay = self.ngam = 0

    def ghi(self, pool: Any, lo: int, hi: int, chu: str, he: float) -> None:
        self.hoi += 1
        self.thay += self.thay_san or he > 1.0
        self.ngam += self._ngam.bat(pool, lo, hi, chu)

    def kq(self) -> dict:
        return {"n_hoi": self.hoi, "n_thay": self.thay, "n_ngam": self.ngam}

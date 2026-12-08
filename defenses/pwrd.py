"""PWR+D (bài TDSC Sec. 4.3): PWR cộng công bố warn40 cho LP mint vào tick bị PLD gắn cờ.

PLD đánh giá mỗi Mint (hook Pool.sau_mint). Tick bị báo động mang cờ gắn với lot của lệnh mint đó; Đức chốt 07/12: cờ
còn chừng nào một lot gây báo động còn thanh khoản (tường chưa rút), khớp Prop. visible (d), không hết sau một ngày.
Đức 08/12: chạy thêm lựa chọn "một ngày" (Sec. 7.5, guide) để quyết sau: `han_co` = 24 thì cờ của mỗi lot còn tối đa
24 giờ kể từ lần báo động của nó (vẫn tắt sớm nếu lot hết thanh khoản); `han_co` = None là mặc định 07/12.
LP có khoảng giá chứa tick mang cờ thấy chi phí cảm nhận nhân `he_so` (warn40: 4).
Cụm tài trợ trong simulator là chính minter; `ton_kho(owner)` trả số dư token0 của cụm (kẻ tấn công: tồn kho).
"""
from __future__ import annotations

from typing import Any, Callable

from defenses.pld import PLD


class PWRD:

    def __init__(self, pld: PLD | None = None, he_so: float = 4.0, ton_kho: Callable[[str], float] | None = None,
                 han_co: float | None = None):
        self.pld = pld or PLD()
        self.he_so = he_so
        self.ton_kho = ton_kho or (lambda owner: 0.0)
        self.han_co = han_co
        self.co: dict[int, dict[int, int]] = {}  # tick → {pid: giờ báo động}
        self.bao_dong: list[tuple[int, int, str, int]] = []  # (t, tick, owner, pid)

    @classmethod
    def tu_defense(cls, defense: dict | None, ton_kho: Callable[[str], float] | None = None) -> "PWRD | None":
        if not defense or defense.get("name") != "pwrd":
            return None
        pld = PLD(H=defense.get("H", 168), m=defense.get("m", 3.0), D=defense.get("D", 100.0),
                  H_D=defense.get("H_D", 720), N=defense.get("N", 201), d=defense.get("d", 0.30))
        return cls(pld, defense.get("he_so", 4.0), ton_kho, defense.get("han_co"))

    def sau_mint(self, pool: Any, pid: int, owner: str, tick_lower: int, tick_upper: int) -> None:
        token0 = self.pld.token0_cum(pool, {owner}, self.ton_kho(owner))
        for j in self.pld.danh_gia_mint(pool, tick_lower, tick_upper, token0):
            self.co.setdefault(j, {})[pid] = pool.t
            self.bao_dong.append((pool.t, j, owner, pid))

    def bi_gan_co(self, pool: Any, tick: int) -> bool:
        return any(pid in pool._positions and pool._positions[pid].pos.liquidity > 0
                   and (self.han_co is None or pool.t - t < self.han_co) for pid, t in self.co.get(tick, {}).items())

    def he_so_cong_bo(self, pool: Any, tick_lower: int, tick_upper: int) -> float:
        return self.he_so if any(tick_lower <= j < tick_upper and self.bi_gan_co(pool, j) for j in self.co) else 1.0

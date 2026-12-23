"""PWR+D (bài TDSC Sec. 4.3): PWR cộng công bố warn40 cho LP mint vào tick bị PLD gắn cờ.

PLD đánh giá mỗi Mint (hook Pool.sau_mint). Tick bị báo động mang cờ gắn với lot của lệnh mint đó; Đức chốt 07/12: cờ
còn chừng nào một lot gây báo động còn thanh khoản (tường chưa rút), khớp Prop. visible (d), không hết sau một ngày.
Đức 08/12: chạy thêm lựa chọn "một ngày" (Sec. 7.5, guide) để quyết sau: `han_co` = 24 thì cờ của mỗi lot còn tối đa
24 giờ kể từ lần báo động của nó (vẫn tắt sớm nếu lot hết thanh khoản); `han_co` = None là mặc định 07/12.
Đức duyệt 22/12: cờ của mỗi lot còn hiện khi chưa đủ `san_co` giờ (mặc định 24) kể từ lần báo động, HOẶC lot còn thanh
khoản và chưa quá `han_co` (nếu có). Lý do: khi chính lệnh nạp của nạn nhân gây báo động, luật cũ tắt cờ ngay lúc họ rút,
họ nạp lại rồi lặp mãi, nên kết quả phụ thuộc giờ nạn nhân vào. Sàn `san_co` thay cho "tắt sớm" ở trên; `san_co` = 0 là
luật cũ.
LP có khoảng giá chứa tick mang cờ thấy chi phí cảm nhận nhân `he_so` (warn40: 4).
`cho` (giờ, mặc định 0 = luật của bài): lot chỉ được xét khi đã đứng đủ `cho` giờ, và khi xét không tính thanh khoản chưa
đứng đủ lâu. Bot tạo lập thị trường đặt lại liên tục nên dưới luật của bài mỗi lệnh của bot đều báo động. Kẻ tấn công né
bằng cách nạp lại tường trong mỗi `cho` giờ thì thanh khoản luôn trẻ, PWR không trả thưởng cho phần đó.
Cụm tài trợ trong simulator là chính minter; `ton_kho(owner)` trả số dư token0 của cụm (kẻ tấn công: tồn kho).
"""
from __future__ import annotations

from typing import Any, Callable

from defenses.pld import PLD


class PWRD:

    def __init__(self, pld: PLD | None = None, he_so: float = 4.0, ton_kho: Callable[[str], float] | None = None,
                 han_co: float | None = None, san_co: float = 24, cho: int = 0):
        if isinstance(cho, bool) or not isinstance(cho, int) or cho < 0:
            raise ValueError(f"cho phải là số nguyên ≥ 0: {cho!r}")
        self.pld = pld or PLD()
        self.he_so = he_so
        self.ton_kho = ton_kho or (lambda owner: 0.0)
        self.han_co = han_co
        self.san_co = san_co
        self.cho = cho
        self._doi: list[tuple[int, int, str, int, int]] = []
        self.co: dict[int, dict[int, int]] = {}
        self.bao_dong: list[tuple[int, int, str, int]] = []

    @classmethod
    def tu_defense(cls, defense: dict | None, ton_kho: Callable[[str], float] | None = None) -> "PWRD | None":
        if not defense or defense.get("name") != "pwrd":
            return None
        pld = PLD(H=defense.get("H", 168), m=defense.get("m", 3.0), D=defense.get("D", 100.0),
                  H_D=defense.get("H_D", 720), N=defense.get("N", 201), d=defense.get("d", 0.30))
        return cls(pld, defense.get("he_so", 4.0), ton_kho, defense.get("han_co"), defense.get("san_co", 24),
                   defense.get("cho", 0))

    def sau_mint(self, pool: Any, pid: int, owner: str, tick_lower: int, tick_upper: int) -> None:
        if self.cho:
            self._doi.append((pool.t, pid, owner, tick_lower, tick_upper))
        else:
            self._xet(pool, pid, owner, tick_lower, tick_upper)

    def xet_cho(self, pool: Any) -> None:
        """Gọi đầu mỗi giờ: xét các lot đang đợi đã đứng đủ `cho` giờ và còn thanh khoản."""
        den = [x for x in self._doi if pool.t - x[0] >= self.cho]
        self._doi = [x for x in self._doi if pool.t - x[0] < self.cho]
        for _, pid, owner, lo, hi in den:
            if pid in pool._positions and pool._positions[pid].pos.liquidity > 0:
                self._xet(pool, pid, owner, lo, hi)

    def _xet(self, pool: Any, pid: int, owner: str, tick_lower: int, tick_upper: int) -> None:
        token0 = self.pld.token0_cum(pool, {owner}, self.ton_kho(owner))
        for j in self.pld.danh_gia_mint(pool, tick_lower, tick_upper, token0, cum={owner}, tuoi_min=self.cho):
            self.co.setdefault(j, {})[pid] = pool.t
            self.bao_dong.append((pool.t, j, owner, pid))

    def bi_gan_co(self, pool: Any, tick: int) -> bool:
        return any(pool.t - t < self.san_co or (pid in pool._positions and pool._positions[pid].pos.liquidity > 0
                   and (self.han_co is None or pool.t - t < self.han_co)) for pid, t in self.co.get(tick, {}).items())

    def he_so_cong_bo(self, pool: Any, tick_lower: int, tick_upper: int) -> float:
        return self.he_so if any(tick_lower <= j < tick_upper and self.bi_gan_co(pool, j) for j in self.co) else 1.0

"""PWR (Provenance-Weighted Rewards), Algorithm 1 của bài TDSC, Sec. 4.2.

Thưởng của một swap s: r(s) = σ·v(s)·(1 − δ·π(s)), với π(s) là phần khối lượng do lot trẻ-hẹp khớp.
Lot trẻ-hẹp tại thời điểm t: t − t_j < H và w_j < w_min. Trần của chương trình áp lên phần được ghi
(khối lượng đủ điều kiện e = v − δ·y), như trước.

Ánh xạ lot ↔ engine: engine không có thao tác "tăng thanh khoản" vào vị thế cũ; mỗi lần mint tạo một vị thế
mới, nên mỗi vị thế là đúng một lot (ℓ = thanh khoản còn lại, w = tick_upper − tick_lower, t_j = t_mint).
Burn một phần làm giảm ℓ của chính lot đó, trùng luật "trừ lot trẻ nhất của vị thế" của Algorithm 1.

π(s) tính trên các đoạn swap mà engine ghi trong SwapResult.doan: trong một đoạn giữa hai tick khởi tạo,
tập vị thế hoạt động không đổi, nên Y_i (tổng ℓ của lot trẻ-hẹp phủ đoạn) cũng không đổi.
"""
from __future__ import annotations

from typing import Any


class PWR:

    def __init__(self, H: float = 168, w_min: int = 10, delta: float = 1.0):
        if H < 0:
            raise ValueError("H phải ≥ 0")
        if w_min < 1:
            raise ValueError("w_min phải ≥ 1")
        if not 0.0 <= delta <= 1.0:
            raise ValueError("delta phải trong [0, 1]")
        self.H, self.w_min, self.delta = float(H), int(w_min), float(delta)

    @classmethod
    def tu_defense(cls, defense: dict | None) -> "PWR | None":
        if not defense or defense.get("name") not in ("pwr", "pwrd"):
            return None
        return cls(defense.get("H", 168), defense.get("w_min", 10), defense.get("delta", 1.0))

    def lot_tre_hep(self, pool: Any, bo_owner: str | None = None) -> list[tuple[int, int, float]]:
        """(tick_lower, tick_upper, ℓ) của mọi lot trẻ-hẹp đang có thanh khoản tại thời điểm pool.t
        (bỏ lot của bo_owner nếu có)."""
        t = pool.t
        ds = []
        for st in pool._positions.values():
            p = st.pos
            if (p.liquidity > 0 and t - st.t_mint < self.H and p.tick_upper - p.tick_lower < self.w_min
                    and p.owner != bo_owner):
                ds.append((p.tick_lower, p.tick_upper, p.liquidity))
        return ds

    @staticmethod
    def _Y(lots: list[tuple[int, int, float]], tick: int) -> float:
        return sum(l for lo, hi, l in lots if lo <= tick < hi)

    def y_cua(self, pool: Any, res: Any) -> float:
        """y = Σ v_i·Y_i/L_i trên các đoạn của swap (Algorithm 1, dòng 40–44)."""
        if not res.doan:
            return 0.0
        lots = self.lot_tre_hep(pool)
        if not lots:
            return 0.0
        y = 0.0
        for tick, v_i, L_i in res.doan:
            if L_i > 0:
                y += v_i * min(1.0, self._Y(lots, tick) / L_i)
        return y

    def y_cua_chu(self, pool: Any, res: Any, chu: str) -> float:
        """Phần y do lot trẻ-hẹp của `chu` khớp: Σ v_i·min(1, Y_i/L_i)·Y_i^chu/Y_i (rewSavedPwrManuf: thưởng giữ lại
        mà lẽ ra trả cho khối lượng khớp vào tường)."""
        if not res.doan:
            return 0.0
        lots = self.lot_tre_hep(pool)
        t = pool.t
        cua_chu = [(st.pos.tick_lower, st.pos.tick_upper, st.pos.liquidity) for st in pool._positions.values()
                   if st.pos.owner == chu and st.pos.liquidity > 0 and t - st.t_mint < self.H
                   and st.pos.tick_upper - st.pos.tick_lower < self.w_min]
        y = 0.0
        for tick, v_i, L_i in res.doan:
            Y = self._Y(lots, tick)
            if L_i > 0 and Y > 0:
                y += v_i * min(1.0, Y / L_i) * self._Y(cua_chu, tick) / Y
        return y

    def y_cua_tien_to(self, pool: Any, res: Any, tien_to: str) -> float:
        """Như y_cua_chu nhưng gộp mọi chủ có tên bắt đầu bằng tien_to (ví dụ "theo:" = wall ăn theo)."""
        if not res.doan:
            return 0.0
        lots = self.lot_tre_hep(pool)
        t = pool.t
        cua = [(st.pos.tick_lower, st.pos.tick_upper, st.pos.liquidity) for st in pool._positions.values()
               if st.pos.owner.startswith(tien_to) and st.pos.liquidity > 0 and t - st.t_mint < self.H
               and st.pos.tick_upper - st.pos.tick_lower < self.w_min]
        if not cua:
            return 0.0
        y = 0.0
        for tick, v_i, L_i in res.doan:
            Y = self._Y(lots, tick)
            if L_i > 0 and Y > 0:
                y += v_i * min(1.0, Y / L_i) * self._Y(cua, tick) / Y
        return y

    def pi_cua(self, pool: Any, res: Any) -> float:
        return self.y_cua(pool, res) / res.amount_in if res.amount_in > 0 else 0.0

    def du_dieu_kien(self, pool: Any, res: Any) -> float:
        """Khối lượng được ghi e = v − δ·y; thưởng = σ·e (trước trần)."""
        return max(0.0, res.amount_in - self.delta * self.y_cua(pool, res))

    def ty_le_bien(self, pool: Any, res: Any) -> float:
        """Phần được ghi của đơn vị khối lượng cuối cùng: 1 − δ·Y/L ở đoạn cuối của swap."""
        if not res.doan:
            return 1.0
        tick, _, L_i = res.doan[-1]
        if L_i <= 0:
            return 1.0
        return 1.0 - self.delta * min(1.0, self._Y(self.lot_tre_hep(pool), tick) / L_i)

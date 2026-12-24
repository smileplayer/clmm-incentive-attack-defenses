"""PWR (Provenance-Weighted Rewards), Algorithm 1 của bài TDSC, Sec. 4.2.

Thưởng của một swap s: r(s) = σ·v(s)·(1 − δ·π(s)), với π(s) là phần khối lượng do lot trẻ-hẹp khớp.
Lot trẻ-hẹp tại thời điểm t: t − t_j < H và w_j < w_min. Trần Q của chương trình đếm khối lượng giao dịch v
(`agents.farmer`), nên phần được ghi e = v − δ·y không quá Q và farmer không giao dịch thêm để bù phần bị trừ (Theorem 3(c)).

Ánh xạ lot ↔ engine: engine không có thao tác "tăng thanh khoản" vào vị thế cũ; mỗi lần mint tạo một vị thế
mới, nên mỗi vị thế là đúng một lot (ℓ = thanh khoản còn lại, w = tick_upper − tick_lower, t_j = t_mint).
Burn một phần làm giảm ℓ của chính lot đó, trùng luật "trừ lot trẻ nhất của vị thế" của Algorithm 1.

Nền của bảng vụ thật là trung bình của nhiều vị thế gộp vào dải 10 tick, nên tuổi và độ rộng của dải không nói lên tuổi và độ
rộng của LP thật. `nen_tre_hep` (khóa `bg_tre_hep`, mặc định 0) là phần nền quanh tường được coi là lot trẻ-hẹp.

π(s) tính trên các đoạn swap mà engine ghi trong SwapResult.doan: trong một đoạn giữa hai tick khởi tạo,
tập vị thế hoạt động không đổi, nên Y_i (tổng ℓ của lot trẻ-hẹp phủ đoạn) cũng không đổi.
"""
from __future__ import annotations

from typing import Any


class _Lot:
    """Danh sách lot trẻ-hẹp (lo, hi, ℓ, chủ) theo thứ tự duyệt vị thế, kèm Y(tick) nhớ đệm. Y tính bằng đúng phép
    sum() trên đúng thứ tự lot như bản cũ nên trùng từng bit."""

    __slots__ = ("day", "_lots", "_Y", "_con")

    def __init__(self, day: list[tuple[int, int, float, str]]):
        self.day = day
        self._lots = [(lo, hi, l) for lo, hi, l, _ in day]
        self._Y: dict[int, float] = {}
        self._con: dict[tuple[str, str], "_Lot"] = {}

    def Y(self, tick: int) -> float:
        y = self._Y.get(tick)
        if y is None:
            y = self._Y[tick] = sum(l for lo, hi, l in self._lots if lo <= tick < hi)
        return y

    def con(self, khoa: tuple[str, str], loc) -> "_Lot":
        c = self._con.get(khoa)
        if c is None:
            c = self._con[khoa] = _Lot([d for d in self.day if loc(d[3])])
        return c


class PWR:

    def __init__(self, H: float = 168, w_min: int = 10, delta: float = 1.0):
        if H < 0:
            raise ValueError("H phải ≥ 0")
        if w_min < 1:
            raise ValueError("w_min phải ≥ 1")
        if not 0.0 <= delta <= 1.0:
            raise ValueError("delta phải trong [0, 1]")
        self.H, self.w_min, self.delta = float(H), int(w_min), float(delta)
        self._dem: tuple[Any, tuple, "_Lot"] | None = None
        self.nen_tre_hep = 0.0

    @classmethod
    def tu_defense(cls, defense: dict | None) -> "PWR | None":
        if not defense or defense.get("name") not in ("pwr", "pwrd"):
            return None
        return cls(defense.get("H", 168), defense.get("w_min", 10), defense.get("delta", 1.0))

    def _nap(self, pool: Any) -> "_Lot":
        """Lot trẻ-hẹp của bể ở trạng thái hiện tại, nhớ đệm theo (bể, pool.t, số lần mint/burn, H, w_min). Bể không có
        bộ đếm `_phien_vi_the` thì tính lại mỗi lần. Thứ tự lot và thứ tự cộng giữ đúng như duyệt pool._positions."""
        phien = getattr(pool, "_phien_vi_the", None)
        if phien is None:
            return _Lot(self._duyet(pool))
        khoa = (pool.t, phien, self.H, self.w_min)
        c = self._dem
        if c is not None and c[0] is pool and c[1] == khoa:
            return c[2]
        lot = _Lot(self._duyet(pool))
        self._dem = (pool, khoa, lot)
        return lot

    def _duyet(self, pool: Any) -> list[tuple[int, int, float, str]]:
        t = pool.t
        ds = []
        song = getattr(pool, "_song", None) if not self.nen_tre_hep > 0 else None
        for st in (pool._positions if song is None else song).values():
            p = st.pos
            if p.liquidity > 0 and t - st.t_mint < self.H and p.tick_upper - p.tick_lower < self.w_min:
                ds.append((p.tick_lower, p.tick_upper, p.liquidity, p.owner))
            elif self.nen_tre_hep > 0 and p.owner.startswith("bg:") and p.tick_lower < 10 and p.tick_upper > -10:
                ds.append((p.tick_lower, p.tick_upper, self.nen_tre_hep * p.liquidity, p.owner))
        return ds

    def lot_tre_hep(self, pool: Any, bo_owner: str | None = None) -> list[tuple[int, int, float]]:
        """(tick_lower, tick_upper, ℓ) của mọi lot trẻ-hẹp đang có thanh khoản tại thời điểm pool.t
        (bỏ lot của bo_owner nếu có)."""
        return [(lo, hi, l) for lo, hi, l, o in self._nap(pool).day if o != bo_owner]

    @staticmethod
    def _Y(lots: list[tuple[int, int, float]], tick: int) -> float:
        return sum(l for lo, hi, l in lots if lo <= tick < hi)

    def y_cua(self, pool: Any, res: Any) -> float:
        """y = Σ v_i·Y_i/L_i trên các đoạn của swap (Algorithm 1, dòng 40–44)."""
        if not res.doan:
            return 0.0
        lot = self._nap(pool)
        if not lot.day:
            return 0.0
        y = 0.0
        for tick, v_i, L_i in res.doan:
            if L_i > 0:
                y += v_i * min(1.0, lot.Y(tick) / L_i)
        return y

    def y_cua_chu(self, pool: Any, res: Any, chu: str) -> float:
        """Phần y do lot trẻ-hẹp của `chu` khớp: Σ v_i·min(1, Y_i/L_i)·Y_i^chu/Y_i (rewSavedPwrManuf: thưởng giữ lại
        mà lẽ ra trả cho khối lượng khớp vào tường)."""
        if not res.doan:
            return 0.0
        lot = self._nap(pool)
        con = lot.con(("chu", chu), lambda o: o == chu)
        y = 0.0
        for tick, v_i, L_i in res.doan:
            Y = lot.Y(tick)
            if L_i > 0 and Y > 0:
                y += v_i * min(1.0, Y / L_i) * con.Y(tick) / Y
        return y

    def y_cua_tien_to(self, pool: Any, res: Any, tien_to: str) -> float:
        """Như y_cua_chu nhưng gộp mọi chủ có tên bắt đầu bằng tien_to (ví dụ "theo:" = wall ăn theo)."""
        if not res.doan:
            return 0.0
        lot = self._nap(pool)
        con = lot.con(("tien_to", tien_to), lambda o: o.startswith(tien_to))
        if not con.day:
            return 0.0
        y = 0.0
        for tick, v_i, L_i in res.doan:
            Y = lot.Y(tick)
            if L_i > 0 and Y > 0:
                y += v_i * min(1.0, Y / L_i) * con.Y(tick) / Y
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
        return 1.0 - self.delta * min(1.0, self._nap(pool).Y(tick) / L_i)

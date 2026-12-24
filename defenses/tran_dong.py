from __future__ import annotations

import statistics
from collections import deque


def c_V_hieu_luc(c_V: float, defense: dict | None) -> float:
    """Chi phí vốn nạn nhân cảm nhận: `warn` nhân he_so; biện pháp khác kèm cảnh báo luôn bật thì nhân `canh_bao` (mặc định 1)."""
    if defense and defense.get("name") == "warn":
        return float(defense["he_so"]) * c_V
    return float((defense or {}).get("canh_bao", 1.0)) * c_V


class TranDong:

    def __init__(self, Q: float, ty_le: float = 0.25, m: float = 3.0, N: int = 24, H: int = 24,
                 Q_dyn: float | None = None):
        if m <= 1 or N < 1 or H < 1:
            raise ValueError("cần m > 1, N ≥ 1, H ≥ 1")
        self.Q = float(Q)
        self.Q_dyn = float(Q_dyn) if Q_dyn is not None else float(ty_le) * self.Q
        self.m, self.N, self.H = float(m), int(N), int(H)
        self._nen: deque[float] = deque(maxlen=self.N)
        self.t_bao: int | None = None
        self.t_bao_dau: int | None = None
        self.so_buoc_bat = 0

    @classmethod
    def tu_defense(cls, defense: dict | None, Q: float) -> "TranDong | None":
        if not defense or defense.get("name") != "dyncap":
            return None
        return cls(Q, defense.get("ty_le", 0.25), defense.get("m", 3.0), defense.get("N", 24),
                   defense.get("H", 24), defense.get("Q_dyn"))

    def dang_bat(self, t: int) -> bool:
        return self.t_bao is not None and 0 < t - self.t_bao <= self.H

    def Q_hien_tai(self, t: int) -> float:
        if self.dang_bat(t):
            self.so_buoc_bat += 1
            return self.Q_dyn
        return self.Q

    def quan_sat(self, t: int, L: float) -> bool:
        tin_hieu = len(self._nen) == self.N and L > 0 and L > self.m * statistics.median(self._nen)
        if tin_hieu:
            self.t_bao = t
            if self.t_bao_dau is None:
                self.t_bao_dau = t
        elif not self.dang_bat(t):
            self._nen.append(L)
        return tin_hieu

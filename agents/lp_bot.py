"""Bot tạo lập thị trường: thanh khoản hẹp quanh giá, giữ dưới một giờ. Bước mô phỏng là một giờ nên mỗi giờ đặt lại
trước vòng farmer (thêm một lần nếu arbitrageur vừa kéo giá về trước lượt nạn nhân) và rút trước khi kẻ tấn công hành động.
L_truoc: L của bot ở từng giờ đầu, để bể dày hoặc mỏng đúng như đo trên chuỗi (chủ yếu trước khi dựng tường); hết danh sách thì về L. Giờ có L = 0 thì
không đặt."""
from __future__ import annotations

import math
from typing import Any

from agents.base import khoang_quanh_gia

CHU_BOT = "lpbot:0"


class LPBot:
    owner = CHU_BOT

    def __init__(self, L: float, w: int, L_truoc: list[float] | None = None):
        if not (math.isfinite(L) and L > 0):
            raise ValueError(f"L của bot phải hữu hạn > 0: {L!r}")
        if isinstance(w, bool) or not isinstance(w, int) or w < 1:
            raise ValueError(f"w của bot phải là int ≥ 1: {w!r}")
        if L_truoc is not None and not (isinstance(L_truoc, list) and all(math.isfinite(x) and x >= 0 for x in L_truoc)):
            raise ValueError(f"L_truoc của bot phải là danh sách số hữu hạn ≥ 0: {L_truoc!r}")
        self.L, self.w, self.L_truoc = L, w, L_truoc or []
        self.L_nay = self.L
        self.n_dat = 0
        self._pid: int | None = None

    def dat(self, pool: Any) -> None:
        self.rut(pool)
        self.L_nay = self.L_truoc[pool.t] if pool.t < len(self.L_truoc) else self.L
        if self.L_nay == 0:
            return
        self._pid = pool.mint(self.owner, *khoang_quanh_gia(pool, self.w, "giua"), self.L_nay)[0]
        self.n_dat += 1

    def rut(self, pool: Any) -> None:
        if self._pid is None:
            return
        pool.burn(self._pid)
        pool.collect(self._pid)
        self._pid = None

    def tom_tat(self) -> dict:
        return {"L": self.L, "w": self.w, "n_dat": self.n_dat}


def tao_bot(cfg_bot: dict | None) -> LPBot | None:
    if cfg_bot is None:
        return None
    if set(cfg_bot) - {"L_truoc"} != {"L", "w"}:
        raise ValueError(f"lp_bot phải có hai khóa L, w (thêm được L_truoc): {cfg_bot!r}")
    if cfg_bot["L"] == 0:
        return None
    return LPBot(**cfg_bot)

"""Bot tạo lập thị trường: thanh khoản hẹp quanh giá, giữ dưới một giờ. Bước mô phỏng là một giờ nên mỗi giờ đặt lại
trước vòng farmer (thêm một lần nếu arbitrageur vừa kéo giá về trước lượt nạn nhân) và rút trước khi kẻ tấn công hành động."""
from __future__ import annotations

import math
from typing import Any

from agents.base import khoang_quanh_gia

CHU_BOT = "lpbot:0"


class LPBot:
    owner = CHU_BOT

    def __init__(self, L: float, w: int):
        if not (math.isfinite(L) and L > 0):
            raise ValueError(f"L của bot phải hữu hạn > 0: {L!r}")
        if isinstance(w, bool) or not isinstance(w, int) or w < 1:
            raise ValueError(f"w của bot phải là int ≥ 1: {w!r}")
        self.L, self.w = L, w
        self.n_dat = 0
        self._pid: int | None = None

    def dat(self, pool: Any) -> None:
        self.rut(pool)
        self._pid = pool.mint(self.owner, *khoang_quanh_gia(pool, self.w, "giua"), self.L)[0]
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
    if set(cfg_bot) != {"L", "w"}:
        raise ValueError(f"lp_bot phải có đúng hai khóa L, w: {cfg_bot!r}")
    if cfg_bot["L"] == 0:
        return None
    return LPBot(cfg_bot["L"], cfg_bot["w"])

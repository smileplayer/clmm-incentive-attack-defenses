from __future__ import annotations

from collections import deque

TEN_HOP_LE = {None, "cap", "delay", "warn", "dyncap", "phat", "pwr", "pwrd"}


def ten_bien_phap(defense: dict | None) -> str | None:
    ten = defense.get("name") if defense else None
    if ten not in TEN_HOP_LE:
        raise NotImplementedError(f"biện pháp chưa cài: {ten}")
    return ten


def Q_hieu_luc(Q: float, defense: dict | None) -> float:
    if ten_bien_phap(defense) != "cap":
        return Q
    if "Q_cap" in defense:
        return min(Q, float(defense["Q_cap"]))
    return float(defense["ty_le"]) * Q


class LichTraThuong:

    def __init__(self, D: int = 0, don_vi: str = "token1", chiet_khau: float = 1.0,
                 clawback: float | None = None):
        if don_vi not in ("token1", "token0"):
            raise ValueError("don_vi phải là token1 hoặc token0")
        self.D, self.don_vi, self.chiet_khau = int(D), don_vi, float(chiet_khau)
        self.clawback = clawback
        self.da_thu_hoi = 0.0
        self._hang: deque[list] = deque()
        self._lp_cuoi: dict[str, int] = {}

    @classmethod
    def tu_defense(cls, defense: dict | None) -> "LichTraThuong":
        if ten_bien_phap(defense) != "delay":
            return cls()
        return cls(defense["D"], defense.get("don_vi", "token1"), defense.get("chiet_khau", 1.0),
                   defense.get("clawback"))

    @property
    def he_so_cam_nhan(self) -> float:
        return self.chiet_khau ** self.D

    def chot(self, t: int, owner: str, thuong_token1: float, gia: float,
             gia_tham_chieu: float | None = None) -> None:
        luong = thuong_token1 / gia if self.don_vi == "token0" else thuong_token1
        ref = gia if gia_tham_chieu is None else gia_tham_chieu
        self._hang.append([t + self.D, owner, luong, ref, t])

    def thu_hoi(self, gia: float, chu_lp: set[str], t: int) -> list[tuple[str, float]]:
        for o in chu_lp:
            self._lp_cuoi[o] = t
        if self.clawback is None:
            return []
        huy, giu = [], deque()
        for k in self._hang:
            tung_lp = self._lp_cuoi.get(k[1], -10**18) > k[4] - self.D
            if tung_lp and gia <= (1 - self.clawback) * k[3]:
                huy.append((k[1], k[2] * gia if self.don_vi == "token0" else k[2]))
            else:
                giu.append(k)
        self._hang = giu
        self.da_thu_hoi += sum(v for _, v in huy)
        return huy

    def den_han(self, t: int, gia: float) -> list[tuple[str, float]]:
        ra = []
        while self._hang and self._hang[0][0] <= t:
            _, owner, luong, _, _ = self._hang.popleft()
            ra.append((owner, luong * gia if self.don_vi == "token0" else luong))
        return ra

    def con_treo(self, gia: float, owner: str | None = None) -> float:
        return sum(k[2] * gia if self.don_vi == "token0" else k[2] for k in self._hang
                   if owner is None or k[1] == owner)

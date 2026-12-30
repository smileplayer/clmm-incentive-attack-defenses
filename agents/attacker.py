from __future__ import annotations

import math
from typing import Any

from agents.ban_thi_truong import ban_xuong, doc_ti_phan
from agents.base import Market, khoang_quanh_gia, tick_chua_gia


MOI_GIO = {"k_ngung": 12, "t_min": 96, "t_max": 216, "rho": 1.0, "band": 0.2, "buoc": 0.10,
           "mu_min": 0.25, "mu_max": 4.0, "nguong_giam": 0.8}


class Attacker:

    def __init__(self, owner: str, L_A: float, t_m: int, kho_token0: float, c_A: float,
                 w: int = 1, dung_tuong: list[tuple[int, float]] | None = None,
                 t_0: int | None = None, nguong_victim: float | None = None, so_buoc_xa: int = 1,
                 vi_tri: str = "tren", so_lat_rut: int = 1, kappa_gio: float | None = None,
                 moi_gio: dict | None = None, tre_xa: int = 0, kho_ti_le: float | None = None,
                 ti_phan_ban: float | None = None, quay_vong: list[tuple[int, int, float]] | None = None):
        if t_0 is None and nguong_victim is None:
            raise ValueError("cần t_0 hoặc nguong_victim")
        self.owner = owner
        self.L_A, self.w, self.c_A = L_A, w, c_A
        self.kho = kho_token0
        if kho_ti_le is not None and not kho_ti_le >= 0:
            raise ValueError("kho_ti_le phải ≥ 0")
        self.kho_ti_le = kho_ti_le
        self.ti_phan_ban = doc_ti_phan(ti_phan_ban)
        self.con_ban = 0.0
        self.x_nap_tuong = 0.0
        self.kho_dau = kho_token0
        self.lich = dung_tuong if dung_tuong is not None else [(t_m, 1.0)]
        self.quay_vong = quay_vong or []
        self._han_rut: dict[int, int] = {}
        self.t_0, self.nguong_victim = t_0, nguong_victim
        self.so_buoc_xa = so_buoc_xa
        if int(tre_xa) != tre_xa or tre_xa < 0:
            raise ValueError("tre_xa phải là số nguyên ≥ 0")
        self.tre_xa = int(tre_xa)
        if so_lat_rut < 1:
            raise ValueError("so_lat_rut phải ≥ 1")
        self.so_lat_rut = so_lat_rut
        self.tick_lower: int | None = None
        self.tick_upper: int | None = None
        self.tick_gia: int | None = None
        self.vi_tri = vi_tri
        self.tuong: list[int] = []
        self.t_rut: int | None = None
        self._luot_xa = 0
        self.kappa_gio = kappa_gio
        self._giu_den: int | None = None
        self.giu_them = 0
        self._t_mint: dict[int, int] = {}
        self.von_tuong = 0.0
        self.moi_gio = None if moi_gio is None else {**MOI_GIO, **moi_gio}
        self.L_A0 = L_A
        self._pico = 0.0
        self._t_pico = 0
        self.n_chinh = 0
        self.mu_cuoi = 1.0
        self.vi_the_phu: list[int] = []

    def _dat_khoang(self, pool: Any) -> None:
        self.tick_lower, self.tick_upper = khoang_quanh_gia(pool, self.w, self.vi_tri)
        self.tick_gia = tick_chua_gia(pool)

    def khoang_tuong(self) -> tuple[int | None, int | None]:
        return self.tick_lower, self.tick_upper

    def _mint_tuong(self, t: int, pool: Any, L: float) -> None:
        pid, a0, a1 = pool.mint(self.owner, self.tick_lower, self.tick_upper, L)
        self.tuong.append(pid)
        self._ghi_mint(pid, t, pool, a0, a1)

    tach_xa_10 = False

    def z_dung(self, pool: Any) -> float:
        return math.sqrt(self.c_A / (1 - pool.fee)) if self.c_A > 0 else 0.0

    def z_10(self) -> float:
        return math.sqrt(0.9) * 1.0001 ** (self.tick_lower / 2) * (1 + 1e-10) if self.tach_xa_10 else 0.0

    def dang_xa(self, t: int) -> bool:
        if self.t_rut is None:
            return False
        dau = self.t_rut + self.tre_xa
        return dau <= t < dau + self.so_buoc_xa

    def _L_victim(self, pool: Any) -> float:
        return sum(p.liquidity for p in pool.positions()
                   if p.owner.startswith("victim:") and p.tick_lower <= self.tick_gia < p.tick_upper)

    def _L_tuong(self, pool: Any) -> float:
        return sum(p.liquidity for p in pool.positions(self.owner) if p.id in self.tuong)

    def _ghi_mint(self, pid: int, t: int, pool: Any, a0: float, a1: float) -> None:
        self._t_mint[pid] = t
        self.von_tuong += a1 + a0 * pool.sqrt_price ** 2
        if self.kho_ti_le is not None and self.t_rut is None:
            self.x_nap_tuong += a0
            self.kho = self.kho_dau = self.kho_ti_le * self.x_nap_tuong

    def _ke_hoach_giu(self, t: int, pool: Any) -> int:
        D = pool.phat_rut_som
        P = pool.sqrt_price ** 2
        phat, them = 0.0, 0
        for pid in self.tuong:
            giu = t - self._t_mint[pid]
            if giu >= D:
                continue
            f0, f1 = pool.fees_owed(pid)
            phat += (f1 + f0 * P) * (D - giu) / D
            them = max(them, D - giu)
        return them if them > 0 and phat > self.kappa_gio * self.von_tuong * them else 0

    def _den_luc_rut(self, t: int, pool: Any) -> bool:
        if self._giu_den is not None:
            return t >= self._giu_den
        if self.moi_gio is not None:
            muon = self._moi_gio(t, pool)
        else:
            muon = ((self.t_0 is not None and t >= self.t_0)
                    or (self.nguong_victim is not None and self.tuong
                        and self._L_victim(pool) >= self.nguong_victim * self.L_A))
        if muon and self.kappa_gio is not None and pool.phat_rut_som and self.tuong:
            them = self._ke_hoach_giu(t, pool)
            if them > 0:
                self._giu_den, self.giu_them = t + them, them
                return False
        return bool(muon)

    def _moi_gio(self, t: int, pool: Any) -> bool:
        m = self.moi_gio
        L_V = self._L_victim(pool)
        if L_V > self._pico * 1.01:
            self._pico, self._t_pico = L_V, t
        if t >= m["t_max"]:
            return True
        if t < m["t_min"]:
            return False
        if self._pico <= 0.0:
            if t >= (self.t_0 if self.t_0 is not None else m["t_max"]):
                return True
        elif t - self._t_pico >= m["k_ngung"] or L_V <= m["nguong_giam"] * self._pico:
            return True
        if t > max(td for td, _ in self.lich) and L_V > 0:
            self._chinh_do_day(t, pool, L_V)
        return False

    def _chinh_do_day(self, t: int, pool: Any, L_V: float) -> None:
        m = self.moi_gio
        L_cu = self._L_tuong(pool)
        ty = L_V / L_cu if L_cu > 0 else 0.0
        if ty < m["rho"] * (1 - m["band"]):
            moi = max(L_cu * (1 - m["buoc"]), m["mu_min"] * self.L_A0)
        elif ty > m["rho"] * (1 + m["band"]):
            moi = min(L_cu * (1 + m["buoc"]), m["mu_max"] * self.L_A0)
        else:
            return
        if abs(moi - L_cu) <= 1e-9 * L_cu:
            return
        if moi > L_cu:
            pid, a0, a1 = pool.mint(self.owner, self.tick_lower, self.tick_upper, moi - L_cu)
            self.tuong.append(pid)
            self._ghi_mint(pid, t, pool, a0, a1)
        else:
            can = L_cu - moi
            for pid in reversed(self.tuong):
                L_p = next((p.liquidity for p in pool.positions(self.owner) if p.id == pid), 0.0)
                rut = min(L_p, can)
                if rut <= 0:
                    continue
                pool.burn(pid, None if rut >= L_p * (1 - 1e-12) else rut)
                can -= rut
                if can <= 1e-9 * L_cu:
                    break
        self.n_chinh += 1
        self._pico, self._t_pico = L_V, t

    def _quay_vong(self, t: int, pool: Any) -> None:
        """Mảnh tường nạp rồi rút trước giờ rút chính (giờ nạp, giờ rút, tỉ lệ L_A). Vốn quay vòng nên không cộng vào von_tuong."""
        for pid in [p for p, han in self._han_rut.items() if t >= han]:
            pool.burn(pid)
            pool.collect(pid)
            self.tuong.remove(pid)
            del self._han_rut[pid]
        for t_nap, t_rut, ty_le in self.quay_vong:
            if t == t_nap:
                if self.tick_lower is None:
                    self._dat_khoang(pool)
                pid = pool.mint(self.owner, self.tick_lower, self.tick_upper, ty_le * self.L_A)[0]
                self.tuong.append(pid)
                self._t_mint[pid] = t
                self._han_rut[pid] = t_rut

    def act(self, t: int, pool: Any, market: Market) -> None:
        if self.t_rut is None:
            if self.quay_vong:
                self._quay_vong(t, pool)
            for t_dung, ty_le in self.lich:
                if t == t_dung:
                    if self.tick_lower is None:
                        self._dat_khoang(pool)
                    self._mint_tuong(t, pool, ty_le * self.L_A)
            if self.tuong and self._den_luc_rut(t, pool):
                self.mu_cuoi = self._L_tuong(pool) / self.L_A0 if self.L_A0 else 1.0
                for pid in self.tuong + self.vi_the_phu:
                    L = next((p.liquidity for p in pool.positions(self.owner) if p.id == pid), 0.0)
                    if L <= 0:
                        continue
                    for _ in range(self.so_lat_rut - 1):
                        pool.burn(pid, L / self.so_lat_rut)
                    pool.burn(pid)
                for pid in self.tuong + self.vi_the_phu:
                    pool.collect(pid)
                self.t_rut = t
        if self.dang_xa(t) and self.kho > 0:
            con_lai = self.so_buoc_xa - self._luot_xa
            luong = self.kho / con_lai
            self._luot_xa += 1
            z_dung = self.z_dung(pool)
            if pool.sqrt_price <= z_dung:
                return
            if self.ti_phan_ban < 1.0:
                tong = pool.quote_swap(True, amount_in=luong, sqrt_price_limit=z_dung if z_dung > 0 else None).amount_in
                cua_att = self.ti_phan_ban * tong
                self.con_ban, luong = luong - cua_att, cua_att
                if luong <= 0:
                    return
            for x in ban_xuong(pool, self.owner, luong, z_dung, self.z_10()):
                self.kho -= x

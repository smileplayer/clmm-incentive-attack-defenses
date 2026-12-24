"""PLD: bộ phát hiện theo vị thế (bài TDSC Sec. 4.3, supp S3).

Tại mỗi Mint, cho mỗi tick lệnh mint phủ, tính sau mint:
- r = thanh khoản các lot trẻ hơn H (mọi độ rộng, mọi địa chỉ) / thanh khoản các lot già hơn;
- q = thanh khoản tick / median trên N tick quanh nó của thanh khoản cũ hơn H_D (bể trẻ hơn H_D: thanh khoản mint trong
  24 h đầu của bể);
- ι = token0 của cụm tài trợ / X(d), X(d) theo Lemma 7 (lượng token0 cần để đẩy giá xuống d), không tính thanh khoản
  của chính cụm (cụm rút được trước khi xả).
Báo động nếu r ≥ m, hoặc q ≥ D, hoặc (r ≥ 1 và ι ≥ 1); trong 24 h đầu của bể chỉ có nhánh tồn kho.
Engine không có lệnh tăng thanh khoản nên mỗi vị thế là một lot, tuổi tính từ t_mint.
"""
from __future__ import annotations

import math
from itertools import islice
from typing import Any

import numpy as np


class PLD:

    def __init__(self, H: int = 168, m: float = 3.0, D: float = 100.0, H_D: int = 720, N: int = 201,
                 d: float = 0.30, gio_dau: int = 24):
        if N < 1 or N % 2 == 0:
            raise ValueError("N phải lẻ và ≥ 1")
        if not 0.0 < d < 1.0:
            raise ValueError("d phải trong (0, 1)")
        self.H, self.m, self.D, self.H_D, self.N, self.d, self.gio_dau = H, m, D, H_D, N, d, gio_dau


    @staticmethod
    def _lot(pool: Any) -> list:
        song = getattr(pool, "_song", None)
        return list(song.values()) if song is not None else [st for st in pool._positions.values() if st.pos.liquidity > 0]

    @staticmethod
    def t_tao(pool: Any) -> int:
        """Giờ mint sớm nhất của mọi vị thế từng có. Bể chỉ thêm vị thế nên nhớ lại và chỉ xét phần mới; ai sửa t_mint của vị thế cũ
        (scenarios.run.dung_nen) phải xóa `pool._t_dau`."""
        ds, c = pool._positions, getattr(pool, "_t_dau", None)
        if c is None or c[0] < len(ds):
            moi = len(ds) - (c[0] if c else 0)
            t = min(st.t_mint for st in islice(reversed(ds.values()), moi))
            c = pool._t_dau = (len(ds), min(t, c[1]) if c else t)
        return c[1]

    @staticmethod
    def tuoi_be(pool: Any) -> int:
        return pool.t - PLD.t_tao(pool)

    @staticmethod
    def _phu(st, tick: int) -> bool:
        return st.pos.tick_lower <= tick < st.pos.tick_upper


    def r(self, pool: Any, tick: int) -> float:
        tre = gia = 0.0
        for st in self._lot(pool):
            if self._phu(st, tick):
                if pool.t - st.t_mint < self.H:
                    tre += st.pos.liquidity
                else:
                    gia += st.pos.liquidity
        if gia > 0:
            return tre / gia
        return math.inf if tre > 0 else 0.0


    def _lot_cu(self, pool: Any) -> list:
        lots = self._lot(pool)
        if self.tuoi_be(pool) >= self.H_D:
            return [st for st in lots if pool.t - st.t_mint >= self.H_D]
        t_tao = self.t_tao(pool)
        return [st for st in lots if st.t_mint < t_tao + self.gio_dau]

    def q(self, pool: Any, tick: int) -> float:
        cu = self._lot_cu(pool)
        nua = self.N // 2
        ticks = np.arange(tick - nua, tick + nua + 1)
        sau = np.zeros(len(ticks))
        for st in cu:
            sau += st.pos.liquidity * ((st.pos.tick_lower <= ticks) & (ticks < st.pos.tick_upper))
        trung_vi = float(np.median(sau))
        L = sum(st.pos.liquidity for st in self._lot(pool) if self._phu(st, tick))
        if trung_vi > 0:
            return L / trung_vi
        return math.inf if L > 0 else 0.0


    def X(self, pool: Any, bo_chu: set[str] | None = None) -> float:
        """Lemma 7: token0 cần để đẩy giá xuống d. `bo_chu`: bỏ thanh khoản của cụm này (cụm rút được trước khi xả, nên
        chỉ thanh khoản của người khác làm X tăng), tính theo từng đoạn giữa hai tick khởi tạo như engine."""
        from engine import sqrt_price_at_tick
        z_cuoi = pool.sqrt_price * math.sqrt(1.0 - self.d)
        cum = [(st.pos.tick_lower, st.pos.tick_upper, st.pos.liquidity) for st in self._lot(pool)
               if bo_chu and st.pos.owner in bo_chu]
        if not cum:
            return pool.quote_swap(zero_for_one=True, sqrt_price_limit=z_cuoi).amount_in
        z, tick, L, tong = pool.sqrt_price, pool.tick, pool.liquidity, 0.0
        while z > z_cuoi:
            nxt = pool._next_initialized(True, tick)
            z_bien = z_cuoi if nxt is None else max(sqrt_price_at_tick(nxt), z_cuoi)
            L_i = L - sum(l for lo, hi, l in cum if lo <= tick < hi)
            if L_i > 0:
                tong += L_i * (1.0 / z_bien - 1.0 / z)
            if nxt is None or z_bien > sqrt_price_at_tick(nxt):
                break
            z, tick = z_bien, nxt - 1
            L -= pool._ticks[nxt].liquidity_net
        return tong / (1.0 - pool.fee)

    @staticmethod
    def token0_cum(pool: Any, cum: set[str], so_du0: float) -> float:
        return so_du0 + sum(pool.position_amounts(st.pos.id)[0] for st in PLD._lot(pool) if st.pos.owner in cum)

    def iota(self, pool: Any, token0: float, bo_chu: set[str] | None = None) -> float:
        X = self.X(pool, bo_chu)
        return token0 / X if X > 0 else math.inf


    def bao_dong(self, r: float, q: float, iota: float, tuoi_be: int) -> bool:
        ton_kho = r >= 1.0 and iota >= 1.0
        if tuoi_be < self.gio_dau:
            return ton_kho
        return r >= self.m or q >= self.D or ton_kho

    def danh_gia_mint(self, pool: Any, tick_lower: int, tick_upper: int, token0: float,
                      cum: set[str] | None = None, tuoi_min: int = 0) -> list[int]:
        """Gọi ngay sau mint; trả các tick bị gắn cờ trong [tick_lower, tick_upper). `cum`: cụm tài trợ của minter, thanh
        khoản của cụm không tính vào X(d). `tuoi_min`: r và L chỉ tính các lot đã đứng ít nhất ngần ấy giờ.

        Cài đặt gộp: tập lot phủ tick chỉ đổi ở đầu mút lot nên r và L tính một lần cho mỗi đoạn giữa hai đầu mút (đúng
        các phép cộng, đúng thứ tự như r() và q() từng tick); hồ sơ thanh khoản cũ tính một lần cho cả dải rồi lấy trung vị
        cửa sổ N tick. Kết quả trùng từng bit với đánh giá từng tick."""
        tuoi = self.tuoi_be(pool)
        io = self.iota(pool, token0, cum) if token0 > 0 else 0.0
        if tick_upper <= tick_lower:
            return []
        lots = [st for st in self._lot(pool) if not tuoi_min or pool.t - st.t_mint >= tuoi_min]
        mo = {tick_lower, tick_upper}
        for st in lots:
            for b in (st.pos.tick_lower, st.pos.tick_upper):
                if tick_lower < b < tick_upper:
                    mo.add(b)
        mo = sorted(mo)
        doan = []
        for a, b in zip(mo, mo[1:]):
            tre = gia = 0.0
            phu = []
            for st in lots:
                if self._phu(st, a):
                    phu.append(st.pos.liquidity)
                    if pool.t - st.t_mint < self.H:
                        tre += st.pos.liquidity
                    else:
                        gia += st.pos.liquidity
            L = sum(phu)
            if gia > 0:
                r = tre / gia
            else:
                r = math.inf if tre > 0 else 0.0
            doan.append((a, b, r, L))
        cho_q = tuoi >= self.gio_dau
        can_q = [d for d in doan if cho_q and not self._chac_chan_bao_dong(d[2], io, tuoi)]
        co_q = self._q_theo_doan(pool, can_q, tick_lower, tick_upper) if can_q else {}
        kq = []
        for a, b, r, L in doan:
            if self._chac_chan_bao_dong(r, io, tuoi):
                kq.extend(range(a, b))
            elif a in co_q:
                qs = co_q[a]
                kq.extend(j for j in range(a, b) if self.bao_dong(r, qs[j - a], io, tuoi))
        return kq

    def _chac_chan_bao_dong(self, r: float, io: float, tuoi: int) -> bool:
        """Báo động đã chắc chắn chỉ từ r và ι (không cần q): các nhánh của bao_dong() không phụ thuộc q."""
        return self.bao_dong(r, -math.inf, io, tuoi)

    def _q_theo_doan(self, pool: Any, doan: list, tick_lower: int, tick_upper: int) -> dict[int, list[float]]:
        """q(tick) cho mọi tick trong các đoạn (a, b, r, L): L đã tính cho đoạn; trung vị cửa sổ N tick của thanh khoản
        cũ lấy từ một hồ sơ chung."""
        cu = self._lot_cu(pool)
        nua = self.N // 2
        goc = tick_lower - nua
        sau = np.zeros(tick_upper - tick_lower + 2 * nua)
        for st in cu:
            a = max(st.pos.tick_lower - goc, 0)
            b = min(st.pos.tick_upper - goc, len(sau))
            if b > a:
                sau[a:b] += st.pos.liquidity
        cua_so = np.lib.stride_tricks.sliding_window_view(sau, self.N)
        ra = {}
        for a, b, r, L in doan:
            tv = np.median(cua_so[a - tick_lower:b - tick_lower], axis=1).tolist()
            qs = []
            for trung_vi in tv:
                if trung_vi > 0:
                    qs.append(L / trung_vi)
                else:
                    qs.append(math.inf if L > 0 else 0.0)
            ra[a] = qs
        return ra

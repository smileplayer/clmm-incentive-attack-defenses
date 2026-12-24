"""Bể CLMM số nguyên, cùng API với `engine.pool.Pool`.

Giá (sqrtPriceX96), tick, thanh khoản hoạt động, lượng swap, vượt tick và tích lũy phí đều là số nguyên, tính bằng toán
của `engine.pool_q96` (TickMath, SqrtPriceMath, SwapMath, bước theo word 256 tick của TickBitmap) nên khớp từng wei với
Uniswap v3 / PancakeSwap v3. Phí theo kiểu Uniswap: feeGrowthGlobal/Outside dạng X128 (chia cho thanh khoản, làm tròn
xuống), phí của vị thế = L·(growthInside − last) >> 128.

Giao diện với tác nhân vẫn là số thực: 1 đơn vị số thực của token = SCALE = 10^18 đơn vị gốc. Thanh khoản và lượng
người dùng đưa vào được làm tròn tới số nguyên như ví thật; lượng bể nhận làm tròn lên, lượng bể trả làm tròn xuống
(như Uniswap: mint làm tròn lên, burn/swap-ra làm tròn xuống).

Giữ hai phần mở rộng không có trong Uniswap của `Pool`:
- `fee_weight` φ(w): phí chia theo L_i·φ(w_i)/Σ L_j·φ(w_j). Mỗi vị thế có trọng số nguyên W = round(φ·2^64) và thanh
  khoản trọng số nguyên Lw = L·W >> 64; feeGrowth tính trên ΣLw. Tổng Lw theo tick cộng/trừ đúng từng số nên tổng phí
  trả cho LP không vượt phí bể thu, chỉ hụt bụi làm tròn xuống (≤ 1 wei mỗi bước swap, mỗi vị thế).
- `phat_rut_som`: phạt rút sớm, phần phạt donate lại cho LP đang hoạt động — như `Pool`, tính trên số nguyên.

Một khác biệt cố ý với hợp đồng thật (giữ ngữ nghĩa của `Pool`): khi thanh khoản hoạt động bằng 0 và không còn tick khởi
tạo nào theo hướng swap thì swap dừng tại chỗ, không đẩy giá tới giới hạn. Đặt `het_thanh_khoan = "toi_gioi_han"` thì theo
đúng hợp đồng: giá tới giới hạn lệnh, không lấy thêm đầu vào.
"""
from __future__ import annotations

import bisect
import math
from collections.abc import Callable
from decimal import ROUND_HALF_EVEN, Decimal
from functools import lru_cache

from .log import EventLog
from .pool import Position, SwapResult
from .pool_q96 import (
    MAX_SQRT_RATIO, MAX_TICK, MIN_SQRT_RATIO, MIN_TICK, Q96, _next_from_amount0_up, amount0_delta, amount1_delta,
    get_sqrt_ratio_at_tick,
)
from .tick_math import sqrt_price_at_tick, tick_at_sqrt_price

Q128 = 1 << 128
_W1 = 1 << 64
_VO_HAN = 1 << 255
_HAI_CHIA_LOG = 2 / math.log(1.0001)


@lru_cache(maxsize=1 << 17)
def _z_tick(t: int) -> int:
    return get_sqrt_ratio_at_tick(t)


@lru_cache(maxsize=1 << 17)
def _s_tick(t: int) -> float:
    return sqrt_price_at_tick(t)


def _tick_tai(z: int) -> int:
    """TickMath.getTickAtSqrtRatio (tick lớn nhất có ratio(tick) ≤ z), dùng bảng ratio đã nhớ. Logarit chỉ để đoán gần đúng, hai
    vòng lặp chỉnh về đúng định nghĩa."""
    if not MIN_SQRT_RATIO <= z < MAX_SQRT_RATIO:
        raise ValueError("sqrtPriceX96 ngoài miền")
    t = max(MIN_TICK, min(MAX_TICK, math.floor(math.log(z / Q96) * _HAI_CHIA_LOG)))
    while t < MAX_TICK and _z_tick(t + 1) <= z:
        t += 1
    while _z_tick(t) > z:
        t -= 1
    return t


def _z_tu_so_thuc(z: float) -> int:
    """√P số thực → X96. Giữ đúng tick mà engine số thực gán cho z: z = sqrt_price_at_tick(t) → đúng ratio(t)."""
    z = float(z)
    if z <= 0:
        raise ValueError("√P phải dương")
    t = tick_at_sqrt_price(z)
    if t <= MIN_TICK:
        return MIN_SQRT_RATIO
    if t >= MAX_TICK:
        return MAX_SQRT_RATIO
    if z == sqrt_price_at_tick(t):
        return _z_tick(t)
    n = int(z * 2.0 ** 96)
    return min(max(n, _z_tick(t)), _z_tick(t + 1) - 1)


def _z_ra_so_thuc(z: int, tick: int) -> float:
    if z == _z_tick(tick):
        return _s_tick(tick)
    if tick < MAX_TICK and z == _z_tick(tick + 1):
        return _s_tick(tick + 1)
    return z / Q96


class _TickInt:
    __slots__ = ("gross", "net", "wnet", "out0", "out1")

    def __init__(self):
        self.gross = self.net = self.wnet = self.out0 = self.out1 = 0

    @property
    def liquidity_gross(self) -> float:
        return self.gross / PoolInt.SCALE

    @property
    def liquidity_net(self) -> float:
        return self.net / PoolInt.SCALE

    @property
    def weighted_net(self) -> float:
        return self.wnet / PoolInt.SCALE

    @property
    def fee_growth_outside0(self) -> float:
        return self.out0 / Q128

    @property
    def fee_growth_outside1(self) -> float:
        return self.out1 / Q128


_TICK_RONG = _TickInt()


class _PositionStateInt:
    __slots__ = ("pos", "weight", "W", "L", "Lw", "in0_last", "in1_last", "owed0_i", "owed1_i", "t_mint",
                 "mien0_i", "mien1_i")

    def __init__(self, pos: Position, weight: float, W: int, L: int, in0: int, in1: int, t_mint: int):
        self.pos, self.weight, self.W, self.L = pos, weight, W, L
        self.Lw = (L * W) >> 64
        self.in0_last, self.in1_last = in0, in1
        self.owed0_i = self.owed1_i = self.mien0_i = self.mien1_i = 0
        self.t_mint = t_mint

    @property
    def owed0(self) -> float:
        return self.owed0_i / PoolInt.SCALE

    @property
    def owed1(self) -> float:
        return self.owed1_i / PoolInt.SCALE


class PoolInt:
    SCALE = 10 ** 18

    def __init__(self, fee: float, sqrt_price: float, tick_spacing: int = 1,
                 fee_weight: Callable[[int], float] | None = None, phat_rut_som: int | None = None):
        if not 0 <= fee < 1:
            raise ValueError("fee phải trong [0, 1)")
        pip = round(fee * 1_000_000)
        if abs(pip - fee * 1_000_000) > 1e-6:
            raise ValueError(f"fee {fee} không là số nguyên pip (1e-6); bể số nguyên cần fee_pips nguyên")
        if tick_spacing < 1:
            raise ValueError("tick_spacing phải ≥ 1")
        if phat_rut_som is not None and phat_rut_som < 1:
            raise ValueError("phat_rut_som phải ≥ 1 bước")
        self.fee = fee
        self.fee_pips = int(pip)
        self.tick_spacing = tick_spacing
        self.sqrt_price_x96 = _z_tu_so_thuc(sqrt_price)
        self.tick = _tick_tai(self.sqrt_price_x96)
        self.liquidity_int = 0
        self.liquidity_weighted_int = 0
        self.fee_weight = fee_weight
        self.phat_rut_som = phat_rut_som
        self.g0 = self.g1 = 0
        self.t = 0
        self.log = EventLog()
        self._ticks: dict[int, _TickInt] = {}
        self._sorted_ticks: list[int] = []
        self._positions: dict[int, _PositionStateInt] = {}
        self._song: dict[int, _PositionStateInt] = {}
        self._phien_vi_the = 0
        self._next_id = 1
        self.sau_mint: Callable[[int, str, int, int], None] | None = None
        self.phi_tick: dict[int, float] = {}
        self.het_thanh_khoan = "dung"
        self.theo_word = True
        self.donate_mat_int = [0, 0]

    @classmethod
    def tu_q96(cls, fee_pips: int, sqrt_price_x96: int, tick_spacing: int = 1, **kw) -> "PoolInt":
        p = cls(fee_pips / 1_000_000, 1.0, tick_spacing, **kw)
        p.fee_pips = int(fee_pips)
        p.sqrt_price_x96 = int(sqrt_price_x96)
        p.tick = _tick_tai(p.sqrt_price_x96)
        return p

    @classmethod
    def _so_nguyen(cls, x: float) -> int:
        return int((Decimal(repr(float(x))) * cls.SCALE).to_integral_value(ROUND_HALF_EVEN))

    @classmethod
    def _so_thuc(cls, n: int) -> float:
        return n / cls.SCALE

    def _z_vao(self, z: float) -> int:
        if z == self.sqrt_price:
            return self.sqrt_price_x96
        return _z_tu_so_thuc(z)

    @property
    def sqrt_price(self) -> float:
        return _z_ra_so_thuc(self.sqrt_price_x96, self.tick)

    @sqrt_price.setter
    def sqrt_price(self, z: float) -> None:
        self.sqrt_price_x96 = _z_tu_so_thuc(z)

    @property
    def liquidity(self) -> float:
        return self.liquidity_int / self.SCALE

    @liquidity.setter
    def liquidity(self, L: float) -> None:
        self.liquidity_int = self._so_nguyen(L)

    @property
    def liquidity_weighted(self) -> float:
        return self.liquidity_weighted_int / self.SCALE

    @liquidity_weighted.setter
    def liquidity_weighted(self, Lw: float) -> None:
        self.liquidity_weighted_int = self._so_nguyen(Lw)

    @property
    def fee_growth_global0(self) -> float:
        return self.g0 / Q128

    @property
    def fee_growth_global1(self) -> float:
        return self.g1 / Q128

    def _check_range(self, tick_lower: int, tick_upper: int) -> None:
        if tick_lower >= tick_upper:
            raise ValueError("cần tick_lower < tick_upper")
        if tick_lower % self.tick_spacing or tick_upper % self.tick_spacing:
            raise ValueError(f"tick phải chia hết cho tick_spacing={self.tick_spacing}")
        if not (MIN_TICK <= tick_lower and tick_upper <= MAX_TICK):
            raise ValueError(f"tick ngoài [{MIN_TICK}, {MAX_TICK}]")

    def _update_tick(self, i: int, dL: int, dLw: int, upper: bool) -> None:
        info = self._ticks.get(i)
        if info is None:
            info = _TickInt()
            if i <= self.tick:
                info.out0, info.out1 = self.g0, self.g1
            self._ticks[i] = info
            bisect.insort(self._sorted_ticks, i)
        info.gross += dL
        info.net += -dL if upper else dL
        info.wnet += -dLw if upper else dLw
        if info.gross < 0:
            raise ArithmeticError(f"thanh khoản gộp ở tick {i} âm")
        if info.gross == 0:
            del self._ticks[i]
            self._sorted_ticks.pop(bisect.bisect_left(self._sorted_ticks, i))

    def _fee_growth_inside(self, lo: int, hi: int) -> tuple[int, int]:
        g0, g1 = self.g0, self.g1
        tl, tu = self._ticks.get(lo, _TICK_RONG), self._ticks.get(hi, _TICK_RONG)
        if self.tick >= lo:
            b0, b1 = tl.out0, tl.out1
        else:
            b0, b1 = g0 - tl.out0, g1 - tl.out1
        if self.tick < hi:
            a0, a1 = tu.out0, tu.out1
        else:
            a0, a1 = g0 - tu.out0, g1 - tu.out1
        return g0 - b0 - a0, g1 - b1 - a1

    def _accrue(self, st: _PositionStateInt) -> None:
        p = st.pos
        in0, in1 = self._fee_growth_inside(p.tick_lower, p.tick_upper)
        st.owed0_i += (st.Lw * (in0 - st.in0_last)) >> 128
        st.owed1_i += (st.Lw * (in1 - st.in1_last)) >> 128
        st.in0_last, st.in1_last = in0, in1

    def _active_sums_int(self, tick: int) -> tuple[int, int]:
        L = Lw = 0
        for st in self._song.values():
            p = st.pos
            if p.tick_lower <= tick < p.tick_upper:
                L += st.L
                Lw += st.Lw
        return L, Lw

    def _active_sums(self, tick: int) -> tuple[float, float]:
        L, Lw = self._active_sums_int(tick)
        return L / self.SCALE, Lw / self.SCALE

    def _in_range(self, p: Position) -> bool:
        return p.tick_lower <= self.tick < p.tick_upper

    def _log(self, kind: str, owner: str, **fields) -> None:
        self.log.append(self.t, kind, owner, sqrt_price_after=self.sqrt_price,
                        tick_after=self.tick, liquidity_active_after=self.liquidity, **fields)

    def _state(self, position_id: int) -> _PositionStateInt:
        try:
            return self._positions[position_id]
        except KeyError:
            raise KeyError(f"không có vị thế {position_id}") from None

    def _luong(self, st: _PositionStateInt, L: int, up: bool) -> tuple[int, int]:
        lo, hi = st.pos.tick_lower, st.pos.tick_upper
        zl, zu, z = _z_tick(lo), _z_tick(hi), self.sqrt_price_x96
        if self.tick < lo:
            return amount0_delta(zl, zu, L, up), 0
        if self.tick < hi:
            return amount0_delta(z, zu, L, up), amount1_delta(zl, z, L, up)
        return 0, amount1_delta(zl, zu, L, up)

    def mint_int(self, owner: str, tick_lower: int, tick_upper: int, L: int) -> tuple[int, int, int]:
        self._check_range(tick_lower, tick_upper)
        self._phien_vi_the += 1
        L = int(L)
        if L <= 0:
            raise ValueError("liquidity phải dương")
        weight = 1.0 if self.fee_weight is None else float(self.fee_weight(tick_upper - tick_lower))
        if not weight > 0:
            raise ValueError(f"φ(w) phải dương, nhận {weight}")
        W = _W1 if self.fee_weight is None else max(1, round(weight * _W1))
        pid = self._next_id
        self._next_id += 1
        pos = Position(pid, owner, tick_lower, tick_upper, L / self.SCALE)
        st = _PositionStateInt(pos, weight, W, L, 0, 0, self.t)
        self._update_tick(tick_lower, L, st.Lw, upper=False)
        self._update_tick(tick_upper, L, st.Lw, upper=True)
        st.in0_last, st.in1_last = self._fee_growth_inside(tick_lower, tick_upper)
        self._positions[pid] = self._song[pid] = st
        if self._in_range(pos):
            self.liquidity_int += L
            self.liquidity_weighted_int += st.Lw
        a0, a1 = self._luong(st, L, True)
        self._log("mint", owner, position_id=pid, tick_lower=tick_lower, tick_upper=tick_upper,
                  liquidity=L / self.SCALE, amount0=a0 / self.SCALE, amount1=a1 / self.SCALE)
        if self.sau_mint is not None:
            self.sau_mint(pid, owner, tick_lower, tick_upper)
        return pid, a0, a1

    def mint(self, owner: str, tick_lower: int, tick_upper: int, liquidity: float) -> tuple[int, float, float]:
        if not liquidity > 0:
            raise ValueError("liquidity phải dương")
        pid, a0, a1 = self.mint_int(owner, tick_lower, tick_upper, max(1, self._so_nguyen(liquidity)))
        return pid, a0 / self.SCALE, a1 / self.SCALE

    def burn_int(self, position_id: int, L: int | None = None) -> tuple[int, int]:
        st = self._state(position_id)
        self._phien_vi_the += 1
        p = st.pos
        L = st.L if L is None else int(L)
        if L < 0 or L > st.L:
            raise ValueError(f"rút {L} vượt thanh khoản vị thế {st.L}")
        self._accrue(st)
        phat0 = phat1 = 0
        if self.phat_rut_som and L > 0:
            giu = self.t - st.t_mint
            if giu < self.phat_rut_som:
                con = self.phat_rut_som - giu
                phat0 = max(st.owed0_i - st.mien0_i, 0) * con // self.phat_rut_som
                phat1 = max(st.owed1_i - st.mien1_i, 0) * con // self.phat_rut_som
                st.owed0_i -= phat0
                st.owed1_i -= phat1
            st.mien0_i, st.mien1_i = st.owed0_i, st.owed1_i
        a0, a1 = self._luong(st, L, False)
        if L > 0:
            Lw_moi = ((st.L - L) * st.W) >> 64
            dLw = st.Lw - Lw_moi
            st.L -= L
            st.Lw = Lw_moi
            p.liquidity = st.L / self.SCALE
            if st.L == 0:
                self._song.pop(position_id, None)
            if self._in_range(p):
                self.liquidity_int -= L
                self.liquidity_weighted_int -= dLw
            self._update_tick(p.tick_lower, -L, -dLw, upper=False)
            self._update_tick(p.tick_upper, -L, -dLw, upper=True)
        self._log("burn", p.owner, position_id=p.id, tick_lower=p.tick_lower,
                  tick_upper=p.tick_upper, liquidity=L / self.SCALE, amount0=-a0 / self.SCALE,
                  amount1=-a1 / self.SCALE)
        if phat0 > 0 or phat1 > 0:
            self._donate_int(p.owner, phat0, phat1)
        return a0, a1

    def burn(self, position_id: int, liquidity: float | None = None) -> tuple[float, float]:
        st = self._state(position_id)
        if liquidity is None:
            L = st.L
        else:
            x = float(liquidity)
            if x < 0 or x > st.pos.liquidity * (1 + 1e-12):
                raise ValueError(f"rút {x} vượt thanh khoản vị thế {st.pos.liquidity}")
            L = self._so_nguyen(x)
            if L >= st.L or st.L - L <= st.L * 1e-12:
                L = st.L
        a0, a1 = self.burn_int(position_id, L)
        return a0 / self.SCALE, a1 / self.SCALE

    def _donate_int(self, owner: str, a0: int, a1: int) -> bool:
        Lw = self.liquidity_weighted_int
        co = Lw > 0
        if co:
            self.g0 += (a0 << 128) // Lw
            self.g1 += (a1 << 128) // Lw
        else:
            self.donate_mat_int[0] += a0
            self.donate_mat_int[1] += a1
        self._log("donate", owner, fee0=a0 / self.SCALE, fee1=a1 / self.SCALE)
        return co

    def donate(self, owner: str, amount0: float, amount1: float) -> bool:
        return self._donate_int(owner, max(0, self._so_nguyen(amount0)), max(0, self._so_nguyen(amount1)))

    def _giu_phi(self, st: _PositionStateInt) -> bool:
        return (self.phat_rut_som is not None and st.L > 0
                and self.t - st.t_mint < self.phat_rut_som)

    def fees_owed_int(self, position_id: int) -> tuple[int, int]:
        st = self._state(position_id)
        p = st.pos
        in0, in1 = self._fee_growth_inside(p.tick_lower, p.tick_upper)
        return (st.owed0_i + ((st.Lw * (in0 - st.in0_last)) >> 128),
                st.owed1_i + ((st.Lw * (in1 - st.in1_last)) >> 128))

    def fees_owed(self, position_id: int) -> tuple[float, float]:
        f0, f1 = self.fees_owed_int(position_id)
        return f0 / self.SCALE, f1 / self.SCALE

    def fee_balances(self) -> list[dict]:
        rows = []
        for pid, st in self._positions.items():
            o0, o1 = self.fees_owed_int(pid)
            if o0 <= 0 and o1 <= 0:
                continue
            n0, n1 = (min(o0, st.mien0_i), min(o1, st.mien1_i)) if self._giu_phi(st) else (o0, o1)
            rows.append(dict(position_id=pid, owner=st.pos.owner, owed0=o0 / self.SCALE, owed1=o1 / self.SCALE,
                             locked0=(o0 - n0) / self.SCALE, locked1=(o1 - n1) / self.SCALE))
        return rows

    def collect_int(self, position_id: int) -> tuple[int, int]:
        st = self._state(position_id)
        self._accrue(st)
        if self._giu_phi(st):
            f0, f1 = min(st.owed0_i, st.mien0_i), min(st.owed1_i, st.mien1_i)
        else:
            f0, f1 = st.owed0_i, st.owed1_i
        st.owed0_i -= f0
        st.owed1_i -= f1
        st.mien0_i = max(0, st.mien0_i - f0)
        st.mien1_i = max(0, st.mien1_i - f1)
        self._log("collect", st.pos.owner, position_id=position_id, fee0=f0 / self.SCALE, fee1=f1 / self.SCALE)
        return f0, f1

    def collect(self, position_id: int) -> tuple[float, float]:
        f0, f1 = self.collect_int(position_id)
        return f0 / self.SCALE, f1 / self.SCALE

    def _next_initialized(self, zero_for_one: bool, tick: int) -> int | None:
        ts = self._sorted_ticks
        if zero_for_one:
            k = bisect.bisect_right(ts, tick) - 1
            return ts[k] if k >= 0 else None
        k = bisect.bisect_right(ts, tick)
        return ts[k] if k < len(ts) else None

    def _tick_ke(self, tick: int, lte: bool) -> tuple[int, bool]:
        """TickBitmap.nextInitializedTickWithinOneWord: dừng ở biên word 256 tick (nén) dù chưa khởi tạo."""
        s, ts = self.tick_spacing, self._sorted_ticks
        if not self.theo_word:
            t = self._next_initialized(lte, tick)
            if t is None:
                return (MIN_TICK, False) if lte else (MAX_TICK, False)
            return t, True
        c = tick // s
        if lte:
            dau = (c >> 8) << 8
            k = bisect.bisect_right(ts, c * s) - 1
            if k >= 0 and ts[k] >= dau * s:
                return ts[k], True
            return dau * s, False
        c1 = c + 1
        cuoi = ((c1 >> 8) << 8) + 255
        k = bisect.bisect_left(ts, c1 * s)
        if k < len(ts) and ts[k] <= cuoi * s:
            return ts[k], True
        return cuoi * s, False

    def _swap_core_int(self, down: bool, amount_in: int | None, lim: int | None, commit: bool):
        if lim is None:
            lim = MIN_SQRT_RATIO + 1 if down else MAX_SQRT_RATIO - 1
        else:
            lim = min(max(int(lim), MIN_SQRT_RATIO + 1), MAX_SQRT_RATIO - 1)
        z, tick, L, Lw = self.sqrt_price_x96, self.tick, self.liquidity_int, self.liquidity_weighted_int
        g = self.g0 if down else self.g1
        con = _VO_HAN if amount_in is None else int(amount_in)
        tin = tout = tfee = 0
        crossed: list[tuple[int, int]] = []
        doan: list[list] = []
        nhan, noi = tick, False
        fee = self.fee_pips
        giu = 1_000_000 - fee
        while con > 0 and (z > lim if down else z < lim):
            if L == 0 and self.het_thanh_khoan == "dung" and self._next_initialized(down, tick) is None:
                break
            t_ke, khoi_tao = self._tick_ke(tick, down)
            if t_ke < MIN_TICK:
                t_ke = MIN_TICK
            elif t_ke > MAX_TICK:
                t_ke = MAX_TICK
            z_ke, z_dau = _z_tick(t_ke), z
            rong = con * giu // 1_000_000
            if down:
                dich, n1 = (lim if z_ke < lim else z_ke), L << 96
                a_in = -((-(n1 * (z - dich)) // z) // dich)
                if rong >= a_in:
                    z = dich
                else:
                    z = _next_from_amount0_up(z, L, rong, True)
                    if z != dich:
                        a_in = -((-(n1 * (z_dau - z)) // z_dau) // z)
                a_out = L * (z_dau - z) >> 96
            else:
                dich = lim if z_ke > lim else z_ke
                a_in = -(-(L * (dich - z)) >> 96)
                if rong >= a_in:
                    z = dich
                else:
                    z += (rong << 96) // L
                    if z != dich:
                        a_in = -(-(L * (z - z_dau)) >> 96)
                a_out = (L << 96) * (z - z_dau) // z // z_dau
            phi = con - a_in if z != dich else -(-(a_in * fee) // giu)
            buoc = a_in + phi
            con -= buoc
            tin += buoc
            tout += a_out
            tfee += phi
            if Lw > 0:
                g += (phi << 128) // Lw
            if buoc > 0:
                if noi:
                    doan[-1][1] += buoc
                else:
                    doan.append([nhan, buoc, L])
                    noi = True
            if z == z_ke:
                if khoi_tao:
                    info = self._ticks[t_ke]
                    crossed.append((t_ke, g))
                    if down:
                        L -= info.net
                        Lw -= info.wnet
                    else:
                        L += info.net
                        Lw += info.wnet
                    if L < 0:
                        raise ArithmeticError("thanh khoản hoạt động âm khi vượt tick")
                tick = t_ke - 1 if down else t_ke
                if khoi_tao:
                    nhan, noi = tick, False
            elif z != z_dau:
                tick = _tick_tai(z)
        if commit:
            for i, g_at in crossed:
                info = self._ticks[i]
                if down:
                    info.out0 = g_at - info.out0
                    info.out1 = self.g1 - info.out1
                else:
                    info.out0 = self.g0 - info.out0
                    info.out1 = g_at - info.out1
            if down:
                self.g0 = g
            else:
                self.g1 = g
            self.sqrt_price_x96, self.tick, self.liquidity_int, self.liquidity_weighted_int = z, tick, L, Lw
        return tin, tout, tfee, z, tick, doan

    def _ket_qua(self, down: bool, z0: int, tick0: int, kq) -> SwapResult:
        tin, tout, tfee, z, tick, doan = kq
        S = self.SCALE
        return SwapResult(tin / S, tout / S, tfee / S, down, _z_ra_so_thuc(z0, tick0), _z_ra_so_thuc(z, tick),
                          tick0, tick, abs(tick - tick0), [(t, v / S, l / S) for t, v, l in doan])

    def _swap_ghi(self, owner: str, down: bool, amount_in: int | None, lim: int | None):
        z0, tick0 = self.sqrt_price_x96, self.tick
        kq = self._swap_core_int(down, amount_in, lim, commit=True)
        res = self._ket_qua(down, z0, tick0, kq)
        for tick, v, _ in res.doan:
            self.phi_tick[tick] = self.phi_tick.get(tick, 0.0) + v * self.fee * (1.0001 ** tick if down else 1.0)
        if down:
            tien = dict(amount0=res.amount_in, amount1=-res.amount_out, fee0=res.fee)
        else:
            tien = dict(amount0=-res.amount_out, amount1=res.amount_in, fee1=res.fee)
        self.log.append(self.t, "swap", owner, sqrt_price_after=res.sqrt_price_after, tick_after=self.tick,
                        liquidity_active_after=self.liquidity_int / self.SCALE, **tien)
        return res, kq

    def swap_int(self, owner: str, zero_for_one: bool, amount_in: int | None = None,
                 sqrt_price_limit_x96: int | None = None) -> tuple[int, int, int]:
        """Swap vào chính xác bằng số nguyên. Trả (vào gồm phí, ra, phí) theo đơn vị gốc."""
        if amount_in is None and sqrt_price_limit_x96 is None:
            raise ValueError("cần amount_in hoặc sqrt_price_limit")
        if amount_in is not None and amount_in < 0:
            raise ValueError("amount_in phải ≥ 0")
        _, kq = self._swap_ghi(owner, zero_for_one, amount_in, sqrt_price_limit_x96)
        return kq[0], kq[1], kq[2]

    def _vao(self, amount_in: float | None, sqrt_price_limit: float | None) -> tuple[int | None, int | None]:
        if amount_in is None and sqrt_price_limit is None:
            raise ValueError("cần amount_in hoặc sqrt_price_limit")
        if amount_in is not None and amount_in < 0:
            raise ValueError("amount_in phải ≥ 0")
        a = None if amount_in is None else self._so_nguyen(amount_in)
        lim = None if sqrt_price_limit is None else self._z_vao(sqrt_price_limit)
        return a, lim

    def swap(self, owner: str, zero_for_one: bool, amount_in: float | None = None,
             sqrt_price_limit: float | None = None) -> SwapResult:
        a, lim = self._vao(amount_in, sqrt_price_limit)
        return self._swap_ghi(owner, zero_for_one, a, lim)[0]

    def quote_swap(self, zero_for_one: bool, amount_in: float | None = None,
                   sqrt_price_limit: float | None = None) -> SwapResult:
        a, lim = self._vao(amount_in, sqrt_price_limit)
        z0, tick0 = self.sqrt_price_x96, self.tick
        return self._ket_qua(zero_for_one, z0, tick0, self._swap_core_int(zero_for_one, a, lim, commit=False))

    def hoi_gia_mua(self, amount_in: float) -> tuple[float, float]:
        """(amount_in, sqrt_price_after) của quote_swap(False, amount_in), bỏ các trường khác. Farmer hỏi hàng chục lần mỗi giờ."""
        a, _ = self._vao(amount_in, None)
        tin, _, _, z, tick, _ = self._swap_core_int(False, a, None, commit=False)
        return tin / self.SCALE, _z_ra_so_thuc(z, tick)

    def position_amounts(self, position_id: int) -> tuple[float, float]:
        st = self._state(position_id)
        a0, a1 = self._luong(st, st.L, False)
        return a0 / self.SCALE, a1 / self.SCALE

    def positions(self, owner: str | None = None) -> list[Position]:
        return [Position(p.id, p.owner, p.tick_lower, p.tick_upper, p.liquidity)
                for p in [st.pos for st in self._song.values()] if owner is None or p.owner == owner]

    def liquidity_at(self, tick: int) -> float:
        return sum(info.net for i, info in self._ticks.items() if i <= tick) / self.SCALE

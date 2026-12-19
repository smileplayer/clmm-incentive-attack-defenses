"""Engine số nguyên chép đúng toán của Uniswap v3 core (PancakeSwap v3 là bản fork, cùng toán).

Chép theo TickMath, FullMath, SqrtPriceMath, SwapMath, TickBitmap và vòng lặp `swap` của UniswapV3Pool.sol:
mọi phép làm tròn giống hợp đồng, nên phát lại log thật phải khớp từng wei. Dùng để kiểm engine số thực
(`engine.pool.Pool`) và phát lại vụ thật mà không phải "đồng bộ" giá giữa chừng.

Chỉ giữ phần quyết định giá: thanh khoản theo tick và swap. Không có phí tích lũy cho từng vị thế, phí giao thức,
oracle — các phần này không làm đổi giá hay lượng token của swap.
"""
from __future__ import annotations

import bisect
import math

MIN_TICK, MAX_TICK = -887272, 887272
MIN_SQRT_RATIO = 4295128739
MAX_SQRT_RATIO = 1461446703485210103287273052203988822378723970342
Q96 = 1 << 96
U256 = (1 << 256) - 1
U160 = (1 << 160) - 1
_MOT_TRIEU = 1_000_000

_HE_SO = (
    (0x2, 0xfff97272373d413259a46990580e213a), (0x4, 0xfff2e50f5f656932ef12357cf3c7fdcc),
    (0x8, 0xffe5caca7e10e4e61c3624eaa0941cd0), (0x10, 0xffcb9843d60f6159c9db58835c926644),
    (0x20, 0xff973b41fa98c081472e6896dfb254c0), (0x40, 0xff2ea16466c96a3843ec78b326b52861),
    (0x80, 0xfe5dee046a99a2a811c461f1969c3053), (0x100, 0xfcbe86c7900a88aedcffc83b479aa3a4),
    (0x200, 0xf987a7253ac413176f2b074cf7815e54), (0x400, 0xf3392b0822b70005940c7a398e4b70f3),
    (0x800, 0xe7159475a2c29b7443b29c7fa6e889d9), (0x1000, 0xd097f3bdfd2022b8845ad8f792aa5825),
    (0x2000, 0xa9f746462d870fdf8a65dc1f90e061e5), (0x4000, 0x70d869a156d2a1b890bb3df62baf32f7),
    (0x8000, 0x31be135f97d08fd981231505542fcfa6), (0x10000, 0x9aa508b5b7a84e1c677de54f3e99bc9),
    (0x20000, 0x5d6af8dedb81196699c329225ee604), (0x40000, 0x2216e584f5fa1ea926041bedfe98),
    (0x80000, 0x48a170391f7dc42444e8fa2),
)


def mul_div(a: int, b: int, d: int) -> int:
    return a * b // d


def mul_div_up(a: int, b: int, d: int) -> int:
    return -(-(a * b) // d)


def div_up(x: int, y: int) -> int:
    return -(-x // y)


def get_sqrt_ratio_at_tick(tick: int) -> int:
    t = abs(tick)
    if t > MAX_TICK:
        raise ValueError(f"tick {tick} ngoài [{MIN_TICK}, {MAX_TICK}]")
    r = 0xfffcb933bd6fad37aa2d162d1a594001 if t & 1 else 1 << 128
    for bit, k in _HE_SO:
        if t & bit:
            r = (r * k) >> 128
    if tick > 0:
        r = U256 // r
    return (r >> 32) + (1 if r & 0xffffffff else 0)


def get_tick_at_sqrt_ratio(z: int) -> int:
    """Tick lớn nhất có get_sqrt_ratio_at_tick(tick) ≤ z — đúng định nghĩa của TickMath.getTickAtSqrtRatio."""
    if not MIN_SQRT_RATIO <= z < MAX_SQRT_RATIO:
        raise ValueError("sqrtPriceX96 ngoài miền")
    t = math.floor(2 * math.log(z / Q96) / math.log(1.0001))
    t = max(MIN_TICK, min(MAX_TICK, t))
    while t < MAX_TICK and get_sqrt_ratio_at_tick(t + 1) <= z:
        t += 1
    while get_sqrt_ratio_at_tick(t) > z:
        t -= 1
    return t


def _next_from_amount0_up(z: int, L: int, amount: int, add: bool) -> int:
    if amount == 0:
        return z
    n1 = L << 96
    product = amount * z
    if add:
        if product <= U256:
            den = n1 + product
            if den <= U256:
                return mul_div_up(n1, z, den)
        return div_up(n1, n1 // z + amount)
    if product > U256 or n1 <= product:
        raise ArithmeticError("rút token0 vượt thanh khoản")
    return mul_div_up(n1, z, n1 - product)


def _next_from_amount1_down(z: int, L: int, amount: int, add: bool) -> int:
    if add:
        q = (amount << 96) // L if amount <= U160 else mul_div(amount, Q96, L)
        return z + q
    q = div_up(amount << 96, L) if amount <= U160 else mul_div_up(amount, Q96, L)
    if z <= q:
        raise ArithmeticError("rút token1 vượt thanh khoản")
    return z - q


def next_sqrt_from_input(z: int, L: int, amount_in: int, zero_for_one: bool) -> int:
    return _next_from_amount0_up(z, L, amount_in, True) if zero_for_one else _next_from_amount1_down(z, L, amount_in, True)


def next_sqrt_from_output(z: int, L: int, amount_out: int, zero_for_one: bool) -> int:
    return _next_from_amount1_down(z, L, amount_out, False) if zero_for_one else _next_from_amount0_up(z, L, amount_out, False)


def amount0_delta(za: int, zb: int, L: int, up: bool) -> int:
    if za > zb:
        za, zb = zb, za
    n1, n2 = L << 96, zb - za
    return div_up(mul_div_up(n1, n2, zb), za) if up else mul_div(n1, n2, zb) // za


def amount1_delta(za: int, zb: int, L: int, up: bool) -> int:
    if za > zb:
        za, zb = zb, za
    return mul_div_up(L, zb - za, Q96) if up else mul_div(L, zb - za, Q96)


def compute_swap_step(z: int, target: int, L: int, remaining: int, fee: int) -> tuple[int, int, int, int]:
    zfo = z >= target
    exact_in = remaining >= 0
    if exact_in:
        con = mul_div(remaining, _MOT_TRIEU - fee, _MOT_TRIEU)
        a_in = amount0_delta(target, z, L, True) if zfo else amount1_delta(z, target, L, True)
        z_next = target if con >= a_in else next_sqrt_from_input(z, L, con, zfo)
    else:
        a_out = amount1_delta(target, z, L, False) if zfo else amount0_delta(z, target, L, False)
        z_next = target if -remaining >= a_out else next_sqrt_from_output(z, L, -remaining, zfo)
    du = target == z_next
    if zfo:
        a_in = a_in if du and exact_in else amount0_delta(z_next, z, L, True)
        a_out = a_out if du and not exact_in else amount1_delta(z_next, z, L, False)
    else:
        a_in = a_in if du and exact_in else amount1_delta(z, z_next, L, True)
        a_out = a_out if du and not exact_in else amount0_delta(z, z_next, L, False)
    if not exact_in and a_out > -remaining:
        a_out = -remaining
    phi = remaining - a_in if exact_in and z_next != target else mul_div_up(a_in, fee, _MOT_TRIEU - fee)
    return z_next, a_in, a_out, phi


class PoolQ96:
    def __init__(self, fee_pips: int, sqrt_price_x96: int, tick_spacing: int = 1):
        if not 0 <= fee_pips < _MOT_TRIEU:
            raise ValueError("fee_pips phải trong [0, 1e6)")
        self.fee = int(fee_pips)
        self.spacing = int(tick_spacing)
        self.sqrt_price_x96 = int(sqrt_price_x96)
        self.tick = get_tick_at_sqrt_ratio(self.sqrt_price_x96)
        self.liquidity = 0
        self._gross: dict[int, int] = {}
        self._net: dict[int, int] = {}
        self._nen: list[int] = []

    def so_tick_khoi_tao(self) -> int:
        return len(self._nen)

    def dat_gia(self, sqrt_price_x96: int, tick: int | None = None) -> None:
        self.sqrt_price_x96 = int(sqrt_price_x96)
        self.tick = get_tick_at_sqrt_ratio(self.sqrt_price_x96) if tick is None else int(tick)
        self.liquidity = sum(n for t, n in self._net.items() if t <= self.tick)

    def _cap_nhat(self, t: int, dL: int, tren: bool) -> None:
        g = self._gross.get(t, 0) + dL
        if g < 0:
            raise ValueError(f"thanh khoản gộp ở tick {t} âm")
        if g == 0:
            self._gross.pop(t, None)
            self._net.pop(t, None)
            self._nen.pop(bisect.bisect_left(self._nen, t // self.spacing))
            return
        if t not in self._gross:
            bisect.insort(self._nen, t // self.spacing)
        self._gross[t] = g
        self._net[t] = self._net.get(t, 0) + (-dL if tren else dL)

    def modify(self, tick_lower: int, tick_upper: int, dL: int) -> None:
        dL = int(dL)
        if tick_lower >= tick_upper or tick_lower < MIN_TICK or tick_upper > MAX_TICK:
            raise ValueError("khoảng tick không hợp lệ")
        if dL == 0:
            return
        for t in (tick_lower, tick_upper):
            if self._gross.get(t, 0) + dL < 0:
                raise ValueError(f"rút {-dL} vượt thanh khoản ở tick {t}")
        self._cap_nhat(tick_lower, dL, False)
        self._cap_nhat(tick_upper, dL, True)
        if tick_lower <= self.tick < tick_upper:
            self.liquidity += dL

    def _tick_ke(self, tick: int, lte: bool) -> tuple[int, bool]:
        """TickBitmap.nextInitializedTickWithinOneWord: dừng ở biên word 256 tick dù chưa khởi tạo."""
        c = tick // self.spacing
        if lte:
            dau = (c >> 8) << 8
            k = bisect.bisect_right(self._nen, c) - 1
            if k >= 0 and self._nen[k] >= dau:
                return self._nen[k] * self.spacing, True
            return dau * self.spacing, False
        c1 = c + 1
        cuoi = ((c1 >> 8) << 8) + 255
        k = bisect.bisect_left(self._nen, c1)
        if k < len(self._nen) and self._nen[k] <= cuoi:
            return self._nen[k] * self.spacing, True
        return cuoi * self.spacing, False

    def swap(self, zero_for_one: bool, amount_specified: int, sqrt_price_limit_x96: int | None = None,
             ghi: bool = True) -> tuple[int, int]:
        """Trả (amount0, amount1) theo quy ước pool: dương = pool nhận. amount_specified > 0: vào chính xác; < 0: ra chính xác.
        ghi=False: chỉ hỏi giá, trạng thái mới để ở self.sau_hoi = (sqrtPriceX96, tick, liquidity)."""
        if amount_specified == 0:
            raise ValueError("amount_specified phải khác 0")
        lim = sqrt_price_limit_x96
        if lim is None:
            lim = MIN_SQRT_RATIO + 1 if zero_for_one else MAX_SQRT_RATIO - 1
        ok = (MIN_SQRT_RATIO < lim < self.sqrt_price_x96) if zero_for_one else (self.sqrt_price_x96 < lim < MAX_SQRT_RATIO)
        if not ok:
            raise ValueError("SPL: giới hạn giá sai phía hoặc ngoài miền")
        exact_in = amount_specified > 0
        con, tinh = int(amount_specified), 0
        z, tick, L = self.sqrt_price_x96, self.tick, self.liquidity
        while con != 0 and z != lim:
            z_dau = z
            t_ke, khoi_tao = self._tick_ke(tick, zero_for_one)
            t_ke = max(MIN_TICK, min(MAX_TICK, t_ke))
            z_ke = get_sqrt_ratio_at_tick(t_ke)
            dich = lim if (z_ke < lim if zero_for_one else z_ke > lim) else z_ke
            z, a_in, a_out, phi = compute_swap_step(z, dich, L, con, self.fee)
            if exact_in:
                con -= a_in + phi
                tinh -= a_out
            else:
                con += a_out
                tinh += a_in + phi
            if z == z_ke:
                if khoi_tao:
                    net = self._net[t_ke]
                    L += -net if zero_for_one else net
                    if L < 0:
                        raise ArithmeticError("thanh khoản hoạt động âm khi vượt tick")
                tick = t_ke - 1 if zero_for_one else t_ke
            elif z != z_dau:
                tick = get_tick_at_sqrt_ratio(z)
        if ghi:
            self.sqrt_price_x96, self.tick, self.liquidity = z, tick, L
        self.sau_hoi = (z, tick, L)
        if zero_for_one == exact_in:
            return amount_specified - con, tinh
        return tinh, amount_specified - con

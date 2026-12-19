from .log import COLUMNS, EventLog
from .pool import Pool, Position, SwapResult
from .pool_int import PoolInt
from .tick_math import (
    MAX_TICK, MIN_TICK, amounts_for_liquidity, liquidity_for_amounts, sqrt_price_at_tick,
    tick_at_sqrt_price,
)

ENGINE = {"float": Pool, "int": PoolInt}
HET_THANH_KHOAN = ("dung", "toi_gioi_han")


def tao_pool(cfg_or_kind=None, *args, **kw):
    """Tạo bể theo loại engine: "int_nhanh" (mặc định từ 11/12/2026: PoolInt, theo_word=False, bước thẳng tới tick khởi tạo kế; khớp float lệch
    tổng excess −0,003%, chậm hơn 9%), "int" (PoolInt, Q64.96, bước theo word 256 tick như hợp đồng) hoặc "float"
    (engine.pool.Pool, chọn tường minh).
    cfg_or_kind: chuỗi loại, hoặc dict cấu hình đọc khóa "engine" (thiếu → "int_nhanh"). Các tham số còn lại như Pool.
    Dict còn đọc khóa "het_thanh_khoan": "dung" (mặc định) | "toi_gioi_han" (L = 0 và hết tick phía trước thì giá tới
    giới hạn lệnh như Uniswap v3)."""
    het = "dung"
    if cfg_or_kind is None:
        kind = "int_nhanh"
    elif isinstance(cfg_or_kind, str):
        kind = cfg_or_kind
    else:
        kind = cfg_or_kind.get("engine") or "int_nhanh"
        het = cfg_or_kind.get("het_thanh_khoan", "dung")
    nhanh = kind == "int_nhanh"
    if nhanh:
        kind = "int"
    if het not in HET_THANH_KHOAN:
        raise ValueError(f"het_thanh_khoan lạ: {het!r} (chọn {list(HET_THANH_KHOAN)})")
    if kind not in ENGINE:
        raise ValueError(f"engine lạ: {kind!r} (chọn {sorted(ENGINE) + ['int_nhanh']})")
    pool = ENGINE[kind](*args, **kw)
    if nhanh:
        pool.theo_word = False
    pool.het_thanh_khoan = het
    return pool


def be_phat_lai(meta: dict, *args, **kw):
    """Bể để phát lại phép "bán thẳng". Mặc định là Pool số thực như trước; lượt chính bật `het_thanh_khoan` thì dùng
    cùng engine và cùng cách xử lý bể cạn với lượt chính."""
    het = meta.get("het_thanh_khoan") or "dung"
    if het == "dung":
        return Pool(*args, **kw)
    return tao_pool({"engine": meta.get("engine"), "het_thanh_khoan": het}, *args, **kw)


__all__ = [
    "Pool", "PoolInt", "Position", "SwapResult", "EventLog", "COLUMNS", "MIN_TICK", "MAX_TICK",
    "sqrt_price_at_tick", "tick_at_sqrt_price", "amounts_for_liquidity", "liquidity_for_amounts", "tao_pool", "be_phat_lai",
]

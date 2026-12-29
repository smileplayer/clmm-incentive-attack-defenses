"""Ví nào nghe cảnh báo và mỗi ví giữ bao nhiêu phần vốn, theo từng seed và kịch bản."""
from __future__ import annotations

import math
import zlib

import numpy as np

LECH_SEED = (0.0, 0.5, 0.25, 0.75)


def _so(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def so_nan_nhan(cfg: dict) -> int:
    mix = cfg.get("victim_mix")
    return int(sum(int(v) for v in mix.values())) if mix is not None else int(cfg["n_victims"])


def ti_le_nghe(cfg: dict) -> float | None:
    """Khóa `nghe_canh_bao` = {"p": p} (vắng mặt hoặc None = mọi ví đều nghe): phần vốn LP làm theo cảnh báo. Ví không nghe thấy hệ số
    chi phí vốn 1 ở cả cảnh báo luôn bật lẫn cờ của PWR+D."""
    x = cfg.get("nghe_canh_bao")
    if x is None:
        return None
    if not isinstance(x, dict) or set(x) != {"p"} or not _so(x["p"]) or not 0 <= x["p"] <= 1:
        raise ValueError(f"nghe_canh_bao phải gồm đúng p trong [0, 1]: {x!r}")
    p = float(x["p"])
    if p < 1 and cfg.get("c_V_von") is not None:
        raise ValueError("nghe_canh_bao chưa hỗ trợ c_V_von")
    if 0 < p < 1 and (not cfg.get("victim_nhom") or cfg.get("victim_mix") is not None):
        raise ValueError("nghe_canh_bao với 0 < p < 1 cần victim_nhom và không có victim_mix")
    return p


def ti_trong(cfg: dict) -> list[float] | None:
    """Khóa `victim_ti_trong` = [a_1, …] tổng 1 (vắng mặt hoặc None = chia đều): ví i nạp a_i lần mục tiêu của cả nhóm."""
    x = cfg.get("victim_ti_trong")
    if x is None:
        return None
    if not isinstance(x, (list, tuple)) or len(x) != so_nan_nhan(cfg) or not all(_so(a) and a >= 0 for a in x) or abs(sum(x) - 1) > 1e-9:
        raise ValueError(f"victim_ti_trong phải gồm đúng n_victims số ≥ 0, tổng 1: {x!r}")
    if not cfg.get("victim_nhom") or cfg.get("victim_mix") is not None:
        raise ValueError("victim_ti_trong cần victim_nhom và không có victim_mix")
    if cfg.get("c_V_von") is not None:
        raise ValueError("victim_ti_trong chưa hỗ trợ c_V_von")
    return [float(a) for a in x]


def phan_vi(cfg: dict, seed: int) -> list[tuple[float | None, bool]]:
    """(tỉ trọng vốn hoặc None khi chia đều, có nghe cảnh báo không) của từng nạn nhân theo thứ tự giờ vào.

    Chia đều: hoán vị riêng của (seed, kịch bản), p·n ví đầu nghe, nên tập ví nghe lồng nhau theo p. Ví to nhỏ: mỗi ví mang sẵn một số
    u trong [0, 1) và nghe khi u < p; u của seed 1 lệch seed 0 đúng 1/2, seed 3 lệch seed 2 đúng 1/2, nên ở p = 1/2 hai tập ví nghe bù
    nhau. Tỉ trọng và u hoán vị cùng nhau trước khi gán vào giờ vào (giờ vào đã xếp tăng, không hoán vị thì ví lớn luôn vào trước).
    Mười tỉ trọng bằng nhau thì coi như chia đều."""
    if cfg.get("scenario_id") is None:
        raise ValueError("nghe_canh_bao và victim_ti_trong cần scenario_id để có đúng luồng ngẫu nhiên của lượt chạy")
    n, p, a = so_nan_nhan(cfg), ti_le_nghe(cfg), ti_trong(cfg)
    kb = zlib.crc32(str(cfg["scenario_id"]).encode("utf-8"))
    p = 1.0 if p is None else p
    if a is None or max(a) - min(a) <= 1e-12:
        so = p * n
        if abs(so - round(so)) > 1e-9:
            raise ValueError(f"p·n_victims phải nguyên khi các ví bằng nhau: {p} × {n}")
        nghe = set(np.random.default_rng([int(seed), kb, 5501]).permutation(n)[:round(so)].tolist())
        return [(None, k in nghe) for k in range(n)]
    if 0 < p < 1 and seed not in range(len(LECH_SEED)):
        raise ValueError(f"ví to nhỏ với 0 < p < 1 chỉ có seed 0 tới {len(LECH_SEED) - 1}: {seed}")
    u = (np.random.default_rng([kb, 5502]).random(n) + (LECH_SEED[seed] if 0 < p < 1 else 0.0)) % 1.0
    return [(a[i], bool(u[i] < p)) for i in np.random.default_rng([int(seed), kb, 5503]).permutation(n)]


def von_nghe(cfg: dict, seed: int) -> float:
    """Phần vốn LP nghe cảnh báo trong lượt này."""
    vi = phan_vi(cfg, seed)
    return float(sum((1 / len(vi) if a is None else a) for a, nghe in vi if nghe))

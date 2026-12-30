"""Kịch bản bể đã có tường cũ (bài TDSC, E2): tường mới chỉ dày bằng một phần thanh khoản đã nằm sẵn trong tick của nó.

r = (thanh khoản cũ + tường mới) / thanh khoản cũ, đo trong tick tường ngay khi dựng xong; tường mới chiếm k = 1 − 1/r của tick. Sáu mức r phủ khoảng
1,01–2,86 đo được ở 14 vụ có tường cũ mà luật theo giờ bỏ sót. Tường mới giữ cỡ của kịch bản gốc, thanh khoản cũ là phần thêm vào.

Hai kiểu nền quanh tick:
- mot_tick: thanh khoản cũ dồn vào đúng tick tường, quanh nó mỏng như kịch bản gốc, nên nhánh q của PLD thấy ngay;
- nen_day: thêm một lớp cũ rộng ±100 tick để q chỉ bằng một nửa ngưỡng, tức chỉ còn nhánh tồn kho có thể báo (tình huống xấu nhất cho PLD).

Nạn nhân: chi phí vốn đặt lại để theo Lemma 4 họ vẫn nạp cùng một lượng so với tường mới như ở kịch bản gốc (cùng cách với `quet_vu_that.cau_hinh_vu`).
Kho của kẻ tấn công cộng thêm đúng lượng token0 cần để bán xuyên phần thanh khoản cũ, vì phần đó không rút theo tường. Giá đứng yên tới lúc dựng tường
(vol_pre = 0, như lưới vụ thật); để giá trôi thì tường mới rơi vào tick khác, không còn trùng tường cũ."""
from __future__ import annotations

import math

from engine import MAX_TICK, MIN_TICK, sqrt_price_at_tick
from scenarios.run import dai_nen, nap_config

MUC_R = (1.2, 1.5, 1.7, 1.9, 2.2, 2.8)
KIEU = ("mot_tick", "nen_day")
NUA_LOP = 100
Q_NEN_DAY = 50.0


def _token0(lo: int, hi: int, L: float) -> float:
    """Token0 phải bán để đẩy giá từ hết tick 0 xuống lo qua thanh khoản L trong [lo, hi)."""
    return L * (1 / sqrt_price_at_tick(lo) - 1 / sqrt_price_at_tick(min(hi, 1)))


def kich_ban(vu: dict, r: float, kieu: str) -> dict:
    if not r > 1:
        raise ValueError(f"r phải > 1: {r!r}")
    if kieu not in KIEU:
        raise ValueError(f"kiểu nền không hợp lệ: {kieu} (chọn {KIEU})")
    goc = {**nap_config("co_so"), **vu}
    L_A, n, z0 = goc["L_A"], goc["bg_n"], sqrt_price_at_tick(0) * 1.0001 ** 0.25
    nen = [[lo, hi, goc["L_bg"] / n] for lo, hi in dai_nen(z0 ** 2, goc["bg_band"], n)]
    nen.append([MIN_TICK, MAX_TICK, goc["bg_tail"] * goc["L_bg"]])
    san = sum(L for *_, L in nen)
    tong_cu = L_A / (r - 1)
    rong = max(r * tong_cu / Q_NEN_DAY - san, 0.0) if kieu == "nen_day" else 0.0
    cu = [[0, 1, max(tong_cu - san - rong, 0.0)], [-NUA_LOP, NUA_LOP + 1, rong]]
    b0 = sum(L for *_, L in cu) / L_A
    k = vu["k"] if b0 == 0 else (1 + b0) / (1 / math.sqrt(vu["k"]) + b0) ** 2
    return {**vu, "id": f"{vu['id']}_{kieu}_{r}", "k": k, "vol_pre": 0.0, "bg_vi_the": nen + [v for v in cu if v[2] > 0],
            "attacker_inventory": vu["attacker_inventory"] + sum(_token0(*v) for v in cu)}

from __future__ import annotations

import statistics
from types import SimpleNamespace

from agents.victim import VictimThichNghi
from scenarios.run import run


def _ti_so_mot_seed(cfg: dict, seed: int) -> float:
    log = run(cfg, seed)
    t_rut = next((r["t"] for r in log.rows if r["kind"] == "burn" and str(r["owner"]).startswith("attacker:")), None)
    if t_rut is None:
        raise ValueError("kẻ tấn công không rút lần nào, không có cửa sổ đo V")
    gio = t_rut - (cfg["t_m"] + 24)
    if gio <= 0:
        raise ValueError(f"cửa sổ đo V rỗng: kẻ tấn công rút ở giờ {t_rut}, cần sau giờ t_m + 24 = {cfg['t_m'] + 24}")
    mat = VictimThichNghi("do_V", c_V=1.0, window=cfg["subsidy_window"], H=gio, cach_uoc=cfg.get("victim_uoc", "tat_ca"),
                          luat="bo_arb" if cfg.get("adaptive_rule") == "bo_arb" else "cua_so24")
    be = SimpleNamespace(log=log, fee=cfg["fee"])
    mat.quan_sat(t_rut, be)
    return mat.uoc_V(t_rut, be) / (cfg["n_farmers"] * cfg["Q"])


def ti_so_V_gop(cfg: dict, seeds=(0, 1, 2)) -> float:
    """Trung vị theo seed của V nạn nhân thích nghi nhìn thấy mỗi cửa sổ trợ cấp / (n_farmers·Q, khối lượng dùng để đặt c_V).

    V đo từ giờ t_m + 24 tới hết giờ trước lần rút đầu của kẻ tấn công, bằng đúng cách đọc phí của `VictimThichNghi`;
    luật ewma72 nhìn cùng khối lượng nên đo như cửa sổ thường. Luôn đo khi không có biện pháp nào (kể cả chia phí theo
    độ rộng `phi`) và với một loại nạn nhân thích nghi, nên là hằng số của kịch bản."""
    do = {**cfg, "defense": None, "phi": None, "victim_type": "adaptive", "victim_mix": None, "he_so_c_V_thich_nghi": 1.0}
    return float(statistics.median(_ti_so_mot_seed(do, s) for s in seeds))

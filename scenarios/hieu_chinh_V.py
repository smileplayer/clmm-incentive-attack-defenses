from __future__ import annotations

import json
import os
import statistics
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

from agents.victim import VictimThichNghi
from scenarios.run import run


LAP = 3


def _ti_so_mot_seed(cfg: dict, seed: int) -> float:
    log = run(cfg, seed)
    t_rut = log.meta["t_rut"]
    if t_rut is None:
        raise ValueError("kẻ tấn công không rút lần nào, không có cửa sổ đo V")
    giu = t_rut - cfg["t_m"]
    gio = giu - (24 if giu > 24 else giu // 2)
    if cfg.get("do_V_luc_rut"):
        gio = int(cfg.get("victim_H", 24))
    if gio <= 0:
        raise ValueError(f"cửa sổ đo V rỗng: kẻ tấn công rút ở giờ {t_rut}, dựng tường ở giờ {cfg['t_m']}")
    mat = VictimThichNghi("do_V", c_V=1.0, window=cfg["subsidy_window"], H=gio, cach_uoc=cfg.get("victim_uoc", "tat_ca"),
                          luat="bo_arb" if cfg.get("adaptive_rule") == "bo_arb" else "cua_so24")
    be = SimpleNamespace(log=log, fee=cfg["fee"])
    mat.quan_sat(t_rut, be)
    return mat.uoc_V(t_rut, be) / (cfg["n_farmers"] * cfg["Q"])


def ti_so_V_gop(cfg: dict, seeds=(0, 1, 2)) -> float:
    """Trung vị theo seed của V nạn nhân thích nghi nhìn thấy mỗi cửa sổ trợ cấp / (n_farmers·Q, khối lượng dùng để đặt c_V).

    V đo từ giờ t_m + 24 (tường đứng tối đa 24 giờ thì từ nửa thời gian giữ) tới hết giờ trước lần rút đầu của kẻ tấn công, bằng đúng cách đọc phí của `VictimThichNghi`;
    có `do_V_luc_rut` thì đo đúng cửa sổ victim_H giờ mà nạn nhân nhìn ở giờ rút, cùng lúc với k của các vụ thật (tường dựng dần
    thì khối lượng trên cả thời gian giữ không đại diện cho giờ đó), lặp `LAP` vòng, vòng sau dùng tỉ số vòng trước vì
    mức nạp của nạn nhân làm đổi khối lượng;
    luật ewma72 nhìn cùng khối lượng nên đo như cửa sổ thường. Luôn đo khi không có biện pháp nào (kể cả chia phí theo
    độ rộng `phi`) và với một loại nạn nhân thích nghi, nên là hằng số của kịch bản."""
    do = {**cfg, "defense": None, "phi": None, "victim_type": "adaptive", "victim_mix": None, "he_so_c_V_thich_nghi": 1.0}
    for _ in range(LAP if cfg.get("do_V_luc_rut") else 1):
        h = float(statistics.median(_ti_so_mot_seed(do, s) for s in seeds))
        do["he_so_c_V_thich_nghi"] = h
    return h


def doc_h(out: Path) -> dict[str, float]:
    """Các tỉ số đã đo trước cho file kết quả `out` (`ghi_h`), rỗng nếu chưa đo."""
    f = out.with_name(f"{out.stem}_h.json")
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def ghi_h(out: Path, viec: dict[str, tuple], n: int) -> dict[str, float]:
    """Đo trước tỉ số của các khóa còn thiếu bằng n tiến trình rồi ghi <out>_h.json, để các phần --chia chạy song song khỏi đo
    lại cùng một kịch bản. viec: khóa → tham số của `quet_gd2.ti_so_kich_ban`."""
    from scenarios.quet_gd2 import ti_so_kich_ban
    h = doc_h(out)
    thieu = {k: v for k, v in viec.items() if k not in h}
    out.parent.mkdir(parents=True, exist_ok=True)
    f = out.with_name(f"{out.stem}_h.json")
    with ProcessPoolExecutor(n) as p:
        for k, r in [(k, p.submit(ti_so_kich_ban, *v)) for k, v in thieu.items()]:
            h[k] = r.result()
            f.with_suffix(".tam").write_text(json.dumps(h, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(f.with_suffix(".tam"), f)
    print(f"đã đo tỉ số c_V của {len(thieu)} kịch bản → {f}", flush=True)
    return h

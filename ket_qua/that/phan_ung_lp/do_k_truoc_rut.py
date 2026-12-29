"""k thật ở các vụ có nạn nhân, đo ngay trước lúc rút tường thay vì lúc sập.

python ket_qua/that/phan_ung_lp/do_k_truoc_rut.py   (thư mục 04_clmm_simulator)

`tham_so_vu.csv` tính k = 1/(1 + L_V/L_A)² với L_A lúc t_b, khi tường đã rút gần hết ở nhiều vụ, nên k bị kéo xuống. Nạn nhân
nạp theo thanh khoản đang đứng trước lúc rút. Phát lại Mint/Burn ở vị thế một tick [tl, tl+1] theo từng ví (L kẹp ≥ 0),
nhãn nạn nhân của Lu, rồi lấy s = L nạn nhân / L mọi ví khác tại: ngay trước t_0, trung bình theo thời gian trên [t_m, t_0],
và L nạn nhân ngay trước t_0 / L mọi ví khác lúc dày nhất (cột *_dinh: khớp với mô phỏng, nơi tường giữ nguyên cỡ tới lúc rút).
Đầu ra: do_k_truoc_rut.csv."""
from collections import defaultdict
from pathlib import Path
import importlib.util
import math

import pandas as pd

DAY = Path(__file__).resolve().parent


def _nap(ten: str, f: Path):
    spec = importlib.util.spec_from_file_location(ten, f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def do_vu(V: dict, ev: pd.DataFrame, nan_nhan: set) -> dict:
    e = ev[(ev.tickLower == V["tl"]) & (ev.tickUpper == V["tl"] + 1) & (ev.ts < V["t_0"])]
    cur: dict = defaultdict(int)
    nn = khac = dinh = 0
    truoc, tich_nn, tich_khac = V["t_m"], 0.0, 0.0
    for r in e.itertuples():
        if r.ts > truoc:
            tich_nn += nn * (r.ts - truoc)
            tich_khac += khac * (r.ts - truoc)
            truoc = r.ts
        moi = max(cur[r.origin] + (r.Lint if r.kind == "mint" else -r.Lint), 0)
        d = moi - cur[r.origin]
        cur[r.origin] = moi
        if r.origin in nan_nhan:
            nn += d
        else:
            khac += d
            dinh = max(dinh, khac)
    tich_nn += nn * (V["t_0"] - truoc)
    tich_khac += khac * (V["t_0"] - truoc)

    def k(a, b):
        return 1 / (1 + a / b) ** 2 if b > 0 else math.nan
    return dict(vu=V["vu"], pool=V["pool"][:10], tl=V["tl"], n_nan_nhan=len(nan_nhan), gio_giu=(V["t_0"] - V["t_m"]) / 3600,
                s_t0=nn / khac if khac > 0 else math.nan, k_t0=k(nn, khac),
                s_dinh=nn / dinh if dinh > 0 else math.nan, k_dinh=k(nn, dinh),
                tuong_con_t0=khac / dinh if dinh > 0 else math.nan,
                s_tb=tich_nn / tich_khac if tich_khac > 0 else math.nan, k_tb=k(tich_nn, tich_khac))


def main() -> None:
    import json
    rp = _nap("rut_phan_phoi", DAY.parent / "wall_an_theo" / "rut_phan_phoi.py")
    nhan = {}
    for f in rp.ART.glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        nhan[d["episode_id"]] = {x.lower() for x in d["victims_oot"] + d["victims_tb"]}
    ds = []
    for V in rp.doc_vu():
        nn = nhan[V["episode_id"]]
        if not nn:
            continue
        ev = rp.mb_be(V["pool"])
        r = do_vu(V, ev, nn)
        ngoai = do_vu(V, ev, {x for x in ev.origin.unique() if x not in V["attackers"]})
        r.update(s_t0_ngoai=ngoai["s_t0"], s_tb_ngoai=ngoai["s_tb"], n_att=len(V["attackers"]))
        ds.append(r)
    d = pd.DataFrame(ds)
    d.to_csv(DAY / "do_k_truoc_rut.csv", index=False)
    print(d.round(4).to_string(index=False))
    print(d[["s_t0", "k_t0", "s_tb", "k_tb", "s_dinh", "k_dinh"]].quantile([0.1, 0.25, 0.5, 0.75, 0.9]).round(3).to_string())


if __name__ == "__main__":
    main()

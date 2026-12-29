"""Mốc giá rời hẳn khỏi tick tường ở 8 vụ còn tường lúc rút, và các số đo lúc rút tính theo mốc đó.

python ket_qua/that/phan_ung_lp/do_moc_roi.py   (thư mục 04_clmm_simulator; cần do_manh_tuong.py, do_nen_luc_rut.py chạy trước)

t_oot của Lu là lần đầu giá rời tick tường. Ở vụ 7 đó là cú nhích 5 giây, ở vụ 22 là cú chớp 20 giây; tường, nạn nhân và khối lượng cày còn
nguyên sau đó 20 giờ và 10 ngày. Mốc ở đây (`t_roi`) là lần rời đầu tiên về phía sập kéo dài từ `TOI_THIEU` giây, tính cả lần đang rời lúc
t_oot (t_oot làm tròn theo block nên có thể trễ hơn swap rời tick một giây). t_oot của Lu giữ nguyên ở cột `t_oot_lu`.

Đo lại bằng đúng `do_vu` và `mot_vu` của hai script trên, chỉ thay mốc. Vụ mà mọi số đo của tường lệch không quá `NGUONG_DOI` thì chép nguyên
số cũ, để kết quả đã có của vụ đó không đổi. Cột `s_roi`: L nạn nhân kẹt lúc giá rời hẳn, chia L tường lúc rút; ở vụ 22 họ còn nạp thêm trong
331 giờ chờ xả nên s_roi = 1,41 còn s_rut = 1,01. Hai file cũ (manh_tuong.csv, nen_luc_rut.json) không bị ghi đè.
Đầu ra: moc_roi_gia.csv, manh_tuong_v2.csv, nen_luc_rut_v2.json."""
from pathlib import Path
import importlib.util
import json
import sys

import numpy as np
import pandas as pd

DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parents[2]))

from metrics import ngoai_repo  # noqa: E402
SWAP = ngoai_repo.SWAP_29
TOI_THIEU, NGUONG_DOI, NGAY = 600, 0.005, 86400


def _nap(ten: str, f: Path):
    s = importlib.util.spec_from_file_location(ten, f)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


dn = _nap("do_nen_luc_rut", DAY / "do_nen_luc_rut.py")
dmt = dn.dmt


def moc_roi(ts, tick, tl: int, huong: int, t_oot: float, toi_thieu: float = TOI_THIEU) -> tuple[int, int] | None:
    """(giây rời, số giây ở ngoài) của lần rời đầu tiên về phía sập (huong −1: tick xuống, 1: tick lên) kết thúc sau t_oot và kéo dài từ
    toi_thieu giây. ts, tick: tick sau từng swap, theo thời gian; lần rời kết thúc ở swap đầu tiên đưa giá về, hoặc ở swap cuối."""
    ts, ngoai = np.asarray(ts), (np.asarray(tick) - tl) * huong > 0
    dau = np.flatnonzero(np.diff(np.r_[False, ngoai]) & ngoai)
    for a in dau:
        ve = np.flatnonzero(~ngoai[a:])
        het = ts[a + ve[0]] if len(ve) else ts[-1]
        if het > t_oot and het - ts[a] >= toi_thieu:
            return int(ts[a]), int(het - ts[a])
    return None


def ket_luc_roi(d: pd.DataFrame, ke: set, t_roi: float) -> float:
    """Tổng L ở tick tường còn đứng lúc giá rời hẳn, trừ vị thế của kẻ tấn công."""
    return float(sum(x for i, _, b, x in dmt.cat_manh(d[d.ts <= t_roi]) if b is None and i not in ke))


def tick_theo_swap(pool: str, tu: float, den: float) -> pd.DataFrame:
    d = pd.read_parquet(SWAP / f"{pool}.parquet", columns=["ts", "block", "log_index", "tick"], filters=[("ts", ">=", int(tu)), ("ts", "<=", int(den))])
    return d.sort_values(["block", "log_index"], kind="stable")


def doc_cu() -> pd.DataFrame:
    return pd.read_csv(DAY / "manh_tuong.csv", float_precision="round_trip")


def main() -> None:
    from scenarios.quet_vu_that import vu_con_tuong
    rp = _nap("rut_phan_phoi", DAY.parent / "wall_an_theo" / "rut_phan_phoi.py")
    con = {x["vu"]: x["vu_id"] for x in vu_con_tuong()}
    huong = pd.read_csv(DAY.parent / "tham_so_vu_swap.csv").set_index("vu_id").huong
    cu, nen_cu = doc_cu(), json.loads((DAY / "nen_luc_rut.json").read_text(encoding="utf-8"))
    moc, manh, nen = [], [], {}
    for V in sorted((V for V in rp.doc_vu() if V["vu"] in con), key=lambda V: V["vu"]):
        vu, ma, h = V["vu"], con[V["vu"]], int(huong[con[V["vu"]]])
        s = tick_theo_swap(V["pool"], V["t_oot"] - NGAY, max(V["t_b"], V["t_oot"]) + 3 * NGAY)
        t_roi, keo_dai = moc_roi(s.ts, s.tick, V["tl"], h, V["t_oot"])
        moc.append(dict(vu=vu, vu_id=ma, t_oot_lu=int(V["t_oot"]), t_roi=t_roi, keo_dai=keo_dai, tre_giay=t_roi - int(V["t_oot"])))
        d = dmt.doc_vi_the(V["pool"])
        d = d[(d.tickLower == V["tl"]) & (d.tickUpper == V["tl"] + 1)]
        ke = dmt.vi_the_ke(d, rp.mb_be(V["pool"]), V["attackers"])
        r = dmt.do_vu(d, ke, V["t_m"], V["t_0"], t_roi)
        g = cu[cu.vu == vu]
        truoc = dict(g.iloc[0], manh=list(zip(g.tuoi_nap, g.tuoi_rut, g.ti_le)))
        lech, (_, n) = dmt.lech_lon_nhat(truoc, r), dn.mot_vu((dict(V, t_oot=t_roi), dict(r, vu_id=ma), h, rp.KQ))
        doi = lech > NGUONG_DOI
        if doi:
            cac_manh = r.pop("manh")
            g = pd.DataFrame([dict(vu=vu, vu_id=ma, **r, tuoi_nap=a, tuoi_rut=b, ti_le=x) for a, b, x in cac_manh])[list(cu.columns)]
        manh.append(g.assign(t_oot_lu=int(V["t_oot"]), t_roi=t_roi, s_roi=ket_luc_roi(d, ke, t_roi) / g.L_tuong.iloc[0]))
        nen[ma] = n if doi else nen_cu[ma]
        x, y = truoc, g.iloc[0]
        tong = lambda m: sum(m["nen_xa"]) + sum(m["nen_kia"]) + sum(m["rut_xa"]) + sum(m["rut_kia"]) + sum(z[-1] for z in m["manh"])
        print(f"vụ {vu}: rời trễ {t_roi - V['t_oot']:.0f} giây so với t_oot, ở ngoài {keo_dai / 3600:.1f} giờ; lệch lớn nhất {lech:.4f} → {'số mới' if doi else 'giữ số cũ'}; giữ "
              f"{x['gio_giu']} → {y.gio_giu}, trễ {x['tre_xa']} → {y.tre_xa}, s {x['s_rut']:.5f} → {y.s_rut:.5f} (lúc giá rời {manh[-1].s_roi.iloc[0]:.5f}), L {x['L_tuong']:.4g} → {y.L_tuong:.4g}, phần kẻ "
              f"{x['phan_ke']:.3f} → {y.phan_ke:.3f}; nền {tong(nen_cu[ma]):.4f} → đo được {tong(n):.4f}, cày {nen_cu[ma]['farm_24h']:.5f} → {n['farm_24h']:.5f}, khác "
              f"{nen_cu[ma]['khac_24h']:.5f} → {n['khac_24h']:.5f}", flush=True)
    pd.DataFrame(moc).to_csv(DAY / "moc_roi_gia.csv", index=False)
    pd.concat(manh, ignore_index=True).to_csv(DAY / "manh_tuong_v2.csv", index=False)
    (DAY / "nen_luc_rut_v2.json").write_text(json.dumps(nen, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

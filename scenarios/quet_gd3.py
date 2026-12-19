from __future__ import annotations

import argparse
import csv
import time
import warnings
from pathlib import Path

from agents.do_rong import l_tren_von
from engine import amounts_for_liquidity, sqrt_price_at_tick
from scenarios.batch import MUC, cau_hinh, cau_hinh_bien_the, to_hop_rq1
from scenarios.hieu_chinh import LV_chia_LA, do_sap
from scenarios.hieu_chinh_V import ti_so_V_gop
from scenarios.quet_gd2 import COT_C_V_GOP, K_NHO, LOAI_VICTIM, kiem_noi_tiep, loi_nhuan_dia_chi
from scenarios.run import run_frame

NAN = float("nan")
ALPHA = [0.5, 1.0, 1.5, 2.0, 3.0]
W0 = [10, 50, 200]
LUOI_PHI = [(0.0, 0)] + [(a, w0) for a in ALPHA for w0 in W0]
VU_CHON = ["L27_10", "L27_16", "L27_22"]
K_GIUA = [0.30, 0.35, 0.40, 0.50, 0.55, 0.60]
LP_LANH_MANH = [{"w": "tu_chon", "von": 1000.0}, {"w": 10, "von": 1000.0}]
KHOA = ["scenario_id", "alpha", "w0", "victim_type", "seed"]
ALPHA_WA = [1.5, 2.0, 3.0]
LUOI_PHI_WA = [(0.0, 0)] + [(a, w0) for a in ALPHA_WA for w0 in W0]
KHOA_WA = ["scenario_id", "alpha", "w0", "w_A", "victim_type", "seed"]
LUOI_PHI_RR = [(0.0, 0)] + [(a, w0) for a in ALPHA_WA for w0 in (10, 50, 200)]
LAM_RR = (0.0, 0.5, 1.0)
LUOI_W_RR = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000)
KHOA_RR = ["scenario_id", "alpha", "w0", "lam", "victim_type", "seed"]
BIEN_THE_GD3 = "goc"
LUOI_W_GD3 = None


def dat_w0(w0s: list[int]) -> None:
    global W0, LUOI_PHI, LUOI_PHI_WA, LUOI_W_GD3
    from agents.do_rong import LUOI_W
    W0 = sorted(w0s)
    LUOI_PHI = [(0.0, 0)] + [(a, w0) for a in ALPHA for w0 in W0]
    LUOI_PHI_WA = [(0.0, 0)] + [(a, w0) for a in ALPHA_WA for w0 in W0]
    LUOI_W_GD3 = tuple(sorted({*LUOI_W, *(w for w in (500, 1000, 2000, 5000) if w <= max(W0)), *W0}))


def muc_w_A(w0: int) -> list[int]:
    if w0 <= 0:
        return [1]
    return sorted({1, max(1, round(w0 / 4)), max(1, round(w0 / 2)), w0})


def to_hop_gd3(day_du: bool = True) -> list[dict]:
    rq1 = {v["id"]: v for v in to_hop_rq1()}
    kn = {v["id"]: v for v in to_hop_rq1({**MUC, "k": K_NHO}, tien_to="KN_")}
    vu = [rq1[i] for i in VU_CHON] + [kn["KN_" + i] for i in VU_CHON]
    if day_du:
        for j, k in enumerate(K_GIUA):
            nen = VU_CHON[(j + 2) % 3]
            v = {x["id"]: x for x in to_hop_rq1({**MUC, "k": [k, k, k]})}[nen]
            vu.append({**v, "id": f"KM{round(k * 100):02d}_{nen}"})
    return vu


def cau_hinh_gd3(vu: dict, alpha: float, w0: int, victim: str, w_A: int = 1, lam: float | None = None) -> dict:
    cfg = cau_hinh(vu) if BIEN_THE_GD3 == "goc" else cau_hinh_bien_the(vu, BIEN_THE_GD3)
    z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
    cfg.update(phi=None if alpha == 0 else {"alpha": alpha, "w0": w0}, victim_type=victim, w_victim="tu_chon",
               vi_tri_victim="giua", c_V_von=cfg["c_V"] * l_tren_von(1, z0, 0), lp_lanh_manh=LP_LANH_MANH,
               w_attacker=w_A, vi_tri_tuong="tren", tuong_von_co_dinh=True)
    if LUOI_W_GD3 is not None:
        cfg["luoi_w"] = LUOI_W_GD3
    if lam is not None:
        cfg.update(victim_rui_ro={"lam": lam, "vi_tri": ["giua"]}, luoi_w=LUOI_W_RR)
    return cfg


def chi_so_victim(df) -> dict:
    from metrics.pnl import victim_loss
    from metrics.phases import phases
    m = df.attrs["meta"]
    t_rut, wt = m["t_rut"], m["wall_tick"]
    r = dict(von_victim=0.0, L_victim_tuong=0.0, phan_duong_sap=NAN, vl_loss_full=0.0, vl_E_full=0.0,
             vl_E_nonalpha=0.0, vl_fees=0.0, vl_von_nap=0.0, vl_lai_tien=0.0)
    v = df[(df.role == "victim") & df.kind.isin(["mint", "burn"])]
    if t_rut is None or v.empty:
        return r
    step = df[df.kind == "step"].set_index("t").sqrt_price_after
    z_truoc = float(step.loc[t_rut - 1])
    xa = df[(df.t >= t_rut) & (df.t < t_rut + m["dump_steps"])]
    z_day = float(min(xa.sqrt_price_after.min(), z_truoc))
    truoc = v[v.t < t_rut]
    von = quet = L_tuong = 0.0
    for pid, g in truoc.groupby("position_id"):
        L = float((g.liquidity * g.kind.map({"mint": 1.0, "burn": -1.0})).sum())
        if L <= 0:
            continue
        lo, hi = int(g.tick_lower.iloc[0]), int(g.tick_upper.iloc[0])
        za, zb = sqrt_price_at_tick(lo), sqrt_price_at_tick(hi)
        a0, a1 = amounts_for_liquidity(z_truoc, za, zb, L)
        von += a0 * z_truoc ** 2 + a1
        quet += L * max(0.0, min(zb, z_truoc) - max(za, z_day))
        if lo <= wt < hi:
            L_tuong += L
    r.update(von_victim=von, L_victim_tuong=L_tuong, phan_duong_sap=quet / von if von > 0 else NAN)
    z_cuoi = float(step.iloc[-1])
    mint = v[v.kind == "mint"]
    nap = float((mint.amount0 * mint.sqrt_price_after ** 2 + mint.amount1).sum())
    burn = v[v.kind == "burn"]
    nhan = float(-(burn.amount0 * z_cuoi ** 2 + burn.amount1).sum())
    for pid, g in v.groupby("position_id"):
        L = float((g.liquidity * g.kind.map({"mint": 1.0, "burn": -1.0})).sum())
        if L > 1e-9 * float(g.liquidity.max()):
            a0, a1 = amounts_for_liquidity(z_cuoi, sqrt_price_at_tick(int(g.tick_lower.iloc[0])),
                                           sqrt_price_at_tick(int(g.tick_upper.iloc[0])), L)
            nhan += a0 * z_cuoi ** 2 + a1
    col = df[(df.kind == "collect") & (df.role == "victim")]
    phi = float((col.fee1 + col.fee0 * z_cuoi ** 2).sum())
    r.update(vl_von_nap=nap, vl_fees=phi, vl_lai_tien=nhan + phi - nap)
    try:
        lo, hi = m["wall_range"]
        tg = victim_loss(df, phases(df, width=hi - lo, wall=(lo, hi)), victims=set(v.owner)).loc["TOTAL"]
        r.update(vl_loss_full=float(tg.loss_full), vl_E_full=float(tg.E_full), vl_E_nonalpha=float(tg.E_nonalpha))
    except ValueError:
        r.update(vl_loss_full=NAN, vl_E_full=NAN, vl_E_nonalpha=NAN)
    return r


def dong_ket_qua(vu: dict, alpha: float, w0: int, victim: str, seed: int, w_A: int | None = None,
                 lam: float | None = None, he_so: float | None = None) -> dict:
    """he_so: None = không dùng c_V gộp, không thêm cột; số = nhân c_V của nạn nhân thích nghi."""
    cfg = cau_hinh_gd3(vu, alpha, w0, victim, w_A or 1, lam)
    if he_so is not None:
        cfg[COT_C_V_GOP] = he_so
    df = run_frame(cfg, seed)
    m = df.attrs["meta"]
    sw = df[df.kind == "swap"]
    r = {"scenario_id": vu["id"], "alpha": alpha, "w0": w0, **({} if w_A is None else {"w_A": w_A}),
         **({} if lam is None else {"lam": lam, "vi_tri_victim": m["victim_vi_tri_chon"],
                                     "c_eff": m["victim_c_eff"]}),
         "victim_type": victim, "seed": seed, "L_A_eff": m["L_A_eff"],
         **{k: m[k] for k in ("L_A", "k", "c_V", "c_V_von", "sigma", "Q", "bg_band", "attacker_inventory")},
         "w_victim": m["w_victim_chon"], "LV_chia_LA": LV_chia_LA(df), "t_rut": m["t_rut"],
         "do_sap": do_sap(df) if m["t_rut"] is not None else NAN,
         "vol_farmer": sw[sw.role == "farmer"].amount1.clip(lower=0).sum(), "vol_tong": sw.amount1.abs().sum()}
    r.update(chi_so_victim(df))
    r.update(loi_nhuan_dia_chi(df))
    for k, d in enumerate(m["lp_lanh_manh_kq"]):
        r.update({f"lp{k}_{c}": d[c] for c in ("w", "phi_tren_von", "trong_dai", "L_gia", "truot")})
    return r if he_so is None else {**r, COT_C_V_GOP: he_so}


def ti_so_gd3(vu: dict) -> float:
    """Một tỉ số cho mỗi kịch bản, đo khi chia phí như cũ, tường một tick, nạn nhân không tính rủi ro: đó là chi phí vốn
    của nạn nhân, không được đổi theo φ, w_A hay λ."""
    return ti_so_V_gop(cau_hinh_gd3(vu, 0.0, 0, "adaptive"))


def danh_sach_viec(seeds: int, nhanh: bool = False, w_A: bool = False, rui_ro: bool = False) -> list[tuple]:
    if rui_ro:
        ds, phi = to_hop_gd3(day_du=False), LUOI_PHI_RR
        if nhanh:
            ds, phi, seeds = ds[:1], [(0.0, 0), (2.0, 50)], 1
        return [(vu, a, w0, vt, sd, None, lam) for vu in ds for a, w0 in phi for lam in LAM_RR for vt in LOAI_VICTIM
                for sd in range(seeds)]
    ds, phi = to_hop_gd3(), (LUOI_PHI_WA if w_A else LUOI_PHI)
    if nhanh:
        ds, phi, seeds = [ds[0], ds[3]], [(0.0, 0), (2.0, W0[len(W0) // 2])], 1
    if w_A:
        return [(vu, a, w0, vt, sd, wa) for vu in ds for a, w0 in phi for wa in muc_w_A(w0) for vt in LOAI_VICTIM
                for sd in range(seeds)]
    return [(vu, a, w0, vt, sd, None) for vu in ds for a, w0 in phi for vt in LOAI_VICTIM for sd in range(seeds)]


def chay(seeds: int, out: Path, nhanh: bool = False, w_A: bool = False, rui_ro: bool = False,
         c_V_gop: bool = False) -> None:
    warnings.filterwarnings("ignore")
    out.parent.mkdir(parents=True, exist_ok=True)
    da_co, cot = set(), None
    if out.exists() and out.stat().st_size > 0:
        with out.open(encoding="utf-8", newline="") as f:
            rd = csv.DictReader(f)
            cot = rd.fieldnames
            da_co = {tuple(row[k] for k in (KHOA_RR if rui_ro else KHOA_WA if w_A else KHOA)) for row in rd}
        kiem_noi_tiep(out, cot or [], c_V_gop)

    def ma(vu, a, w0, vt, sd, wa, lam=None):
        return (vu["id"], str(a), str(w0), *([] if wa is None else [str(wa)]), *([] if lam is None else [str(lam)]),
                vt, str(sd))
    viec = [v for v in danh_sach_viec(seeds, nhanh, w_A, rui_ro) if ma(*v) not in da_co]
    print(f"[gd3] {len(da_co)} lượt đã có, còn {len(viec)} lượt → {out}")
    t0 = time.time()
    ti_so: dict[str, float] = {}
    with out.open("a", encoding="utf-8", newline="") as f:
        w = None
        for i, v in enumerate(viec):
            h = None
            if c_V_gop:
                h = 1.0
                if v[3] != "omniscient":
                    if v[0]["id"] not in ti_so:
                        ti_so[v[0]["id"]] = ti_so_gd3(v[0])
                    h = ti_so[v[0]["id"]]
            r = dong_ket_qua(*v, he_so=h)
            if w is None:
                cot = cot or list(r)
                w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
                if f.tell() == 0:
                    w.writeheader()
            w.writerow(r)
            f.flush()
            if (i + 1) % 100 == 0 or i == len(viec) - 1:
                da = time.time() - t0
                print(f"{i + 1}/{len(viec)} · {da:.0f}s · còn ≈ {da / (i + 1) * (len(viec) - i - 1) / 60:.1f} phút")
    print(f"Xong → {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--out", default=None)
    ap.add_argument("--nhanh", action="store_true")
    ap.add_argument("--w_A", action="store_true", help="kẻ tấn công nới tường w_A ∈ {1, w₀/4, w₀/2, w₀}, vốn cố định")
    ap.add_argument("--rui_ro", action="store_true", help="victim tính rủi ro theo khoảng, λ ∈ {0; 0,5; 1}")
    ap.add_argument("--w0", type=int, nargs="+", default=None,
                    help="thay lưới w₀ (vd --w0 1000 2000), nới lưới độ rộng; file ra thêm hậu tố _w0lon")
    ap.add_argument("--bien_the", default="goc", help="biến thể môi trường (scenarios.batch.BIEN_THE); f001 = phí 0,01%%; file ra thêm hậu tố")
    ap.add_argument("--c_V_gop", action="store_true",
                    help="nhân c_V của nạn nhân thích nghi với tỉ số khối lượng gộp / khối lượng farmer của kịch bản; file ra thêm đuôi _cVgop")
    a = ap.parse_args()
    goc = ("ket_qua/gd3/tomtat_ruiro.csv" if a.rui_ro else "ket_qua/gd3/tomtat_wA.csv" if a.w_A
           else "ket_qua/gd3/tomtat.csv")
    if a.w0:
        dat_w0(a.w0)
        goc = goc.replace(".csv", "_w0lon.csv")
    if a.bien_the != "goc":
        BIEN_THE_GD3 = a.bien_the
        goc = goc.replace(".csv", f"_{a.bien_the}.csv")
    if a.c_V_gop:
        goc = goc.replace(".csv", "_cVgop.csv")
    out = a.out or (goc.replace(".csv", "_nhanh.csv") if a.nhanh else goc)
    chay(a.seeds, Path(out), a.nhanh, a.w_A, a.rui_ro, a.c_V_gop)

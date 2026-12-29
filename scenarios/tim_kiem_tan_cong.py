from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import time
import warnings
import zlib
from pathlib import Path

import numpy as np

from scenarios.nen_chuan import NEN_BSC, dat_nen, them_co_nen
from agents import evasion
from scenarios.batch import BIEN_THE, FILE_TO_HOP, cau_hinh, cau_hinh_bien_the
from scenarios.ghi_csv import cat_dong_cut, doc_dong_du
from scenarios.quet_gd2 import (BIEN_PHAP, BIEN_PHAP_PHAT, BIEN_PHAP_TDSC, CO_THEM, COT_ARB_TRUOC, COT_C_V_GOP, LOAI_VICTIM,
                                doc_co_tuong, dong_ket_qua, kiem_co_them, kiem_noi_tiep, loi_nhuan_dia_chi, ti_so_kich_ban)
from scenarios.run import run_frame

THU_MUC = Path("ket_qua/gd2/tim_kiem")
BANG_TK = {**{k: BIEN_PHAP[k] for k in ("khong", "cap50", "cap05", "dyncap", "delay168", "warn15", "warn40")},
           "phat168": BIEN_PHAP_PHAT["phat168"]}
BANG_TK_MOI = {**BANG_TK, **{k: BIEN_PHAP_TDSC[k] for k in ("pwr", "pwrd")}}
M_MIN, M_MAX = 0.25, 4.0
T0_MIN, T0_MAX = 96, 216
TL_MIN, TL_MAX = 0.2, 1.0
DUMP = (1, 2, 4, 8)
LAT = (1, 2, 5, 10)
THETA_GOC = {"m": 1.0, "t_0": 168, "ty_le_48": 0.6, "dump_steps": 2, "so_lat_rut": 1}
TEN_THETA = list(THETA_GOC)
KHONG_GIAN = ("cu", "ngan", "dai")
M_MIN_MOI, M_MAX_MOI = 0.05, 4.0
TUOI = (0, 24, 48, 72, 120, 168, 192, 240, 336)
RONG = (1, 2, 3, 5, 10, 20)
BAC = (0, 1, 2, 3, 4, 6, 8)
BUOC = (12, 24, 48)
DEM = (0, 1, 2, 3, 6)
THETA_GOC_KG = {"cu": THETA_GOC, "ngan": {**THETA_GOC, "tuoi": 0, "w": 1}}
THETA_GOC_KG["dai"] = {**THETA_GOC_KG["ngan"], "bac_thang": 0, "buoc": 24, "rua": 0, "dem": 0}
TEN_KG = {k: list(v) for k, v in THETA_GOC_KG.items()}
THAM_SO_NE = ("tuoi", "w", "bac_thang", "buoc", "rua", "dem")
STEPS_MAX = 2160
CHUAN_BI_NGAN = 720
SO_LAN_RUT_LAI = 1000
SEED_HL = list(range(10))
SEED_KIEM = list(range(10, 20))
SEED_TIM = 20261111
PHAN_NGAU_NHIEN = 0.6
TOL = 1e-6
KHOA_TS = ["scenario_id", "bp", "victim_type"]
KHOA_KIEM = ["scenario_id", "bp", "victim_type", "kieu", "seed"]


def vu_tham_so(vu: dict, theta: dict) -> dict:
    a = float(theta["ty_le_48"])
    lich = [[48, a]] + ([[72, 1.0 - a]] if 1.0 - a > 1e-9 else [])
    t0 = int(theta["t_0"])
    return dict(vu, _m_LA=float(theta["m"]), wall_schedule=lich, t_0=t0, steps=t0 + 72,
                dump_steps=int(theta["dump_steps"]), so_lat_rut=int(theta["so_lat_rut"]))


def theta_goc(khong_gian: str, m: float | None = None) -> dict:
    """θ gốc của không gian ("cu" đọc THETA_GOC lúc gọi); m thay cỡ tường gốc."""
    th = dict(THETA_GOC if khong_gian == "cu" else THETA_GOC_KG[khong_gian])
    return th if m is None else dict(th, m=float(m))


def ne_ghep(theta: dict) -> dict:
    """Tham số cho agents.evasion.cau_hinh_ne_ghep lấy từ θ; rỗng với không gian "cu"."""
    return {k: bool(theta[k]) if k == "rua" else int(theta[k]) for k in THAM_SO_NE if k in theta}


def cau_hinh_luot(vu: dict, bp: str, victim: str, theta: dict) -> dict:
    """Cấu hình một lượt. θ có "tuoi" là θ của không gian "ngan"/"dai": nền già 720 giờ và dựng tường qua
    cau_hinh_ne_ghep. vu["_bien_the"] (nếu có) chọn nền, không thì theo MP_BIEN_THE."""
    v = vu_tham_so(vu, theta)
    cfg = cau_hinh_bien_the(v, v["_bien_the"]) if v.get("_bien_the") else cau_hinh(v)
    cfg["L_A"] = cfg["L_A"] * float(v["_m_LA"])
    bp_cfg = dict(BANG_TK_MOI[bp] or {})
    bp_cfg.pop("_cfg", None)
    cfg.update(defense=bp_cfg if bp_cfg.get("name") else None, victim_type=victim, attacker_farm_share=0.0)
    moi = "tuoi" in theta
    if moi:
        cfg["bg_tuoi_dau"] = 720
    if "_he_so_c_V" in vu:
        cfg[COT_C_V_GOP] = vu["_he_so_c_V"]
    if vu.get("_arb_truoc"):
        cfg[COT_ARB_TRUOC] = True
    cfg.update({co: True for co in vu.get("_them_co", ())})
    if moi:
        cfg = evasion.cau_hinh_ne_ghep(cfg, **ne_ghep(theta))
    return cfg


def loi_tang_them(vu: dict, bp: str, victim: str, theta: dict, seed: int, ghi: dict | None = None) -> float:
    """Δ gộp của một lượt; vu["_tru_chi_phi"] thì trừ chi phí né. ghi nhận chuan_bi (giờ) lớn nhất qua các seed."""
    df = run_frame(cau_hinh_luot(vu, bp, victim, theta), seed)
    r = loi_nhuan_dia_chi(df)
    x = r["dc_excess"] + r["dc_farm_pnl"]
    m = df.attrs["meta"]
    if ghi is not None:
        ghi["chuan_bi"] = max(ghi.get("chuan_bi", 0), m["attacker_chuan_bi"] or 0)
    if vu.get("_tru_chi_phi"):
        x -= m.get("attacker_chi_phi_ne", 0.0) + m.get("attacker_chi_phi_von_them", 0.0)
    return x


def muc_tieu(vu: dict, bp: str, victim: str, theta: dict, seeds=SEED_HL, ghi: dict | None = None) -> float:
    them = () if ghi is None else (ghi,)
    x = np.array([loi_tang_them(vu, bp, victim, theta, s, *them) for s in seeds], dtype=float)
    return float(np.nanmedian(x)) if np.isfinite(x).any() else -math.inf


def hop_le(vu: dict, bp: str, victim: str, theta: dict) -> bool:
    """Cấu hình dựng ra không quá STEPS_MAX giờ."""
    return cau_hinh_luot(vu, bp, victim, theta)["steps"] <= STEPS_MAX


def _rng(vu_id: str, bp: str, victim: str, seed: int = SEED_TIM) -> np.random.Generator:
    ma = [seed] + [zlib.crc32(s.encode("utf-8")) for s in (vu_id, bp, victim)]
    return np.random.default_rng(np.random.SeedSequence(ma))


def _chuan_hoa(th: dict) -> dict:
    """Không staircase thì buoc = 24 và dem = 0."""
    if th.get("bac_thang") == 0:
        th.update(buoc=24, dem=0)
    return th


def mau_ngau_nhien(rng: np.random.Generator, khong_gian: str = "cu") -> dict:
    lo, hi = (M_MIN, M_MAX) if khong_gian == "cu" else (M_MIN_MOI, M_MAX_MOI)
    th = {"m": float(math.exp(rng.uniform(math.log(lo), math.log(hi)))),
          "t_0": int(rng.integers(T0_MIN, T0_MAX + 1)),
          "ty_le_48": float(rng.uniform(TL_MIN, TL_MAX)),
          "dump_steps": int(rng.choice(DUMP)), "so_lat_rut": int(rng.choice(LAT))}
    if khong_gian != "cu":
        th.update(tuoi=int(rng.choice(TUOI)), w=int(rng.choice(RONG)))
    if khong_gian == "dai":
        th.update(bac_thang=int(rng.choice(BAC)), buoc=int(rng.choice(BUOC)), rua=int(rng.integers(2)),
                  dem=int(rng.choice(DEM)))
    return _chuan_hoa(th)


def _buoc_roi_rac(rng, ds: tuple, x: int, p: float) -> int:
    i = ds.index(x)
    if rng.random() < p:
        i = int(np.clip(i + rng.choice((-1, 1)), 0, len(ds) - 1))
    return int(ds[i])


def mau_lan_can(rng: np.random.Generator, tot: dict, ty: float, khong_gian: str = "cu") -> dict:
    lo, hi = (M_MIN, M_MAX) if khong_gian == "cu" else (M_MIN_MOI, M_MAX_MOI)
    lm = math.log(tot["m"]) + rng.normal(0.0, 0.35 * ty)
    p = 0.3 * ty + 0.1
    th = {"m": float(math.exp(np.clip(lm, math.log(lo), math.log(hi)))),
          "t_0": int(np.clip(round(tot["t_0"] + rng.normal(0.0, 15.0 * ty)), T0_MIN, T0_MAX)),
          "ty_le_48": float(np.clip(tot["ty_le_48"] + rng.normal(0.0, 0.12 * ty), TL_MIN, TL_MAX)),
          "dump_steps": _buoc_roi_rac(rng, DUMP, tot["dump_steps"], p),
          "so_lat_rut": _buoc_roi_rac(rng, LAT, tot["so_lat_rut"], p)}
    if khong_gian != "cu":
        th.update(tuoi=_buoc_roi_rac(rng, TUOI, tot["tuoi"], p), w=_buoc_roi_rac(rng, RONG, tot["w"], p))
    if khong_gian == "dai":
        th.update(bac_thang=_buoc_roi_rac(rng, BAC, tot["bac_thang"], p),
                  buoc=_buoc_roi_rac(rng, BUOC, tot["buoc"], p))
        th["rua"] = 1 - tot["rua"] if rng.random() < p else tot["rua"]
        th["dem"] = _buoc_roi_rac(rng, DEM, tot["dem"], p)
    return _chuan_hoa(th)


def tim_kiem(vu: dict, bp: str, victim: str, n_thu: int, seeds=SEED_HL, seed_tim: int = SEED_TIM,
             khong_gian: str = "cu") -> dict:
    """Tìm ngẫu nhiên rồi lân cận. Ở "ngan"/"dai" cấu hình quá STEPS_MAX giờ bị rút lại, không tính vào n_thu. Ở "dai"
    trả thêm "ngan30": θ tốt nhất trong các θ đã thử có chuan_bi < 720 giờ."""
    rng = _rng(vu["id"], bp, victim, seed_tim)
    n_nn = max(int(round(PHAN_NGAU_NHIEN * (n_thu - 1))), 0)
    da_thu: dict[tuple, float] = {}
    goc = theta_goc(khong_gian, vu.get("_m_goc"))
    tot, obj_tot = dict(goc), -math.inf
    sub, obj_sub = dict(goc), -math.inf
    obj_goc = math.nan
    for i in range(n_thu):
        for _ in range(SO_LAN_RUT_LAI):
            if i == 0:
                th = dict(goc)
            elif i <= n_nn:
                th = mau_ngau_nhien(rng, khong_gian)
            else:
                ty = 1.0 - 0.7 * (i - n_nn - 1) / max(n_thu - n_nn - 1, 1)
                th = mau_lan_can(rng, tot, ty, khong_gian)
            if khong_gian == "cu" or hop_le(vu, bp, victim, th):
                break
        else:
            raise RuntimeError(f"rút {SO_LAN_RUT_LAI} lần vẫn không được cấu hình <= {STEPS_MAX} giờ")
        ma = tuple(round(x, 6) if isinstance(x, float) else x for x in (th[k] for k in TEN_KG[khong_gian]))
        if ma in da_thu:
            continue
        ghi: dict = {}
        o = muc_tieu(vu, bp, victim, th, seeds, *((ghi,) if khong_gian == "dai" else ()))
        da_thu[ma] = o
        if i == 0:
            obj_goc = o
        if o > obj_tot + TOL or (i == 0 and o > obj_tot):
            tot, obj_tot = th, o
        if khong_gian == "dai" and ghi["chuan_bi"] < CHUAN_BI_NGAN and (
                o > obj_sub + TOL or (i == 0 and o > obj_sub)):
            sub, obj_sub = th, o
    kq = {"obj_goc": obj_goc, "n_danh_gia": len(da_thu)}
    if khong_gian == "dai":
        if obj_sub > obj_tot:
            tot, obj_tot = sub, obj_sub
        kq.update(ngan30=sub, obj_ngan30=obj_sub)
    return {**tot, "obj_tot": obj_tot, **kq}


def _doc_dong(p: Path) -> csv.DictReader:
    return csv.DictReader(io.StringIO(doc_dong_du(p), newline=""))


def _doc_khoa(p: Path, khoa: list[str]) -> set[tuple]:
    return {tuple(r[k] for k in khoa) for r in _doc_dong(p)}


def _doc_cot(p: Path) -> list | None:
    return _doc_dong(p).fieldnames


def _doc_theta(p: Path, khong_gian: str = "cu") -> dict[tuple, dict]:
    def lay(r: dict, dau: str = "") -> dict:
        return {k: float(r[dau + k]) if k in ("m", "ty_le_48") else int(r[dau + k]) for k in TEN_KG[khong_gian]}
    return {tuple(r[k] for k in KHOA_TS): {**lay(r), **({"ngan30": lay(r, "n30_")} if khong_gian == "dai" else {})}
            for r in _doc_dong(p)}


def cac_kieu(khong_gian: str) -> tuple[str, ...]:
    return ("goc", "tim", "tim_ngan30") if khong_gian == "dai" else ("goc", "tim")


def lam_viec(vu: dict, bp: str, victim: str, n_thu: int, seed_hl, seed_kiem, theta_co: dict | None,
             kiem_xong: set, c_V_gop: bool = False, arb_truoc: bool = False, khong_gian: str = "cu",
             bien_the: str | None = None, tru_chi_phi: bool = False, them_co: tuple[str, ...] = ()) -> dict:
    warnings.filterwarnings("ignore")
    t0 = time.time()
    moi = khong_gian != "cu"
    bang = BANG_TK_MOI if moi else BANG_TK
    ten = TEN_KG[khong_gian]
    cfg_them = {**({"bg_tuoi_dau": 720} if moi else {}), **({COT_ARB_TRUOC: True} if arb_truoc else {}), **{co: True for co in them_co}}
    cot_them = {**({COT_ARB_TRUOC: 1} if arb_truoc else {}), **{co: 1 for co in them_co}}
    bt_them = {"bien_the": bien_the} if bien_the else {}
    vu = dict(vu, **({"_arb_truoc": True} if arb_truoc else {}), **({"_bien_the": bien_the} if bien_the else {}),
              **({"_tru_chi_phi": True} if tru_chi_phi else {}), **({"_them_co": them_co} if them_co else {}))
    if c_V_gop:
        h = 1.0 if victim == "omniscient" else ti_so_kich_ban(vu, cfg_them=cfg_them, **bt_them)
        vu = dict(vu, _he_so_c_V=h)
        cfg_them, cot_them = {**cfg_them, COT_C_V_GOP: h}, {**cot_them, COT_C_V_GOP: h}
    ts = None
    if theta_co is None:
        kq = tim_kiem(vu, bp, victim, n_thu, seed_hl, **({"khong_gian": khong_gian} if moi else {}))
        theta = {k: kq[k] for k in ten}
        them = {}
        if khong_gian == "dai":
            theta["ngan30"] = kq["ngan30"]
            them = {"obj_ngan30": kq["obj_ngan30"], **{f"n30_{k}": kq["ngan30"][k] for k in ten}}
        ts = {"scenario_id": vu["id"], "bp": bp, "victim_type": victim, **{k: kq[k] for k in ten},
              "obj_tot": kq["obj_tot"], "obj_goc": kq["obj_goc"], "n_thu": n_thu, "n_danh_gia": kq["n_danh_gia"],
              "seed_hl": " ".join(map(str, seed_hl)), "giay": round(time.time() - t0, 1), **cot_them, **them}
    else:
        theta = theta_co
    chon = {"goc": theta_goc(khong_gian, vu.get("_m_goc")), "tim": theta, "tim_ngan30": theta.get("ngan30")}
    dong = []
    for kieu in cac_kieu(khong_gian):
        th = chon[kieu]
        for sd in seed_kiem:
            if (vu["id"], bp, victim, kieu, str(sd)) in kiem_xong:
                continue
            r = dong_ket_qua(vu_tham_so(vu, th), bp, victim, sd, bang=bang, **bt_them,
                             cfg_them={**cfg_them, "_ne_ghep": ne_ghep(th)}, cot_them=dict(cot_them))
            r = {"kieu": kieu, **{f"th_{k}": th[k] for k in ten}, **r}
            r["loi_tang_them"] = r["dc_excess"] + r["dc_farm_pnl"]
            dong.append(r)
    return {"ts": ts, "kiem": dong}


class _GhiCSV:

    def __init__(self, p: Path):
        self.p, self.f, self.w = p, None, None
        self.cot = _doc_cot(p)

    def ghi(self, r: dict) -> None:
        if self.f is None:
            cat_dong_cut(self.p)
            self.f = self.p.open("a", encoding="utf-8", newline="")
            self.cot = self.cot or list(r)
            self.w = csv.DictWriter(self.f, fieldnames=self.cot, extrasaction="ignore")
            if self.f.tell() == 0:
                self.w.writeheader()
        self.w.writerow(r)
        self.f.flush()

    def dong(self) -> None:
        if self.f is not None:
            self.f.close()


def _goi(args):
    return lam_viec(*args)


def duoi_file(khong_gian: str, bien_the: str | None, tru_chi_phi: bool, c_V_gop: bool, arb_truoc: bool,
              tu_chon: bool = False, them_co: tuple[str, ...] = ()) -> str:
    return (("" if khong_gian == "cu" else f"_{khong_gian}") + (f"_{bien_the}" if bien_the else "")
            + ("_rong" if tru_chi_phi else "") + ("_tuchon" if tu_chon else "") + ("_cVgop" if c_V_gop else "")
            + ("_at" if arb_truoc else "") + "".join(d for co, d in CO_THEM.items() if co in them_co))


def kiem_ten(khong_gian: str, bien_the: str | None, bp_chon=None, victim_chon=None) -> None:
    """ValueError nếu không gian, nền, biện pháp hoặc loại nạn nhân không dùng được."""
    if khong_gian not in KHONG_GIAN:
        raise ValueError(f"khong_gian lạ: {khong_gian}")
    if bien_the is not None and bien_the not in BIEN_THE:
        raise ValueError(f"bien_the lạ: {bien_the}; có {list(BIEN_THE)}")
    if khong_gian != "cu" and (bien_the is None or not bien_the.startswith("f001")):
        raise ValueError(f"khong_gian {khong_gian} bắt buộc đặt bien_the thuộc họ f001 (đang là {bien_the})")
    bang = BANG_TK if khong_gian == "cu" else BANG_TK_MOI
    la = [b for b in bp_chon or [] if b not in bang]
    if la:
        goi_y = "; pwr, pwrd cần --khong_gian ngan (hoặc dai)" if set(la) & set(BANG_TK_MOI) else ""
        raise ValueError(f"biện pháp lạ: {', '.join(la)}; có {list(bang)}{goi_y}")
    la = [v for v in victim_chon or [] if v not in LOAI_VICTIM]
    if la:
        raise ValueError(f"loại nạn nhân lạ: {', '.join(la)}; có {LOAI_VICTIM}")


def chay(n_thu: int = 200, thu_muc: Path = THU_MUC, hau_to: str = "", vu_chon=None, bp_chon=None,
         victim_chon=None, seed_hl=SEED_HL, seed_kiem=SEED_KIEM, tien_trinh: int = 1, ds_vu: list | None = None,
         c_V_gop: bool = False, arb_truoc: bool = False, khong_gian: str = "cu", bien_the: str | None = None,
         tru_chi_phi: bool = False, co_tuong: dict[tuple[str, str], float] | None = None,
         them_co: tuple[str, ...] = ()) -> None:
    """co_tuong: (kịch bản, nạn nhân) → cỡ tường m của θ gốc (quet_gd2.doc_co_tuong); không có thì m = 1."""
    warnings.filterwarnings("ignore")
    kiem_ten(khong_gian, bien_the, bp_chon, victim_chon)
    if co_tuong is not None and khong_gian == "cu":
        raise ValueError("co_tuong chỉ dùng với khong_gian ngan hoặc dai")
    thu_muc.mkdir(parents=True, exist_ok=True)
    p_ts, p_kiem = thu_muc / f"tham_so{hau_to}.csv", thu_muc / f"kiem{hau_to}.csv"
    for p in (p_ts, p_kiem):
        kiem_noi_tiep(p, _doc_cot(p), c_V_gop, arb_truoc)
        kiem_co_them(p, _doc_cot(p), them_co)
    hl = " ".join(map(str, seed_hl))
    cu = {x[0] for x in _doc_khoa(p_ts, ["seed_hl"])} - {hl}
    if cu:
        raise ValueError(f"{p_ts} tìm với seed_hl = {sorted(cu)}, khác seed_hl đang chạy ({hl}); dùng --hau_to khác.")
    cu = {x[0] for x in _doc_khoa(p_ts, ["n_thu"])} - {str(n_thu)}
    if cu:
        raise ValueError(f"{p_ts} tìm với n_thu = {sorted(cu)}, khác n_thu đang chạy ({n_thu}); dùng --hau_to khác.")
    ds = ds_vu if ds_vu is not None else json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))
    if vu_chon:
        la = [v for v in vu_chon if v not in {x["id"] for x in ds}]
        if la:
            print(f"Cảnh báo: không có vụ {', '.join(la)}")
        ds = [v for v in ds if v["id"] in vu_chon]
    bps = [b for b in (BANG_TK if khong_gian == "cu" else BANG_TK_MOI) if not bp_chon or b in bp_chon]
    vts = [v for v in LOAI_VICTIM if not victim_chon or v in victim_chon]
    if co_tuong is not None:
        thieu = [(v["id"], vt) for v in ds for vt in vts if (v["id"], vt) not in co_tuong]
        if thieu:
            raise ValueError(f"file cỡ tường thiếu {len(thieu)} cặp (kịch bản, nạn nhân): {thieu[:6]}")
        lech = [r["scenario_id"] for r in _doc_dong(p_kiem) if r["kieu"] == "goc"
                and float(r["th_m"]) != co_tuong.get((r["scenario_id"], r["victim_type"]))]
        if lech:
            raise ValueError(f"{p_kiem} đo θ gốc với cỡ tường khác file đang đưa ({lech[:4]}); dùng --hau_to khác.")
    theta_co, kiem_xong = _doc_theta(p_ts, khong_gian), _doc_khoa(p_kiem, KHOA_KIEM)
    viec = []
    for vu in ds:
        for bp in bps:
            for vt in vts:
                th = theta_co.get((vu["id"], bp, vt))
                con = [(k, s) for k in cac_kieu(khong_gian) for s in seed_kiem
                       if (vu["id"], bp, vt, k, str(s)) not in kiem_xong]
                if th is None or con:
                    xong = {x for x in kiem_xong if x[:3] == (vu["id"], bp, vt)}
                    vu_vt = vu if co_tuong is None else dict(vu, _m_goc=co_tuong[vu["id"], vt])
                    viec.append((vu_vt, bp, vt, n_thu, list(seed_hl), list(seed_kiem), th, xong, c_V_gop, arb_truoc,
                                 khong_gian, bien_the, tru_chi_phi, them_co))
    print(f"[tim_kiem] {len(viec)} việc (vụ × biện pháp × nạn nhân) còn thiếu, n_thu = {n_thu}, "
          f"{tien_trinh} tiến trình → {p_ts}, {p_kiem}")
    g_ts, g_kiem = _GhiCSV(p_ts), _GhiCSV(p_kiem)
    t0 = time.time()

    def nhan(i, kq):
        if kq["ts"] is not None:
            g_ts.ghi(kq["ts"])
        for r in kq["kiem"]:
            g_kiem.ghi(r)
        da = time.time() - t0
        print(f"{i + 1}/{len(viec)} · {da:.0f}s · còn ≈ {da / (i + 1) * (len(viec) - i - 1) / 60:.1f} phút", flush=True)

    try:
        if tien_trinh > 1 and len(viec) > 1:
            from multiprocessing import get_context
            with get_context("spawn").Pool(tien_trinh) as pool:
                for i, kq in enumerate(pool.imap_unordered(_goi, viec)):
                    nhan(i, kq)
        else:
            for i, v in enumerate(viec):
                nhan(i, lam_viec(*v))
    finally:
        g_ts.dong()
        g_kiem.dong()
    print(f"Xong → {thu_muc}")


def _pct(a: np.ndarray, b: np.ndarray) -> float:
    ok = np.isfinite(a) & np.isfinite(b)
    if not ok.any() or np.mean(b[ok]) == 0:
        return math.nan
    return float(100 * (np.mean(a[ok]) - np.mean(b[ok])) / abs(np.mean(b[ok])))


def _cung_nhom(p: Path, khong_gian: str, bien_the: str | None, tru_chi_phi: bool, tu_chon: bool = False) -> bool:
    """Tên file thuộc đúng không gian, nền và mục tiêu đang tóm tắt."""
    loi = _tach_co(p.stem)[0].removesuffix("_at").removesuffix("_cVgop")
    nen = "|".join(sorted(map(re.escape, BIEN_THE), key=len, reverse=True))
    duoi = re.search(rf"(?:_(?:ngan|dai))?(?:_(?:{nen}))?(?:_rong)?(?:_tuchon)?$", loi).group(0)
    return duoi == duoi_file(khong_gian, bien_the, tru_chi_phi, False, False, tu_chon)


def _tach_co(ten: str) -> tuple[str, tuple[str, ...]]:
    """Tách đuôi của CO_THEM khỏi tên file: (tên còn lại, các cờ đã bật)."""
    co = []
    for c, d in reversed(CO_THEM.items()):
        if ten.endswith(d):
            ten, co = ten.removesuffix(d), [c, *co]
    return ten, tuple(co)


def tom_tat(thu_muc: Path = THU_MUC, nhanh: bool = False, c_V_gop: bool = False, arb_truoc: bool = False,
            khong_gian: str = "cu", bien_the: str | None = None, tru_chi_phi: bool = False, tu_chon: bool = False,
            them_co: tuple[str, ...] = ()):
    import pandas as pd

    ten_theta = TEN_KG[khong_gian]

    def doc(ten):
        ds = [p for p in sorted(thu_muc.glob(f"{ten}*.csv")) if ("_nhanh" in p.name) == nhanh
              and ("_cVgop" in p.name) == c_V_gop and _tach_co(p.stem)[0].endswith("_at") == arb_truoc and _tach_co(p.stem)[1] == tuple(them_co)
              and _cung_nhom(p, khong_gian, bien_the, tru_chi_phi, tu_chon)]
        return pd.concat([pd.read_csv(p) for p in ds], ignore_index=True)
    kiem, ts = doc("kiem"), doc("tham_so")
    kiem = kiem.drop_duplicates(KHOA_KIEM)
    ts = ts.drop_duplicates(KHOA_TS)
    kiem["loi_tang_them"] = kiem["dc_excess"] + kiem["dc_farm_pnl"]
    k = ["scenario_id", "victim_type", "kieu", "seed"]
    goc = kiem[kiem.bp == "khong"][k + ["loi_tang_them"]].rename(columns={"loi_tang_them": "loi_khong"})
    if khong_gian == "dai":
        goc = goc[goc.kieu != "tim_ngan30"]
        goc = pd.concat([goc, goc[goc.kieu == "tim"].assign(kieu="tim_ngan30")], ignore_index=True)
    d = kiem.merge(goc, on=k, how="inner")
    out = []
    for (bp, vt), g in d.groupby(["bp", "victim_type"], sort=False):
        a, b = g[g.kieu == "goc"], g[g.kieu == "tim"]
        ab = a.merge(b[["scenario_id", "seed", "loi_tang_them"]], on=["scenario_id", "seed"], suffixes=("", "_tim"))
        t = ts[(ts.bp == bp) & (ts.victim_type == vt)]
        out.append({"bp": bp, "victim_type": vt, "n_cap": len(ab),
                    "goc_%": _pct(a.loi_tang_them.to_numpy(float), a.loi_khong.to_numpy(float)),
                    "tim_%": _pct(b.loi_tang_them.to_numpy(float), b.loi_khong.to_numpy(float)),
                    "goc_tv": a.loi_tang_them.median(), "tim_tv": b.loi_tang_them.median(),
                    "tim_tru_goc_tv": (ab.loi_tang_them_tim - ab.loi_tang_them).median(),
                    "ty_le_tim_thang": float((ab.loi_tang_them_tim > ab.loi_tang_them + 1e-9).mean()) if len(ab) else math.nan,
                    "hl_tot_tru_goc_tv": (t.obj_tot - t.obj_goc).median(),
                    **{f"{c}_tv": t[c].median() for c in ten_theta}})
        if khong_gian == "dai":
            c = g[g.kieu == "tim_ngan30"]
            out[-1].update({"ngan30_%": _pct(c.loi_tang_them.to_numpy(float), c.loi_khong.to_numpy(float)),
                            "ngan30_tv": c.loi_tang_them.median()})
    bang = pd.DataFrame(out)
    with pd.option_context("display.width", 200, "display.max_columns", 30, "display.float_format", "{:.3g}".format):
        print("Seed kiểm. goc_% / tim_% = % thay đổi lợi tăng thêm so với 'khong' (như bảng RQ2, tỷ số trung bình "
              "trên cặp cùng vụ + seed); *_tv = trung vị (token1); ty_le_tim_thang = phần cặp tìm > gốc cùng biện pháp;"
              " hl_tot_tru_goc_tv = cải thiện trên seed huấn luyện; m..so_lat_rut_tv = trung vị θ chọn; "
              "ngan30_% = θ tốt nhất có chuẩn bị < 720 giờ, cùng mẫu số với tim_%.")
        print(bang.to_string(index=False))
    return bang


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n_thu", type=int, default=200, help="số lượt thử θ mỗi (vụ, biện pháp, nạn nhân)")
    ap.add_argument("--vu", default=None, help="mã vụ, phân cách dấu phẩy (mặc định cả 30 vụ RQ1)")
    ap.add_argument("--bien_phap", default=None,
                    help=f"biện pháp, phân cách dấu phẩy, trong {list(BANG_TK)}; ngan/dai thêm pwr, pwrd")
    ap.add_argument("--victim", default=None, help="omniscient,adaptive")
    ap.add_argument("--tien_trinh", type=int, default=1, help="số tiến trình song song trong một lệnh")
    ap.add_argument("--hau_to", default="", help="hậu tố file khi chạy nhiều lệnh song song (vd _a)")
    ap.add_argument("--thu_muc", default=str(THU_MUC))
    ap.add_argument("--nhanh", action="store_true", help="2 vụ × {khong, cap05} × n_thu 20 × 3 seed HL + 3 seed kiểm")
    ap.add_argument("--tom_tat", action="store_true", help="chỉ in bảng tóm tắt từ các file đã có")
    ap.add_argument("--c_V_gop", action="store_true",
                    help="nhân c_V của nạn nhân thích nghi với tỉ số khối lượng gộp / khối lượng farmer của kịch bản; file ra thêm đuôi _cVgop")
    ap.add_argument("--arb_truoc", action="store_true",
                    help="cfg arb_truoc_nn: giá bể ra khỏi tick của giá ngoài thì arbitrageur kéo về trước khi nạn nhân nạp; file ra thêm đuôi _at")
    ap.add_argument("--farmer_hai_chieu", action="store_true", help="farmer trả phí cả lượt mua lẫn lượt bán lại; file ra thêm đuôi _2chieu")
    ap.add_argument("--gia_ngoai_luc_xa", action="store_true", help="arbitrageur kéo giá bể về giá ngoài ngay trước lệnh xả; file ra thêm đuôi _gx")
    ap.add_argument("--victim_chi_nap", action="store_true", help="nạn nhân chỉ nạp thêm, không rút bớt cho tới khi tường rút; file ra thêm đuôi _cn")
    ap.add_argument("--khong_gian", choices=KHONG_GIAN, default="cu",
                    help="ngan thêm tuoi, w; dai thêm bac_thang, buoc, rua, dem; file ra thêm đuôi _ngan/_dai")
    ap.add_argument("--bien_the", default=None,
                    help="nền (scenarios.batch.BIEN_THE); ngan/dai bắt buộc họ f001; file ra thêm đuôi _<bien_the>")
    ap.add_argument("--tru_chi_phi", action="store_true",
                    help="tìm theo Δ − (chi_phi_ne + chi_phi_c_K); file ra thêm đuôi _rong")
    ap.add_argument("--co_tuong", default=None,
                    help="với ngan/dai: CSV lưới quet_gd2 --F (có lượt không phòng thủ) đo cùng cờ; θ gốc dùng cỡ tường kẻ tấn công tự chọn khi chưa phòng thủ (seed 0–4) thay cho m = 1; file ra thêm đuôi _tuchon")
    ap.add_argument("--seed_hl", type=int, default=None, help="số seed huấn luyện 0..N−1 (mặc định 10)")
    ap.add_argument("--seed_kiem", type=int, default=None, help="số seed kiểm 10..10+N−1 (mặc định 10)")
    them_co_nen(ap, NEN_BSC)
    a = ap.parse_args(argv)
    dat_nen(ap, a, NEN_BSC, a.khong_gian != "cu")
    for ten, n in (("seed_hl", a.seed_hl), ("seed_kiem", a.seed_kiem)):
        if n is not None and not 1 <= n <= 10:
            ap.error(f"--{ten} phải trong 1..10, đang là {n}")
    tach = (lambda s: [x.strip() for x in s.split(",") if x.strip()] if s else None)
    tm = Path(a.thu_muc)
    try:
        kiem_ten(a.khong_gian, a.bien_the, tach(a.bien_phap), tach(a.victim))
    except ValueError as e:
        ap.error(str(e))
    if a.co_tuong and a.khong_gian == "cu":
        ap.error("--co_tuong chỉ dùng với --khong_gian ngan hoặc dai")
    them_co = tuple(co for co in CO_THEM if getattr(a, co, False))
    a.hau_to += duoi_file(a.khong_gian, a.bien_the, a.tru_chi_phi, a.c_V_gop, a.arb_truoc, bool(a.co_tuong), them_co)
    them = {**({"khong_gian": a.khong_gian} if a.khong_gian != "cu" else {}),
            **({"bien_the": a.bien_the} if a.bien_the else {}),
            **({"tru_chi_phi": True} if a.tru_chi_phi else {}), **({"them_co": them_co} if them_co else {})}
    hl = SEED_HL[:a.seed_hl or (3 if a.nhanh else 10)]
    kiem = SEED_KIEM[:a.seed_kiem or (3 if a.nhanh else 10)]
    if a.tom_tat:
        tom_tat(tm, a.nhanh, a.c_V_gop, a.arb_truoc, **them, **({"tu_chon": True} if a.co_tuong else {}))
        return
    if a.co_tuong:
        them["co_tuong"] = doc_co_tuong(a.co_tuong, a.bien_the, a.c_V_gop, a.arb_truoc, *([them_co] if them_co else []))
    if a.nhanh:
        ds = json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))[:2]
        chay(a.n_thu if a.n_thu != 200 else 20, tm, "_nhanh" + a.hau_to, [v["id"] for v in ds],
             tach(a.bien_phap) or ["khong", "cap05"], tach(a.victim), hl, kiem, a.tien_trinh, c_V_gop=a.c_V_gop,
             arb_truoc=a.arb_truoc, **them)
    else:
        chay(a.n_thu, tm, a.hau_to, tach(a.vu), tach(a.bien_phap), tach(a.victim), hl, kiem, a.tien_trinh,
             c_V_gop=a.c_V_gop, arb_truoc=a.arb_truoc, **them)


if __name__ == "__main__":
    main()

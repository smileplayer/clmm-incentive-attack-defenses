from __future__ import annotations

import argparse
import csv
import io
import json
import math
import time
import warnings
from pathlib import Path

from agents.tu_quay import CHU as CHU_TU_QUAY
from scenarios.nen_chuan import NEN_BSC, dat_nen, them_co_nen
from scenarios.batch import FILE_TO_HOP, MUC, cau_hinh, cau_hinh_bien_the, to_hop_rq1
from scenarios.ghi_csv import cat_dong_cut, doc_dong_du
from scenarios.hieu_chinh import LV_chia_LA, do_sap
from scenarios.run import run_frame

NAN = float("nan")
DYNCAP = {"name": "dyncap", "ty_le": 0.25, "m": 3.0, "N": 24, "H": 24}
BIEN_PHAP = {
    "khong": None,
    **{f"cap{round(r * 100):02d}": {"name": "cap", "ty_le": r} for r in (0.90, 0.75, 0.60, 0.50, 0.25, 0.15, 0.10, 0.05)},
    "delay24": {"name": "delay", "D": 24, "don_vi": "token0", "chiet_khau": 0.995},
    "delay72": {"name": "delay", "D": 72, "don_vi": "token0", "chiet_khau": 0.995},
    "delay168": {"name": "delay", "D": 168, "don_vi": "token0", "chiet_khau": 0.995},
    "warn15": {"name": "warn", "he_so": 1.5},
    "warn20": {"name": "warn", "he_so": 2.0},
    "warn40": {"name": "warn", "he_so": 4.0},
    "dyncap": DYNCAP,
}
BIEN_PHAP_FARM = {
    **{k: BIEN_PHAP[k] for k in ("khong", "delay24", "delay72", "delay168")},
    **{f"claw{D}": dict(BIEN_PHAP[f"delay{D}"], clawback=0.10) for D in (24, 72, 168)},
}
BIEN_PHAP_KNHO = {
    **{k: BIEN_PHAP[k] for k in ("khong", "cap50", "cap25", "cap10", "delay72")},
    "claw72": BIEN_PHAP_FARM["claw72"],
    **{k: BIEN_PHAP[k] for k in ("warn15", "warn20", "warn40", "dyncap")},
}
BIEN_PHAP_LUOI = {k: BIEN_PHAP[k] for k in ("khong", "cap50")}
BIEN_PHAP_TDSC = {
    **{k: BIEN_PHAP[k] for k in ("khong", "cap50", "cap05", "delay168", "warn40", "dyncap")},
    "pen168": {"name": "phat", "cua_so": 168},
    "pwr": {"name": "pwr", "H": 168, "w_min": 10, "delta": 1.0},
    "pwrd": {"name": "pwrd", "H": 168, "w_min": 10, "delta": 1.0},
    "pwrd1d": {"name": "pwrd", "H": 168, "w_min": 10, "delta": 1.0, "han_co": 24},
}
TAT_THUONG = {"tat_thuong": {"name": "cap", "ty_le": 0.0}}
MOC_GOI_TEN = {**TAT_THUONG, "tat_w40": {**TAT_THUONG["tat_thuong"], "canh_bao": 4.0}, "tat_w15": {**TAT_THUONG["tat_thuong"], "canh_bao": 1.5},
               "pwrd15": dict(BIEN_PHAP_TDSC["pwrd"], he_so=1.5)}
BIEN_PHAP_CO_HEP = {**{f"pwrc{W}": dict(BIEN_PHAP_TDSC["pwr"], co_hep={"W": W, "theta": 0.75, "he_so": 4.0}) for W in (10, 30, 100, 300)},
                    "pwr_luon": dict(BIEN_PHAP_TDSC["pwr"], canh_bao=4.0)}
HE_SO_PWRD = (1.5, 2.0, 10.0)
H_DAI = (336, 504)
BIEN_PHAP_TDSC_H = {f"{b}{H}": dict(BIEN_PHAP_TDSC[b], H=H) for b in ("pwr", "pwrd") for H in H_DAI}
BIEN_PHAP_F_PWR = {k: BIEN_PHAP_TDSC[k] for k in ("khong", "pwr", "pwrd", "pwrd1d", "pen168")}
M_LA_F_PWR = [0.05, 0.1, 0.15, 0.25, 0.5, 1.0]


BIEN_PHAP_NE = {
    "khong": None,
    **{k: v for b in ("pwr", "pwrd") for k, v in (
        (b, BIEN_PHAP_TDSC[b]), (f"{b}24", dict(BIEN_PHAP_TDSC[b], H=24)), (f"{b}72", dict(BIEN_PHAP_TDSC[b], H=72)),
        (f"{b}_w3", dict(BIEN_PHAP_TDSC[b], w_min=3)))},
    "pwrd_nodom": dict(BIEN_PHAP_TDSC["pwrd"], D=math.inf),
}
KIEU_NE = {
    "khong_ne": None,
    **{f"tuoi{H}": {"kieu": "tuoi", "H": H} for H in (24, 72, 168)},
    **{f"rong{w}": {"kieu": "rong", "w": w} for w in (3, 10)},
    "chia20": {"kieu": "chia", "n": 20},
    "nhieu5": {"kieu": "nhieu", "n": 5},
    **{f"bac{tuan}": {"kieu": "bac_thang", "tuan": tuan} for tuan in (2, 4, 8)},
    "bac4_rua": {"kieu": "bac_thang", "tuan": 4, "rua": True},
    "bac4_rua_dem": {"kieu": "bac_thang", "tuan": 4, "rua": True, "dem": True},
    "bac4_rua_dem3": {"kieu": "bac_thang", "tuan": 4, "rua": True, "dem": 3},
    "bui200": {"kieu": "bui", "n": 200},
}
CAP_NE = [(ne, bp) for ne, ds in (
    ("khong_ne", tuple(BIEN_PHAP_NE)), ("tuoi24", ("pwr24", "pwrd24")), ("tuoi72", ("pwr72", "pwrd72")),
    ("tuoi168", ("pwr", "pwrd")), ("rong3", ("pwr_w3", "pwrd_w3")), ("rong10", ("pwr", "pwrd")), ("chia20", ("pwr",)),
    ("nhieu5", ("pwr",)), *((b, ("pwr", "pwrd", "pwrd_nodom")) for b in ("bac2", "bac4", "bac8", "bac4_rua")),
    ("bac4_rua_dem", ("pwr", "pwrd")), ("bac4_rua_dem3", ("pwr", "pwrd")),
    ("bui200", ("pwr",))) for bp in ds]
SEED_CHON_TUONG = range(5)


def bien_phap_he_so(muc) -> dict:
    """PWR+D với hệ số cảnh báo khác 4 (bài TDSC dùng 4): tên pwrd<10·he_so>, vd 1,5 → pwrd15, 10 → pwrd100."""
    return {f"pwrd{round(h * 10)}": dict(BIEN_PHAP_TDSC["pwrd"], he_so=float(h)) for h in muc}


def file_tdsc_heso(bien_the: str) -> str:
    return f"ket_qua/gd2/tomtat_tdsc_heso_{bien_the}.csv"


BIEN_PHAP_TDSC_NN = {"khong": None, "cap50": BIEN_PHAP["cap50"], "warn40": BIEN_PHAP["warn40"],
                     "pwr": BIEN_PHAP_TDSC["pwr"], "pwrd": BIEN_PHAP_TDSC["pwrd"], **bien_phap_he_so([1.5])}
CFG_NN_THAT = {"n_victims": 10, "victim_vao_that": True, "victim_tran_lemma4": True}


def file_tdsc_nn(bien_the: str) -> str:
    return f"ket_qua/gd2/tomtat_tdsc_nn_{bien_the}.csv"


BIEN_PHAP_TDSC_CU = {"khong": None, "pwr": BIEN_PHAP_TDSC["pwr"], "pwrd": BIEN_PHAP_TDSC["pwrd"],
                     "pwrd_rua": BIEN_PHAP_TDSC["pwrd"]}
VU_TUONG_CU = ["VU_0x380a_26369", "VU_0x430d_58118", "VU_0x430d_59769", "VU_0x8a37_20556", "VU_0x9485_-53450",
               "VU_0x9485_-59718", "VU_0xa207_37261"]
BIEN_PHAP_PHAT = {
    "khong": None,
    "phat168": {"name": "phat", "cua_so": 168},
    "phat336": {"name": "phat", "cua_so": 336},
    "phat168_lat10": {"name": "phat", "cua_so": 168, "_cfg": {"so_lat_rut": 10}},
    "khong_giu168": {"name": None, "_cfg": {"giu": 168}},
    "phat168_giu168": {"name": "phat", "cua_so": 168, "_cfg": {"giu": 168}},
}
BIEN_THE_UOC = {"goc": {}, "H72": {"victim_H": 72}, "H168": {"victim_H": 168},
                "chi_mua": {"victim_uoc": "chi_mua"}, "bo_arb": {"victim_uoc": "bo_arb"}}
BIEN_PHAP_V = {
    (f"{bp}" if bt == "goc" else f"{bp}_{bt}"): dict(BIEN_PHAP[bp] or {"name": None}, **({"_cfg": cfg} if cfg else {}))
    for bt, cfg in BIEN_THE_UOC.items() for bp in ("khong", "cap50", "cap05", "warn40")
}
BIEN_PHAP_LUAT = {k: BIEN_PHAP[k] for k in ("khong", "cap50", "cap25", "cap05", "warn15", "warn20", "warn40",
                                            "dyncap", "delay168")}
LUAT = {"ewma72": ("adaptive", {"adaptive_rule": "ewma72"}),
        "bo_arb": ("adaptive", {"adaptive_rule": "bo_arb"}),
        "tron": ("tron", {"victim_mix": {"omniscient": 1, "adaptive": 1}})}
SIGMA_LUOI = [0.0025, 0.005, 0.01, 0.02, 0.04]
Q_LUOI = [6000, 12000, 24000, 48000, 96000]
FARM_SHARE = [0.0, 0.3, 0.6]
FARM_SHARE_KNHO = 0.3
K_NHO = [0.10, 0.25, 0.45]
M_LA = [0.25, 0.5, 1.0, 2.0, 4.0]
BIEN_PHAP_F = {k: BIEN_PHAP[k] for k in ("khong", "cap50", "cap05", "delay168", "warn15", "warn40", "dyncap")}
BIEN_PHAP_B7 = {"khong": None, "khong_giu168": {"name": None, "_cfg": {"giu": 168}},
                "khong_giu336": {"name": None, "_cfg": {"giu": 336}}, "pen168": {"name": "phat", "cua_so": 168}, "pen336": {"name": "phat", "cua_so": 336}}
KAPPA_B7 = [0.0, 0.005, 0.01]
STEPS_B7 = 480
BIEN_PHAP_MOI_GIO = {k: BIEN_PHAP[k] for k in ("khong", "cap50", "cap05", "warn15", "warn40", "dyncap")}
TAU_NN = None
KHOA_B7 = ["scenario_id", "bp", "victim_type", "bao_phat", "kappa", "seed"]
LOAI_VICTIM = ["omniscient", "adaptive"]
KHOA = ["scenario_id", "bp", "victim_type", "seed"]
KHOA_FARM = ["scenario_id", "farm_share", "bp", "victim_type", "seed"]
KHOA_F = ["scenario_id", "m_LA", "bp", "victim_type", "seed"]
KHOA_TDSC = ["scenario_id", "bp", "victim_type", "ke_tan_cong", "seed"]
KHOA_NE = ["scenario_id", "ne", "bp", "victim_type", "seed"]
TDSC_CHE_DO = ("tdsc", "tdsc_wid", "tdsc_cu", "tdsc_heso", "tdsc_nn", "tdsc_H", "tuong_cu")
COT_C_V_GOP = "he_so_c_V_thich_nghi"
COT_ARB_TRUOC = "arb_truoc_nn"
CO_THEM = {"farmer_hai_chieu": "_2chieu", "gia_ngoai_luc_xa": "_gx", "victim_chi_nap": "_cn", "victim_cung_e1": "_e1",
           "farmer_khu_hoi": "_kh", "arb_theo_phi": "_ap", "tu_quay1": "_tq1", "tu_quay4": "_tq4", "tu_quay10": "_tq10"}


def file_phan(out: Path, i: int) -> Path:
    return out.with_name(f"{out.stem}_phan{i}.csv")


def gop(out: Path, khoa: list[str]) -> int:
    """Gộp <out> và <out>_phan*.csv vào <out> (giữ nguyên chữ số trong file), bỏ dòng trùng khóa, cột lấy hợp theo thứ tự
    xuất hiện. Trả về số dòng."""
    ds = ([out] if out.exists() and out.stat().st_size > 0 else [])
    ds += [f for f in sorted(out.parent.glob(f"{out.stem}_phan*.csv")) if f.stat().st_size > 0]
    if not ds:
        raise ValueError(f"không có file nào để gộp vào {out}")
    cot, dong, thay = [], [], set()
    for f in ds:
        rd = csv.DictReader(io.StringIO(doc_dong_du(f), newline=""))
        cot += [c for c in rd.fieldnames or [] if c not in cot]
        for row in rd:
            k = tuple(row[c] for c in khoa)
            if k not in thay:
                thay.add(k)
                dong.append(row)
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cot, restval="")
        w.writeheader()
        w.writerows(dong)
    return len(dong)


def kiem_noi_tiep(out, cot: list | None, c_V_gop: bool, arb_truoc: bool = False) -> None:
    """Chặn nối tiếp file đo bằng cách đặt c_V kia hoặc thứ tự arbitrageur kia (arb_truoc_nn). cot: tiêu đề của file đã
    có, None nếu chưa có file."""
    if cot is not None and (COT_C_V_GOP in cot) != c_V_gop:
        raise ValueError(f"{out} đo với c_V_gop = {not c_V_gop}, không nối tiếp được. Dùng --out file khác.")
    if cot is not None and (COT_ARB_TRUOC in cot) != arb_truoc:
        raise ValueError(f"{out} đo với arb_truoc_nn = {not arb_truoc}, không nối tiếp được. Dùng --out file khác.")


def kiem_co_them(out, cot: list | None, them_co=()) -> None:
    """Chặn nối tiếp hoặc đọc file đo bằng bộ cờ CO_THEM khác. Mỗi cờ đang bật có một cột cùng tên."""
    la = sorted(set(them_co) - set(CO_THEM))
    if la:
        raise ValueError(f"cờ lạ: {la}, chỉ có {sorted(CO_THEM)}")
    for co in CO_THEM:
        if cot is not None and (co in cot) != (co in them_co):
            raise ValueError(f"{out} đo với {co} = {co in cot}, đang chạy {co in them_co}. Dùng --out file khác.")


def doc_co_tuong(f, bien_the: str, c_V_gop: bool = False, arb_truoc: bool = False, them_co=()) -> dict[tuple[str, str], float]:
    """Cỡ tường m_LA kẻ tấn công tự chọn cho mỗi (kịch bản, nạn nhân), từ CSV lưới --F_pwr đo cùng cờ: m có Δ trung bình
    (dc_excess + dc_farm_pnl − chi_tu_quay) lớn nhất trên seed 0–4 khi không phòng thủ, hòa thì lấy m nhỏ hơn. Cặp chưa đủ seed 0–4 ở
    mọi m của file thì bỏ, để `danh_sach_viec` báo thiếu."""
    with Path(f).open(encoding="utf-8", newline="") as fh:
        rd = csv.DictReader(fh)
        dong, cot = list(rd), rd.fieldnames or []
    if {r.get("bien_the") for r in dong} != {bien_the}:
        raise ValueError(f"{f}: cột bien_the là {sorted({str(r.get('bien_the')) for r in dong})}, đang chạy {bien_the}")
    if (COT_C_V_GOP in cot) != c_V_gop:
        raise ValueError(f"{f}: cột {COT_C_V_GOP} {'có' if COT_C_V_GOP in cot else 'không có'}, đang chạy c_V_gop = {c_V_gop}")
    if {(r.get(COT_ARB_TRUOC) or "0") not in ("0", "0.0") for r in dong} != {arb_truoc}:
        raise ValueError(f"{f}: cột {COT_ARB_TRUOC} không khớp arb_truoc = {arb_truoc} đang chạy")
    kiem_co_them(f, cot, them_co)
    d = {(r["scenario_id"], r["victim_type"], float(r["m_LA"]), int(r["seed"])): float(r["dc_excess"] or NAN) + float(r["dc_farm_pnl"] or NAN)
         - float(r.get("chi_tu_quay") or 0.0)
         for r in dong if r["bp"] == "khong"}
    muc, chon = sorted({k[2] for k in d}), {}
    for cap in dict.fromkeys(k[:2] for k in d):
        tb = {m: sum(d.get((*cap, m, sd), NAN) for sd in SEED_CHON_TUONG) / len(SEED_CHON_TUONG) for m in muc}
        if not any(math.isnan(x) for x in tb.values()):
            chon[cap] = max(muc, key=lambda m: (tb[m], -m))
    return chon


def _viec_ne(ds: list[dict], seeds: int, co_tuong: dict[tuple[str, str], float] | None) -> list[tuple]:
    """Lưới né của Table 3: mỗi cặp CAP_NE với cỡ tường 1·L_A (seed 0…) hoặc cỡ kẻ tấn công tự chọn trên seed 0–4 khi
    không phòng thủ (seed 5…, để seed chọn và seed đo tách nhau)."""
    dau = 0 if co_tuong is None else len(SEED_CHON_TUONG)
    if co_tuong is not None:
        thieu = [(vu["id"], vt) for vu in ds for vt in LOAI_VICTIM if (vu["id"], vt) not in co_tuong]
        if thieu:
            raise ValueError(f"file cỡ tường thiếu, hoặc chưa đủ seed 0–4 ở mọi m_LA, {len(thieu)} cặp (kịch bản, nạn nhân): {thieu[:6]}")
    return [(dict(vu, _m_LA=1.0 if co_tuong is None else co_tuong[vu["id"], vt]), bp, vt, sd, None, BIEN_PHAP_NE,
             dict(cfg={"khong_ke_tan_cong": False, "bg_tuoi_dau": 720, "pwr_bong": True, "_ne": KIEU_NE[ne]}, cot={"ne": ne}))
            for vu in ds for ne, bp in CAP_NE for vt in LOAI_VICTIM for sd in range(dau, dau + seeds)]


def to_hop_k_nho(k_muc: list[float] | None = None) -> list[dict]:
    return to_hop_rq1({**MUC, "k": k_muc or K_NHO}, tien_to="KR_" if k_muc else "KN_")

def to_hop_luoi() -> list[dict]:
    co_so = json.loads((FILE_TO_HOP.parent / "co_so.json").read_text(encoding="utf-8"))
    ds = []
    for sg in SIGMA_LUOI:
        for Q in Q_LUOI:
            k = co_so["c_V"] * co_so["L_A"] / (co_so["fee"] * co_so["n_farmers"] * Q)
            ds.append({"id": f"LUOI_s{sg}_Q{Q}", "sigma": sg, "Q": Q, "k": k})
    return ds

def _e_truoc_moc(ghi: dict, owner: str, W: int, t: int, moc: tuple[int, int]) -> float:
    """Tổng khối lượng được ghi (PWR) của owner trong cửa sổ chứa t, ở các swap đứng trước moc = (t, seq)."""
    return sum(e for tt, sq, e in ghi.get(owner, []) if tt // W == t // W and (tt, sq) < moc)


def _dung_lai_vi_the(pool, mb) -> dict:
    """Mint lại các vị thế còn thanh khoản (gộp mint/burn theo position_id) với thời điểm mint thật đầu tiên,
    để PWR tính đúng tuổi lot. Trả về {position_id cũ: id mới}."""
    import numpy as np
    mb = mb.assign(dL=np.where(mb.kind == "mint", 1.0, -1.0) * mb.liquidity.astype(float))
    ma = {}
    for pid, g in mb.groupby("position_id"):
        L = float(g.dL.sum())
        if L > 1e-12 * max(1.0, float(g.liquidity.abs().max())):
            pool.t = int(g.t.iloc[0])
            ma[pid] = pool.mint(str(g.owner.iloc[0]), int(g.tick_lower.iloc[0]), int(g.tick_upper.iloc[0]), L)[0]
    return ma


def phat_lai_ban_thang(df, owner: str = "attacker:0", c_A: float | None = None) -> dict | None:
    import math

    import numpy as np

    from agents.base import khoang_quanh_gia
    from agents.farmer import Farmer
    from defenses.pwr import PWR
    from engine import be_phat_lai
    from scenarios.run import _tao_thuong
    meta = df.attrs["meta"]
    fee = float(meta["fee"])
    c_A = float(meta["c_A"]) if c_A is None else c_A
    ev = df[df.kind.isin(["mint", "burn", "swap"])].sort_values(["t", "seq"]).reset_index(drop=True)
    t_rut = meta.get("t_rut")
    vt = ev.index[(ev.kind == "burn") & (ev.owner == owner) & ((ev.t == t_rut) if t_rut is not None else True)]
    xa = ev.index[(ev.kind == "swap") & (ev.owner == owner) & (ev.amount0 > 0)]
    if not len(vt) or vt[0] == 0 or not len(xa) or xa[-1] < vt[0]:
        return None
    i, j = int(vt[0]), int(xa[-1])
    bo = ev.owner.astype(str).str.startswith(("attacker:", "victim:")).to_numpy()
    pool = be_phat_lai(meta, fee, float(ev.sqrt_price_after.iloc[i - 1]))
    g_gia, P_dau = meta.get("gioi_han_gia"), pool.sqrt_price ** 2
    truoc = ev.iloc[:i]
    ma = _dung_lai_vi_the(pool, truoc[(truoc.kind != "swap") & ~bo[:i]])

    W = int(meta["subsidy_window"])
    d = meta.get("defense") or {}
    pwr = PWR.tu_defense(d)
    ghi_that = meta.get("pwr_ghi") or {}
    t_i, seq_i = int(ev.t.iloc[i]), int(ev.seq.iloc[i])
    he_so = d.get("chiet_khau", 1.0) ** d.get("D", 0) if d.get("name") == "delay" else 1.0
    m_att = float(meta.get("attacker_farm_accounts", 0.0) or 0.0)
    P_that = df[df.kind == "step"].groupby("t").sqrt_price_after.last() ** 2
    mua_that = ev[(ev.kind == "swap") & (ev.amount1 > 0) & (ev.amount0 < 0)]

    def tao_farmer(o: str, t: int) -> Farmer:
        Q_t = float(meta["Q_buoc"][t])
        th, Q_tran = _tao_thuong(meta, Q_t)
        so = m_att if o == owner else 1.0
        th_o = (lambda v: so * th(v / so)) if so != 1.0 else th
        th_cam = (lambda v: he_so * th_o(v)) if he_so != 1.0 else th_o
        f = Farmer(o, th_cam, None if Q_tran is None else so * Q_tran, window=W, v_tran=so * Q_t / W / int(meta.get("buoc_con", 1) or 1),
                   pwr=pwr, hai_chieu=bool(meta.get("farmer_hai_chieu", False)), khu_hoi=khu_hoi)
        f._cua_so = t // W
        cu = mua_that[(mua_that.owner == o) & (mua_that.t // W == t // W) & (mua_that.index < i)]
        f.v_cua_so = float(cu.amount1.sum())
        if pwr is not None:
            f.e_cua_so = _e_truoc_moc(ghi_that, o, W, t, (t_i, seq_i))
        return f

    khu_hoi = bool(meta.get("farmer_khu_hoi", False))
    farmer: dict[str, Farmer] = {}
    z_dung = math.sqrt(c_A / (1 - fee)) if c_A > 0 else None
    out = x_sold = x_xin = 0.0
    hut, t_nay, P_cf_truoc = 0, int(ev.t.iloc[i]), float("nan")
    sau = ev.iloc[i:j + 1]
    for r, la_bo in zip(sau.itertuples(index=False), bo[i:j + 1]):
        if r.t != t_nay:
            t_nay, P_cf_truoc = int(r.t), pool.sqrt_price ** 2
        pool.t = int(r.t)
        if r.kind == "swap":
            xuong = r.amount0 > 0
            v = float(r.amount0 if xuong else r.amount1)
            if v <= 0 or r.owner == CHU_TU_QUAY:
                continue
            la_farm = (not xuong) and (str(r.owner).startswith("farmer:") or r.owner == owner)
            if la_farm and "pe_farmer" in meta and not math.isnan(P_cf_truoc):
                o = str(r.owner)
                if o not in farmer or farmer[o]._cua_so != r.t // W:
                    farmer[o] = tao_farmer(o, int(r.t))
                pe = float(meta["pe_farmer"][r.t]) * P_cf_truoc / float(P_that[r.t - 1])
                v_cf, u = farmer[o].ke_hoach(pool, pe)
                z_max = None if g_gia is None else math.sqrt(pe * (1 + g_gia))
                if v_cf > 1e-9 and u > 0 and (z_max is None or pool.sqrt_price < z_max):
                    kq = pool.swap(o, False, amount_in=v_cf, sqrt_price_limit=z_max)
                    farmer[o].v_cua_so += kq.amount_in
                    farmer[o].ban_lai(pool, kq)
                continue
            if khu_hoi and xuong and str(r.owner).startswith("farmer:"):
                continue
            la_xa = r.owner == owner and xuong
            if la_xa and z_dung is not None and pool.sqrt_price <= z_dung:
                x_xin += v
                continue
            lim = z_dung if la_xa else None
            if pool.liquidity <= 0 and not la_xa:
                hut += 1
                continue
            if g_gia is not None and not la_xa:
                lim = math.sqrt((P_dau if math.isnan(P_cf_truoc) else P_cf_truoc) * (1 - g_gia if xuong else 1 + g_gia))
                if (pool.sqrt_price <= lim) if xuong else (pool.sqrt_price >= lim):
                    hut += 1
                    continue
            kq = pool.swap(str(r.owner), xuong, amount_in=v, sqrt_price_limit=lim)
            if la_xa:
                out, x_sold, x_xin = out + kq.amount_out, x_sold + kq.amount_in, x_xin + v
            elif kq.amount_in < v * (1 - 1e-9):
                hut += 1
        elif la_bo:
            continue
        elif r.kind == "mint":
            lo, hi = int(r.tick_lower), int(r.tick_upper)
            if str(r.owner).startswith("lpbot:"):
                lo, hi = khoang_quanh_gia(pool, hi - lo, "giua")
            ma[r.position_id] = pool.mint(str(r.owner), lo, hi, float(r.liquidity))[0]
        elif r.position_id in ma:
            L_con = next((p.liquidity for p in pool.positions() if p.id == ma[r.position_id]), 0.0)
            if L_con > 0:
                pool.burn(ma[r.position_id], min(float(r.liquidity), L_con))
    x_left = max(x_xin - x_sold, 0.0)
    return dict(ban_thang=out + x_left * c_A, x_sold=x_sold, x_left=x_left, hut=hut)


def loi_nhuan_dia_chi(df, owner: str = "attacker:0") -> dict:
    from metrics.pnl import farm_pnl
    meta = df.attrs["meta"]
    c_A = float(meta["c_A"])
    a = df[df.owner == owner]
    la_farm = (a.kind == "swap") & (a.amount1 > 0) & (a.amount0 < 0)
    tc = a[~la_farm & a.kind.isin(["mint", "burn", "swap", "collect"])]
    cash1 = float(-tc.amount1.sum() + tc.fee1.where(tc.kind == "collect", 0).sum())
    d0 = float(-tc.amount0.sum() + tc.fee0.where(tc.kind == "collect", 0).sum())
    ban = tc[(tc.kind == "swap") & (tc.amount0 > 0)]
    x_xa, paper = float(ban.amount0.sum()), float(-ban.amount1.sum())
    fm = farm_pnl(df, owner)
    r = dict(dc_cash1=cash1, dc_d0=d0, dc_lai_tan_cong=cash1 + d0 * c_A, dc_x_xa=x_xa, dc_paper=paper,
             dc_ban_thang=NAN, dc_phat_lai_hut=NAN, dc_lai_ban_thang=NAN, dc_excess=NAN, dc_loi_them=NAN,
             dc_farm_pnl=fm["farm_pnl"], dc_farm_sub=fm["farm_subsidy"], dc_farm_cost=fm["farm_cost"],
             dc_farm_treo=float(meta.get("subsidy_pending_attacker", 0.0) or 0.0))
    r["dc_lai_tong"] = r["dc_lai_tan_cong"] + fm["farm_pnl"]
    bt = phat_lai_ban_thang(df, owner, c_A)
    if bt is not None:
        r.update(dc_ban_thang=bt["ban_thang"], dc_phat_lai_hut=bt["hut"],
                 dc_lai_ban_thang=bt["ban_thang"] - x_xa * c_A, dc_excess=paper - bt["ban_thang"])
        r["dc_loi_them"] = r["dc_lai_tan_cong"] - r["dc_lai_ban_thang"]
    elif x_xa == 0 and meta.get("t_rut") is not None:
        r.update(dc_ban_thang=0.0, dc_lai_ban_thang=0.0, dc_excess=0.0, dc_loi_them=r["dc_lai_tan_cong"])
    return r


def von_gio_tuong(df, owner: str = "attacker:0") -> float:
    a = df[(df.owner == owner) & df.kind.isin(["mint", "burn"])]
    if not len(a):
        return 0.0
    t_cuoi = int(df.t.max())
    vao, ra = {}, {}
    for pid, loai, t, a0, a1, z in zip(*(a[c].tolist() for c in ("position_id", "kind", "t", "amount0", "amount1", "sqrt_price_after"))):
        if loai == "mint":
            vao.setdefault(pid, []).append((int(t), float(a0), float(a1), float(z)))
        else:
            ra[pid] = max(ra.get(pid, int(t)), int(t))
    tong = 0.0
    for pid in sorted(vao):
        for t, a0, a1, z in vao[pid]:
            tong += (a1 + a0 * z ** 2) * max(ra.get(pid, t_cuoi) - t, 0)
    return tong


def phat_nan_nhan(df) -> float:
    d = df[df.kind == "donate"] if "kind" in df else df.iloc[0:0]
    d = d[d.owner.astype(str).str.startswith("victim:")]
    if not len(d):
        return 0.0
    P = df[df.kind == "step"].groupby("t").sqrt_price_after.last() ** 2
    return float((d.fee1 + d.fee0 * d.t.map(P).fillna(d.sqrt_price_after ** 2)).sum())


def dong_ket_qua(vu: dict, bp: str, victim: str, seed: int, farm_share: float | None = None,
                 bang: dict | None = None, bien_the: str = "goc", cfg_them: dict | None = None,
                 cot_them: dict | None = None) -> dict:
    """Một lượt mô phỏng, trả một dòng CSV. Khóa riêng của lưới né trong cfg_them: `_ne` (tham số `cau_hinh_ne`, None =
    không né) hoặc `_ne_ghep` (tham số `cau_hinh_ne_ghep`, {} = không né), không đặt cả hai. Có một trong hai khóa thì
    dòng thêm cột von_them, chi_phi_c_K, chuan_bi; không có thì cột như cũ."""
    from metrics.report import summarize
    cfg = cau_hinh(vu) if bien_the == "goc" else cau_hinh_bien_the(vu, bien_the)
    if bang is None:
        bang = BIEN_PHAP if farm_share is None else BIEN_PHAP_FARM
    m_LA, L_A_goc = vu.get("_m_LA"), cfg["L_A"]
    if m_LA is not None:
        cfg["L_A"] = cfg["L_A"] * float(m_LA)
    bp_cfg = dict(bang[bp] or {})
    doi = bp_cfg.pop("_cfg", {})
    cfg.update(defense=bp_cfg if bp_cfg.get("name") else None,
               victim_type="omniscient" if victim == "tron" else victim, attacker_farm_share=farm_share or 0.0)
    cfg_them = dict(cfg_them or {})
    kb = cfg_them.pop("_kappa_kb", None)
    luoi_ne = "_ne" in cfg_them or "_ne_ghep" in cfg_them
    ne, ne_ghep = cfg_them.pop("_ne", None), cfg_them.pop("_ne_ghep", None)
    if ne is not None and ne_ghep is not None:
        raise ValueError("chỉ đặt một trong hai khóa _ne và _ne_ghep")
    ba_gia = cfg_them.pop("_ba_gia", False)
    cung_e1 = cfg_them.pop("victim_cung_e1", False)
    tu_quay = [b for b in (1, 4, 10) if cfg_them.pop(f"tu_quay{b}", False)]
    if len(tu_quay) > 1:
        raise ValueError(f"chỉ bật một mức tự quay: {tu_quay}")
    cfg.update(cfg_them, **({"att_tu_quay": float(tu_quay[0])} if tu_quay else {}))
    if cung_e1:
        s = 1 / math.sqrt(cfg["k"]) - 1
        cfg["victim_cung"] = {"eps": 1.0, "S0": s * L_A_goc, "q": 1 + s}
    if ne:
        from agents.evasion import cau_hinh_ne
        cfg = cau_hinh_ne(cfg, **ne)
    if ne_ghep:
        from agents.evasion import cau_hinh_ne_ghep
        cfg = cau_hinh_ne_ghep(cfg, **ne_ghep)
    if kb is not None:
        cfg["kappa"] = float(kb) / (cfg["t_0"] - cfg["t_m"])
    for k in ("victim_H", "victim_uoc"):
        if k in doi:
            cfg[k] = doi[k]
    if "so_lat_rut" in doi:
        cfg["so_lat_rut"] = doi["so_lat_rut"]
    if "giu" in doi:
        t_cuoi = max(int(t) for t, _ in cfg.get("wall_schedule", [[cfg["t_m"], 1.0]]))
        cfg["t_0"] = t_cuoi + int(doi["giu"])
        cfg["steps"] = cfg["t_0"] + 72
    df = run_frame(cfg, seed)
    m = df.attrs["meta"]
    sw = df[df.kind == "swap"]
    khong_att = bool(cfg.get("khong_ke_tan_cong"))
    r = {"scenario_id": vu["id"], **({} if farm_share is None else {"farm_share": farm_share}),
         **({} if m_LA is None else {"m_LA": m_LA, "k_thuc": cfg["c_V"] * cfg["L_A"]
                                     / (cfg["fee"] * cfg["n_farmers"] * cfg["Q"])}),
         "bp": bp, "victim_type": victim, "seed": seed, "bien_the": bien_the, "fee": cfg["fee"],
         **{k: m[k] for k in ("L_A", "k", "c_V", "sigma", "Q", "Q_eff", "bg_band", "attacker_inventory",
                              "subsidy_form")},
         "LV_chia_LA": NAN if khong_att else LV_chia_LA(df), "do_sap": NAN if khong_att else do_sap(df),
         "subsidy_pending": m["subsidy_pending"],
         "dyncap_t_bao_dau": m["dyncap_t_bao_dau"], "dyncap_so_buoc": m["dyncap_so_buoc"],
         "vol_farmer": sw[sw.role == "farmer"].amount1.clip(lower=0).sum(),
         "phi_tuong": NAN if m.get("phi_tuong") is None else m["phi_tuong"],
         "pld_att": NAN if m.get("pld_bao_dong") is None else sum(1 for _, _, o, _ in m["pld_bao_dong"]
                                                                   if o == "attacker:0"),
         "chi_phi_ne": m.get("attacker_chi_phi_ne", 0.0), "von_dem": m.get("attacker_von_dem", 0.0),
         **({} if not luoi_ne else {"von_them": m["attacker_von_them"], "chi_phi_c_K": m["attacker_chi_phi_von_them"],
                                    "chuan_bi": NAN if m["attacker_chuan_bi"] is None else m["attacker_chuan_bi"]}),
         "pwr_giu_tuong": NAN if m.get("pwr_giu_lai") is None else m["pwr_giu_lai"]["tuong"],
         "pwr_giu_tong": NAN if m.get("pwr_giu_lai") is None else m["pwr_giu_lai"]["tong"],
         "vol_tong": sw.amount1.abs().sum(),
         **({"chi_tu_quay": m["chi_tu_quay"], "vol_tu_quay": m["vol_tu_quay"]} if cfg.get("att_tu_quay") else {}),
         **({k: m[k] for k in ("n_hoi", "n_thay", "n_ngam")} if cfg.get("dem_hoi") else {})}
    if cfg.get("victim_vao_that"):
        mv = df[(df.role == "victim") & (df.kind == "mint")]
        r.update(n_nn_vao=int(mv.owner.nunique()), n_nn_mint=int(len(mv)),
                 nn_t_vao=" ".join(str(x) for x in m["victim_t_vao"]), nn_L_tran=m["victim_L_tran"])
    if khong_att:
        from metrics.indicators import subsidy_cost
        sc = subsidy_cost(df)
        r.update(t_rut=None, subsidy_total=sc["total"], subsidy_paid=sc["paid"], **(cot_them or {}))
        return r
    r.update(loi_nhuan_dia_chi(df))
    from metrics.pnl import phat_rut_som
    r.update(phat_rut_som(df), t_0=cfg.get("t_0"), steps=cfg["steps"], so_lat_rut=cfg.get("so_lat_rut", 1))
    r.update(phat_victim=phat_nan_nhan(df), von_tuong=m["attacker_von_tuong"], von_gio_tuong=von_gio_tuong(df),
             t_rut=m["t_rut"], giu_them=m["attacker_giu_them"], n_chinh=m["attacker_n_chinh"],
             mu_cuoi=m["attacker_mu_cuoi"], kappa_gio=cfg.get("kappa"), **(cot_them or {}))
    if farm_share is not None:
        mua = sw[(sw.owner == "attacker:0") & (sw.amount1 > 0)]
        r.update(vol_farm_att=mua.amount1.sum(),
                 farm_share_thuc=mua.amount1.sum() / max(mua.amount1.sum() + r["vol_farmer"], 1e-12),
                 sub_att=r["dc_farm_sub"], chi_phi_farm_att=r["dc_farm_cost"],
                 sub_att_treo=m["subsidy_pending_attacker"], subsidy_clawed=m["subsidy_clawed"])
    r.update({k: v for k, v in summarize(df).items() if k not in r})
    if ba_gia:
        from metrics.phases import phases as _pha3
        from metrics.pnl import GIA_THIET_HAI, victim_loss as _vl3
        ph3 = _pha3(df)
        for c in GIA_THIET_HAI:
            df.attrs["meta"] = {**m, "gia_thiet_hai": c}
            v3 = _vl3(df, ph3) if ph3["breached"] else None
            r[f"loss_{c}"] = NAN if v3 is None else float(v3.loc["TOTAL", "loss_full"]) if len(v3) else 0.0
        df.attrs["meta"] = m
    if m.get("wall_an_theo_kq") is not None:
        kq = [x for x in m["wall_an_theo_kq"] if x["t_vao"] is not None]
        r.update(theo_n_vao=len(kq), theo_phi=sum(x["phi"] for x in kq), theo_il=sum(x["il"] for x in kq),
                 theo_lai=sum(x["lai"] for x in kq), theo_phat=sum(x["phat"] for x in kq),
                 theo_bi_xuyen=sum(1 for x in kq if x["bi_xuyen"]), theo_L=sum(x["L"] for x in kq),
                 theo_t_vao=" ".join(str(x["t_vao"]) for x in kq), theo_t_ra=" ".join(str(x["t_ra"]) for x in kq),
                 pwr_giu_theo=m.get("pwr_giu_theo"), pld_theo=m.get("pld_bao_dong_theo"), theo_loss_full=0.0)
        from metrics.phases import phases as _pha
        from metrics.pnl import victim_loss as _vl
        ph = _pha(df)
        if ph["breached"]:
            vl = _vl(df, ph)
            if len(vl):
                r["theo_loss_full"] = float(vl.drop(index="TOTAL").filter(like="theo:", axis=0)["loss_full"].sum())
    return r


def ti_so_kich_ban(vu: dict, bien_the: str = "goc", cfg_them: dict | None = None) -> float:
    """Tỉ số V_gộp/V_farmer của kịch bản, đo ở lượt có kẻ tấn công, không biện pháp, kẻ tấn công không farm và không tự quay
    khối lượng: chi phí vốn của LP không phụ thuộc cách kẻ tấn công đánh."""
    from scenarios.hieu_chinh_V import ti_so_V_gop
    cfg = cau_hinh(vu) if bien_the == "goc" else cau_hinh_bien_the(vu, bien_the)
    cfg["L_A"] = cfg["L_A"] * float(vu.get("_m_LA", 1.0))
    cfg.update({k: v for k, v in (cfg_them or {}).items() if not k.startswith("_") and "tu_quay" not in k}, khong_ke_tan_cong=False)
    return ti_so_V_gop(cfg)


def _viec_tdsc_wid(ds: list[dict], seeds: int, bien_the: str = "f001") -> list[tuple]:
    """Width fee của TDSC (Đức 07/12: quét như bản hội nghị, chọn (α, w0) sau): φ(w) = min{1, (w/w0)^α} trên lưới α × w0
    của quet_gd3, cộng mức không phòng thủ; độ rộng nội sinh như S3 (cau_hinh_gd3) nhưng phí 0,01% (biến thể f001);
    mỗi ô có và không có kẻ tấn công."""
    from agents.do_rong import l_tren_von
    from engine import sqrt_price_at_tick
    from scenarios import quet_gd3 as g3
    z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
    muc = [(0.0, 0)] + [(a, w0) for a in g3.ALPHA for w0 in g3.W0]
    ten = {m: ("khong" if m[0] == 0 else f"wid_a{m[0]}_w{m[1]}") for m in muc}
    bang = {bp: None for bp in ten.values()}
    viec = []
    for vu in ds:
        c_V_von = cau_hinh_bien_the(vu, bien_the)["c_V"] * l_tren_von(1, z0, 0)
        for (a, w0), bp in ten.items():
            for vt in LOAI_VICTIM:
                for sd in range(seeds):
                    for co in (True, False):
                        cfg = {"phi": None if a == 0 else {"alpha": a, "w0": w0}, "w_victim": "tu_chon",
                               "vi_tri_victim": "giua", "c_V_von": c_V_von, "lp_lanh_manh": g3.LP_LANH_MANH,
                               "w_attacker": 1, "vi_tri_tuong": "tren", "tuong_von_co_dinh": True,
                               "khong_ke_tan_cong": not co, "bg_tuoi_dau": 720}
                        viec.append((vu, bp, vt, sd, None, bang,
                                     dict(cfg=cfg, cot={"alpha": a, "w0": w0, "ke_tan_cong": int(co)})))
    return viec


def danh_sach_viec(che_do: str, seeds: int, nhanh: bool = False, k_muc: list[float] | None = None,
                   bien_the: str = "f001", he_so: list[float] | None = None,
                   co_tuong: dict[tuple[str, str], float] | None = None) -> list[tuple]:
    ds = (to_hop_k_nho(k_muc) if che_do == "k_nho" else to_hop_luoi() if che_do == "luoi"
          else json.loads(FILE_TO_HOP.read_text(encoding="utf-8")))
    if nhanh:
        ds, seeds = ds[:2], 1
    if che_do == "farm":
        return [(vu, bp, vt, sd, fs, BIEN_PHAP_FARM) for vu in ds for fs in FARM_SHARE for bp in BIEN_PHAP_FARM
                for vt in LOAI_VICTIM for sd in range(seeds) if not (fs == 0 and bp.startswith("claw"))]
    if che_do == "k_nho":
        return [(vu, bp, vt, sd, FARM_SHARE_KNHO, BIEN_PHAP_KNHO) for vu in ds for bp in BIEN_PHAP_KNHO
                for vt in LOAI_VICTIM for sd in range(seeds)]
    if che_do == "F":
        return [(dict(vu, _m_LA=m), bp, vt, sd, None, BIEN_PHAP_F) for vu in ds for m in M_LA for bp in BIEN_PHAP_F
                for vt in LOAI_VICTIM for sd in range(seeds)]
    if che_do == "V":
        return [(vu, bp, "adaptive", sd, None, BIEN_PHAP_V) for vu in ds for bp in BIEN_PHAP_V
                for sd in range(seeds)]
    if che_do == "phat":
        return [(vu, bp, vt, sd, None, BIEN_PHAP_PHAT) for vu in ds for bp in BIEN_PHAP_PHAT
                for vt in LOAI_VICTIM for sd in range(seeds)]
    if che_do == "phat_b7":
        return [(vu, bp, vt, sd, None, BIEN_PHAP_B7, dict(
                    cfg={"victim_bao_phat": bool(bao), "_kappa_kb": kb, "steps": STEPS_B7,
                         **({} if TAU_NN is None else {"victim_giu_du_kien": TAU_NN})},
                    cot={"bao_phat": bao, "kappa": kb}))
                for vu in ds for bp in BIEN_PHAP_B7 for vt in LOAI_VICTIM for sd in range(seeds)
                for bao in ((0,) if bp.startswith("khong") else (0, 1))
                for kb in ((0.0,) if bp.startswith("khong") else KAPPA_B7)]
    if che_do == "moi_gio":
        return [(vu, bp, vt, sd, None, BIEN_PHAP_MOI_GIO, dict(cfg={"attacker_moi_gio": True}, cot={}))
                for vu in ds for bp in BIEN_PHAP_MOI_GIO for vt in LOAI_VICTIM for sd in range(seeds)]
    if che_do.startswith("luat_"):
        vt = LUAT[che_do[5:]][0]
        return [(vu, bp, vt, sd, None, BIEN_PHAP_LUAT) for vu in ds for bp in BIEN_PHAP_LUAT for sd in range(seeds)]
    if che_do == "luoi":
        return [(vu, bp, vt, sd, None, BIEN_PHAP_LUOI) for vu in ds for bp in BIEN_PHAP_LUOI
                for vt in LOAI_VICTIM for sd in range(seeds)]
    if che_do == "tdsc_wid":
        return _viec_tdsc_wid(ds, seeds, bien_the)
    if che_do == "F_wid":
        return [(dict(v[0], _m_LA=m), *v[1:]) for v in _viec_tdsc_wid(ds, seeds, bien_the) if v[6]["cot"]["ke_tan_cong"]
                for m in M_LA_F_PWR]
    if che_do == "tuong_cu":
        from scenarios.tuong_cu import KIEU, MUC_R, kich_ban
        return [(cu, bp, "adaptive", sd, None, BIEN_PHAP_TDSC_CU,
                 dict(cfg={"bg_tuoi_dau": 720, "ton_kho_rua": bp == "pwrd_rua"}, cot={"ke_tan_cong": 1, "nen": kieu, "r_tuong": r}))
                for vu in ds for kieu in KIEU for r in MUC_R for cu in (kich_ban(vu, r, kieu),) for bp in BIEN_PHAP_TDSC_CU for sd in range(seeds)]
    if che_do == "ne":
        return _viec_ne(ds, seeds, co_tuong)
    if che_do == "tdsc":
        chinh = [(vu, bp, vt, sd, None, BIEN_PHAP_TDSC,
                  dict(cfg={"khong_ke_tan_cong": not co, "bg_tuoi_dau": 720, "pwr_bong": True},
                       cot={"ke_tan_cong": int(co)}))
                 for vu in ds for bp in BIEN_PHAP_TDSC for vt in LOAI_VICTIM for sd in range(seeds)
                 for co in (True, False)]
        nn = [(vu, "khong_nn", "omniscient", sd, None, {"khong_nn": None},
               dict(cfg={"khong_ke_tan_cong": False, "bg_tuoi_dau": 720, "n_victims": 0}, cot={"ke_tan_cong": 1}))
              for vu in ds for sd in range(seeds)]
        return chinh + nn
    if che_do == "tdsc_heso":
        bang = bien_phap_he_so(HE_SO_PWRD if he_so is None else he_so)
        return [(vu, bp, vt, sd, None, bang,
                 dict(cfg={"khong_ke_tan_cong": not co, "bg_tuoi_dau": 720, "pwr_bong": True},
                      cot={"ke_tan_cong": int(co)}))
                for vu in ds for bp in bang for vt in LOAI_VICTIM for sd in range(seeds) for co in (True, False)]
    if che_do == "tdsc_H":
        return [(vu, bp, vt, sd, None, BIEN_PHAP_TDSC_H,
                 dict(cfg={"khong_ke_tan_cong": not co, "bg_tuoi_dau": 720, "pwr_bong": True},
                      cot={"ke_tan_cong": int(co)}))
                for vu in ds for bp in BIEN_PHAP_TDSC_H for vt in LOAI_VICTIM for sd in range(seeds) for co in (True, False)]
    if che_do == "F_pwr":
        return [(dict(vu, _m_LA=m), bp, vt, sd, None, BIEN_PHAP_F_PWR,
                 dict(cfg={"khong_ke_tan_cong": False, "bg_tuoi_dau": 720, "pwr_bong": True}, cot={}))
                for vu in ds for m in M_LA_F_PWR for bp in BIEN_PHAP_F_PWR for vt in LOAI_VICTIM for sd in range(seeds)]
    if che_do == "tdsc_nn":
        return [(vu, bp, "adaptive", sd, None, BIEN_PHAP_TDSC_NN,
                 dict(cfg={"khong_ke_tan_cong": not co, "bg_tuoi_dau": 720, "pwr_bong": True, **CFG_NN_THAT},
                      cot={"ke_tan_cong": int(co)}))
                for vu in ds for bp in BIEN_PHAP_TDSC_NN for sd in range(seeds) for co in (True, False)]
    if che_do == "tdsc_cu":
        from scenarios.quet_vu_that import danh_sach_vu
        cu = [v for v in danh_sach_vu() if v["id"] in VU_TUONG_CU]
        return [(vu, bp, vt, sd, None, BIEN_PHAP_TDSC_CU,
                 dict(cfg={"bg_tuoi_dau": 720, "ton_kho_rua": bp == "pwrd_rua"}, cot={"ke_tan_cong": 1}))
                for vu in cu for bp in BIEN_PHAP_TDSC_CU for vt in LOAI_VICTIM for sd in range(seeds)]
    return [(vu, bp, vt, sd, None, BIEN_PHAP) for vu in ds for bp in BIEN_PHAP for vt in LOAI_VICTIM
            for sd in range(seeds)]


def so_luat(luat: str, vao_cu: str = "ket_qua/gd2/tomtat_f001_v5.csv", vao_moi: str | None = None,
            cot: str = "loi_tang_them") -> "pd.DataFrame":
    import pandas as pd
    from metrics.gd2 import _ma_tran_mau, ghep_cap, hieu_cap, them_cot
    moi = them_cot(pd.read_csv(vao_moi or f"ket_qua/gd2/tomtat_luat_{luat}_f001.csv"))
    cu = them_cot(pd.read_csv(vao_cu))
    bang = [(f"moi:{luat}", moi, moi.victim_type.iloc[0])] + [
        ("cu", cu, v) for v in (["adaptive", "omniscient"] if luat == "tron" else ["adaptive"])]
    dong = []
    for nhan, df, vt in bang:
        g = df[(df.victim_type == vt) & df.bp.isin(BIEN_PHAP_LUAT)]
        for bp in BIEN_PHAP_LUAT:
            if bp == "khong":
                continue
            P = ghep_cap(g, bp)
            if P.empty:
                continue
            r = hieu_cap(P, cot, False, "trung_vi", _ma_tran_mau(P["scenario_id"].to_numpy(), 2000, 12345))
            r["pct_trung_vi"] = 100 * (r["tk_bp"] - r["tk_goc"]) / abs(r["tk_goc"]) if r["tk_goc"] else float("nan")
            dong.append(dict(luat=nhan, victim=vt, bp=bp, **r))
    return pd.DataFrame(dong)


def tom_tat_phat_b7(vao: str = "ket_qua/gd2/tomtat_phat_b7_f001.csv", cu: str = "ket_qua/gd2/tomtat_phat_f001_v5.csv"):
    import pandas as pd
    from metrics.gd2 import _ma_tran_mau, ghep_cap, hieu_cap, them_cot
    d = them_cot(pd.read_csv(vao))
    d["_h0"] = d["t_0"] - d["t_m"]
    goc = d[d.bp == "khong"]
    refs = d[d.bp.str.startswith("khong")]
    cu_d = them_cot(pd.read_csv(cu)) if cu and Path(cu).exists() else None
    dong = []
    for (vt, bp, bao, kb), g in d[d.bp.str.startswith("pen")].groupby(["victim_type", "bp", "bao_phat", "kappa"]):
        gg = pd.concat([goc[goc.victim_type == vt], g])
        gg["loi_rong"] = gg["loi_tang_them"] - kb / gg["_h0"] * gg["von_gio_tuong"]
        P = ghep_cap(gg, bp)
        rr = refs[refs.victim_type == vt].copy()
        rr["loi_rong"] = rr["loi_tang_them"] - kb / rr["_h0"] * rr["von_gio_tuong"]
        tot = rr.sort_values("loi_rong", ascending=False).drop_duplicates(["scenario_id", "seed"]).assign(bp="khong")
        Pb = ghep_cap(pd.concat([tot, gg[gg.bp == bp]]), bp)
        mau = _ma_tran_mau(P["scenario_id"].to_numpy(), 2000, 12345)
        r = dict(victim=vt, bp=bp, bao_phat=int(bao), kappa=kb, n=len(P),
                 phat_tuong=float(g.phat_attacker.median()), phat_nan_nhan=float(g.phat_victim.median()),
                 phat_tong=float(g.phat_tong.median()), giu_pct=100 * float((g.giu_them > 0).mean()))
        for ten, cot, can_sap in (("loi_goc", "loi_tang_them", False), ("loi_rong", "loi_rong", False),
                                  ("nn_net", "victim_net", True)):
            h = hieu_cap(P, cot, can_sap, "trung_vi", mau)
            r.update({f"{ten}_goc": h["tk_goc"], f"{ten}_bp": h["tk_bp"], f"{ten}_hieu": h["hieu"], f"{ten}_lo": h["hieu_lo"],
                      f"{ten}_hi": h["hieu_hi"], f"{ten}_pct": h["pct"], f"{ten}_n": h["n_cap"]})
        mb = _ma_tran_mau(Pb["scenario_id"].to_numpy(), 2000, 12345)
        for ten, cot, can_sap in (("rb_loi_rong", "loi_rong", False), ("rb_nn_net", "victim_net", True)):
            h = hieu_cap(Pb, cot, can_sap, "trung_vi", mb)
            r.update({f"{ten}_hieu": h["hieu"], f"{ten}_lo": h["hieu_lo"], f"{ten}_hi": h["hieu_hi"], f"{ten}_pct": h["pct"]})
        if cu_d is not None:
            bp_cu = "phat" + bp[3:]
            Pc = ghep_cap(cu_d[cu_d.victim_type == vt], bp_cu)
            if not Pc.empty:
                mc = _ma_tran_mau(Pc["scenario_id"].to_numpy(), 2000, 12345)
                r["cu_pct_loi"] = hieu_cap(Pc, "loi_tang_them", False, "trung_vi", mc)["pct"]
                r["cu_hieu_nn_net"] = hieu_cap(Pc, "victim_net", True, "trung_vi", mc)["hieu"]
        dong.append(r)
    return pd.DataFrame(dong)


def so_moi_gio(vao_moi: str = "ket_qua/gd2/tomtat_moi_gio_f001.csv", vao_cu: str = "ket_qua/gd2/tomtat_f001_v5.csv",
               cot: str = "loi_tang_them"):
    import pandas as pd
    from metrics.gd2 import _ma_tran_mau, ghep_cap, hieu_cap, them_cot
    moi = them_cot(pd.read_csv(vao_moi))
    cu = them_cot(pd.read_csv(vao_cu))
    dong = []
    for nhan, df in (("moi_gio", moi), ("co_dinh", cu)):
        for vt in LOAI_VICTIM:
            g = df[(df.victim_type == vt) & df.bp.isin(BIEN_PHAP_MOI_GIO)]
            for bp in BIEN_PHAP_MOI_GIO:
                if bp == "khong":
                    continue
                P = ghep_cap(g, bp)
                if P.empty:
                    continue
                r = hieu_cap(P, cot, False, "trung_vi", _ma_tran_mau(P["scenario_id"].to_numpy(), 2000, 12345))
                r["pct_trung_vi"] = 100 * (r["tk_bp"] - r["tk_goc"]) / abs(r["tk_goc"]) if r["tk_goc"] else float("nan")
                gb = g[g.bp == bp]
                dong.append(dict(attacker=nhan, victim=vt, bp=bp, **r,
                                 t_rut_tv=float(gb.t_rut.median()) if "t_rut" in gb else float("nan"),
                                 mu_tv=float(gb.mu_cuoi.median()) if "mu_cuoi" in gb else float("nan"),
                                 n_chinh_tb=float(gb.n_chinh.mean()) if "n_chinh" in gb else float("nan")))
    return pd.DataFrame(dong)


def chay(seeds: int, out: Path, nhanh: bool = False, farm: bool = False, k_nho: bool = False,
         luoi: bool = False, bien_the: str = "goc", phat: bool = False, F: bool = False, V: bool = False,
         k_muc: list[float] | None = None, luat: str | None = None, phat_b7: bool = False,
         moi_gio: bool = False, tdsc: bool = False, tdsc_wid: bool = False, tdsc_cu: bool = False,
         tdsc_heso: bool = False, he_so: list[float] | None = None, tdsc_nn: bool = False,
         c_V_gop: bool = False, F_pwr: bool = False, tdsc_H: bool = False,
         chia: tuple[int, int] | None = None, chi_gop: bool = False, arb_truoc: bool = False,
         bp: list[str] | None = None, ne: bool = False, co_tuong: Path | None = None, them_co: tuple[str, ...] = (),
         F_wid: bool = False, tuong_cu: bool = False) -> None:
    kiem_co_them(out, None, them_co)
    if co_tuong is not None and not ne:
        raise ValueError("co_tuong chỉ dùng với ne")
    if c_V_gop and V:
        raise ValueError("--c_V_gop không dùng cùng --V: cách ước V đổi theo biện pháp nên không có một tỉ số chung")
    warnings.filterwarnings("ignore")
    che_do = ("farm" if farm else "k_nho" if k_nho else "luoi" if luoi else "phat" if phat else "F" if F
              else "V" if V else "chinh")
    if luat:
        che_do = f"luat_{luat}"
    if phat_b7:
        che_do = "phat_b7"
    if moi_gio:
        che_do = "moi_gio"
    if tdsc:
        che_do = "tdsc"
    if tdsc_cu:
        che_do = "tdsc_cu"
    if tdsc_heso:
        che_do = "tdsc_heso"
    if tdsc_nn:
        che_do = "tdsc_nn"
    if F_pwr:
        che_do = "F_pwr"
    if tdsc_H:
        che_do = "tdsc_H"
    if ne:
        che_do = "ne"
    if tuong_cu:
        che_do = "tuong_cu"
    if tdsc_wid or F_wid:
        if not (bien_the == "f001" or bien_the.startswith("f001_")):
            raise ValueError("tdsc_wid và F_wid dựng c_V_von theo họ biến thể f001 (phí 0,01%)")
        che_do = "F_wid" if F_wid else "tdsc_wid"
    khoa = (KHOA_B7 if che_do == "phat_b7" else KHOA_TDSC if che_do in TDSC_CHE_DO
            else KHOA if che_do.startswith("luat_") or che_do in ("chinh", "luoi", "phat", "V", "moi_gio")
            else KHOA_F if che_do in ("F", "F_pwr", "F_wid") else KHOA_NE if che_do == "ne" else KHOA_FARM)
    if chi_gop:
        print(f"đã gộp → {out}: {gop(out, khoa)} dòng")
        return
    out.parent.mkdir(parents=True, exist_ok=True)

    m_cu: dict[tuple[str, str], float] = {}

    def doc_da_co(f: Path) -> tuple[set, list | None]:
        s = doc_dong_du(f)
        if not s:
            return set(), None
        rd = csv.DictReader(io.StringIO(s, newline=""))
        thay = set()
        for row in rd:
            thay.add(tuple(row[k] for k in khoa))
            if che_do == "ne":
                m_cu[row["scenario_id"], row["victim_type"]] = float(row["m_LA"])
        ten = rd.fieldnames
        kiem_noi_tiep(f, ten or [], c_V_gop, arb_truoc)
        kiem_co_them(f, ten or [], them_co)
        return thay, ten

    da_co, cot = doc_da_co(out)
    if chia is not None:
        for f in sorted(out.parent.glob(f"{out.stem}_phan*.csv")):
            da_p, cot_p = doc_da_co(f)
            da_co |= da_p
            if f == file_phan(out, chia[0]):
                cot = cot_p or cot
        out = file_phan(out, chia[0])

    def ma(vu, bp, vt, sd, fs, *_, ex=None):
        if che_do == "phat_b7":
            return (vu["id"], bp, vt, str(int(ex["cot"]["bao_phat"])), str(float(ex["cot"]["kappa"])), str(sd))
        if che_do in TDSC_CHE_DO:
            return (vu["id"], bp, vt, str(ex["cot"]["ke_tan_cong"]), str(sd))
        if che_do == "ne":
            return (vu["id"], ex["cot"]["ne"], bp, vt, str(sd))
        if "_m_LA" in vu:
            return (vu["id"], str(vu["_m_LA"]), bp, vt, str(sd))
        return (vu["id"], bp, vt, str(sd)) if fs is None else (vu["id"], str(fs), bp, vt, str(sd))

    viec = danh_sach_viec(che_do, seeds, nhanh, k_muc, bien_the=bien_the, he_so=he_so,
                          co_tuong=None if co_tuong is None else doc_co_tuong(co_tuong, bien_the, c_V_gop, arb_truoc, them_co))
    lech = sorted({(v[0]["id"], v[2]) for v in viec if m_cu.get((v[0]["id"], v[2]), v[0].get("_m_LA")) != v[0].get("_m_LA")})
    if lech:
        raise ValueError(f"{out} đo với m_LA khác cỡ tường đang chọn ở {lech[:6]}, không nối tiếp được. Dùng --out file khác.")
    if che_do in ("tdsc", "F", "F_pwr"):
        viec += [(*v[:1], b, *v[2:5], MOC_GOI_TEN, *v[6:]) for b in MOC_GOI_TEN if b in (bp or ()) and (b != "pwrd15" or che_do != "F")
                 for v in viec if v[1] == "khong"]
    if che_do == "F_pwr":
        viec += [(v[0], b, *v[2:5], BIEN_PHAP_CO_HEP, dict(v[6], cfg={**v[6]["cfg"], "dem_hoi": True})) for b in BIEN_PHAP_CO_HEP
                 if b in (bp or ()) for v in viec if v[1] == "khong"]
    if che_do == "ne" and "tat_thuong" in (bp or ()):
        viec += [(*v[:1], "tat_thuong", *v[2:5], TAT_THUONG, *v[6:]) for v in viec if v[1] == "khong"]
    la = sorted(set(bp or ()) - {v[1] for v in viec})
    if la:
        raise ValueError(f"biện pháp không có trong chế độ {che_do}: {la}")
    if chia is not None:
        i, n = chia
        viec = [v for j, v in enumerate(viec) if (j + j // n) % n == i]
    if bp:
        viec = [v for v in viec if v[1] in bp]
    viec = [v for v in viec if ma(*v[:5], ex=v[6] if len(v) > 6 else None) not in da_co]
    if chia is not None and cot is None and viec:
        dau = next((j for j, v in enumerate(viec) if not (len(v) > 6 and v[6]["cfg"].get("khong_ke_tan_cong"))), 0)
        viec.insert(0, viec.pop(dau))
    print(f"[{che_do}] {len(da_co)} lượt đã có, còn {len(viec)} lượt → {out}")
    t0 = time.time()
    ti_so: dict[str, float] = {}
    cat_dong_cut(out)
    with out.open("a", encoding="utf-8", newline="") as f:
        w = None
        for i, (vu, bp, vt, sd, fs, bang, *ex) in enumerate(viec):
            cfg_them = ex[0]["cfg"] if ex else LUAT[luat][1] if luat else None
            cot_them = ex[0]["cot"] if ex else None
            if arb_truoc:
                cfg_them = {**(cfg_them or {}), COT_ARB_TRUOC: True}
                cot_them = {**(cot_them or {}), COT_ARB_TRUOC: 1}
            if them_co:
                cfg_them = {**(cfg_them or {}), **{co: True for co in them_co}}
                cot_them = {**(cot_them or {}), **{co: 1 for co in them_co}}
            if c_V_gop:
                h = 1.0
                if vt != "omniscient":
                    if vu["id"] not in ti_so:
                        ti_so[vu["id"]] = ti_so_kich_ban({k: v for k, v in vu.items() if k != "_m_LA"}, bien_the, cfg_them)
                    h = ti_so[vu["id"]]
                    cfg_them = {**(cfg_them or {}), COT_C_V_GOP: h}
                cot_them = {**(cot_them or {}), COT_C_V_GOP: h}
            r = dong_ket_qua(vu, bp, vt, sd, fs, bang, bien_the, cfg_them, cot_them)
            if w is None:
                thieu = [k for k in r if cot and k not in cot]
                if thieu and (che_do in TDSC_CHE_DO or "n_hoi" in thieu):
                    raise ValueError(f"{out} đo bằng mã cũ, thiếu cột {thieu[:6]}; nối tiếp sẽ bỏ các cột này. "
                                     "Dùng --out file mới.")
                cot = cot or list(r)
                w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
                if f.tell() == 0:
                    w.writeheader()
            w.writerow(r)
            f.flush()
            if (i + 1) % 200 == 0 or i == len(viec) - 1:
                da = time.time() - t0
                print(f"{i + 1}/{len(viec)} · {da:.0f}s · còn ≈ {da / (i + 1) * (len(viec) - i - 1) / 60:.1f} phút")
    print(f"Xong → {out}")


def main(argv: list[str] | None = None) -> None:
    global M_LA, M_LA_F_PWR, TAU_NN
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--out", default=None)
    ap.add_argument("--nhanh", action="store_true")
    nhom = ap.add_mutually_exclusive_group()
    nhom.add_argument("--farm", action="store_true", help="kẻ tấn công cũng là farmer")
    nhom.add_argument("--k_nho", action="store_true", help="vùng victim lớn k ∈ {0,10; 0,25; 0,45}")
    nhom.add_argument("--luoi", action="store_true", help="lưới (σ, Q) 5 × 5 quanh co_so, bp khong + cap50")
    nhom.add_argument("--phat", action="store_true", help="cải tiến G: phạt rút sớm + hai cách né (BIEN_PHAP_PHAT)")
    nhom.add_argument("--V", action="store_true", help="W15: độ nhạy cách ước V̂ của nạn nhân thích nghi")
    nhom.add_argument("--F", action="store_true", help="cải tiến F: L_A × M_LA, giữ c_V, BIEN_PHAP_F")
    nhom.add_argument("--phat_b7", action="store_true", help="B7: phạt rút sớm + nạn nhân tính phạt + chi phí vốn kappa")
    nhom.add_argument("--moi_gio", action="store_true", help="B8: kẻ tấn công tối ưu lại mỗi giờ (attacker_moi_gio)")
    nhom.add_argument("--tdsc", action="store_true", help="E2 bài TDSC: BIEN_PHAP_TDSC (có PWR), mặc định phí 0,01%%")
    nhom.add_argument("--tdsc_wid", action="store_true", help="E2 bài TDSC, width fee: lưới α × w0 kiểu S3, phí 0,01%%")
    nhom.add_argument("--tdsc_cu", action="store_true", help="E2 bài TDSC, khối tường cũ: vụ hiệu chỉnh × PWR/PWR+D × tồn kho")
    nhom.add_argument("--F_wid", action="store_true",
                      help="phí theo độ rộng với kẻ tấn công chọn cỡ tường: lượt có kẻ tấn công của --tdsc_wid × các cỡ của --F_pwr")
    nhom.add_argument("--tuong_cu", action="store_true",
                      help="E2 bài TDSC, bể đã có tường cũ cùng tick: 30 kịch bản × 6 mức r × 2 kiểu nền (scenarios/tuong_cu.py), nạn nhân thích nghi")
    nhom.add_argument("--tdsc_heso", action="store_true",
                      help="E2 bài TDSC: độ nhạy PWR+D theo hệ số cảnh báo (pwrd15/20/100), cùng ô với --tdsc; ghi file riêng")
    nhom.add_argument("--F_pwr", action="store_true",
                      help="PWR/PWR+D và phạt rút sớm với kẻ tấn công chọn cỡ tường: L_A × m (M_LA_F_PWR), biện pháp khong, pwr, pwrd, pwrd1d, pen168")
    nhom.add_argument("--tdsc_H", action="store_true",
                      help="PWR/PWR+D với H = 336, 504 giờ, cùng ô với --tdsc; ghi file riêng")
    nhom.add_argument("--ne", action="store_true",
                      help="E3 bài TDSC, Table 3: 39 cặp (kiểu né, biện pháp) CAP_NE; ghi file riêng")
    nhom.add_argument("--tdsc_nn", action="store_true",
                      help="E2 bài TDSC: 10 nạn nhân thích nghi, giờ vào theo dữ liệu thật, trần L mỗi ví; ghi file riêng")
    ap.add_argument("--c_V_gop", action="store_true",
                    help="nhân c_V của nạn nhân thích nghi với tỉ số V_gộp/V_farmer đo theo từng kịch bản; file ra thêm đuôi _cVgop")
    ap.add_argument("--arb_truoc", action="store_true",
                    help="cfg arb_truoc_nn: giá bể ra khỏi tick của giá ngoài thì arbitrageur kéo về trước khi nạn nhân nạp; file ra thêm đuôi _at")
    ap.add_argument("--farmer_hai_chieu", action="store_true", help="farmer trả phí cả lượt mua lẫn lượt bán lại (chưa dùng được khi kẻ tấn công cày thưởng); file ra thêm đuôi _2chieu")
    ap.add_argument("--gia_ngoai_luc_xa", action="store_true", help="arbitrageur kéo giá bể về giá ngoài ngay trước lệnh xả; file ra thêm đuôi _gx")
    ap.add_argument("--farmer_khu_hoi", action="store_true", help="farmer bán lại ngay trong bể số token vừa mua (cần --farmer_hai_chieu); file ra thêm đuôi _kh")
    for b in (1, 4, 10):
        ap.add_argument(f"--tu_quay{b}", action="store_true", help=f"kẻ tấn công tự quay {b} lần khối lượng do thưởng tạo ra, trả phí hai lượt; file ra thêm đuôi _tq{b}")
    ap.add_argument("--arb_theo_phi", action="store_true", help="arbitrageur chỉ giao dịch phần có lời sau phí; file ra thêm đuôi _ap")
    ap.add_argument("--victim_chi_nap", action="store_true", help="nạn nhân chỉ nạp thêm, không rút bớt cho tới khi tường rút; file ra thêm đuôi _cn")
    ap.add_argument("--victim_cung_e1", action="store_true", help="nạn nhân theo đường cung co giãn 1 thay cho Lemma 4; file ra thêm đuôi _e1")
    ap.add_argument("--co_tuong", default=None,
                    help="với --ne: CSV lưới --F (có lượt không phòng thủ) đo cùng cờ; mỗi (kịch bản, nạn nhân) dùng m_LA có Δ trung bình lớn nhất trên seed 0–4 khi không phòng thủ, chạy seed 5 trở đi; file ra thêm đuôi _tuchon")
    ap.add_argument("--m_LA", default=None, help="với --F: các cỡ tường cách nhau dấu phẩy thay cho 0.25,0.5,1,2,4; dùng kèm --out khác; với --F_pwr, --F_wid thay cho 0.05,0.1,0.15,0.25,0.5,1")
    ap.add_argument("--bp", default=None, help="chỉ chạy các biện pháp này (cách nhau dấu phẩy) của chế độ đang chọn; chạy lại không có --bp thì làm nốt phần còn lại; --tdsc, --F, --F_pwr, --ne nhận thêm tat_thuong (tắt hẳn thưởng, mốc so; ở --ne chỉ đi với khong_ne)")
    ap.add_argument("--chia", default=None, help="i/n: chạy phần i (0 ≤ i < n) của các lượt còn thiếu, ghi <out>_phan<i>.csv; mở n lệnh song song")
    ap.add_argument("--gop", action="store_true", help="gộp <out> và <out>_phan*.csv vào <out>, bỏ lượt trùng, rồi thoát")
    ap.add_argument("--he_so", default=None, help="với --tdsc_heso: các hệ số cách nhau dấu phẩy (mặc định 1.5,2,10)")
    ap.add_argument("--tau_nn", type=float, default=None, help="B7: giờ nạn nhân dự kiến giữ vị thế (mặc định một cửa sổ = 24); dùng kèm --out khác")
    ap.add_argument("--so_phat_b7", action="store_true", help="B7: in bảng tóm tắt từ tomtat_phat_b7_f001.csv rồi thoát")
    ap.add_argument("--so_moi_gio", action="store_true", help="B8: in bảng so kẻ tấn công moi_gio với cố định rồi thoát")
    ap.add_argument("--luat", choices=sorted(LUAT), default=None,
                    help="B1: luật nạn nhân thích nghi (ewma72 | bo_arb) hoặc quần thể trộn (tron); mặc định phí f001")
    ap.add_argument("--so_luat", choices=sorted(LUAT), default=None, help="B1: in bảng so luật mới với luật cũ rồi thoát")
    ap.add_argument("--k_muc", default=None, help="với --k_nho: các mức k cách nhau dấu phẩy (vd 0.01,0.03,0.05: vùng 4 vụ thật có L_V/L_A 2,3–13); ghi tomtat_knho_rat_*.csv")
    ap.add_argument("--bien_the", default=None, help="biến thể môi trường (scenarios.batch.BIEN_THE); f001 = phí 0,01%%")
    ap.add_argument("--phien", default=None, help="hậu tố file; v5 = thêm L_khac, phí và lợi ròng nạn nhân; mặc định v4, riêng --F trên nền chuẩn là v5")
    them_co_nen(ap, NEN_BSC)
    a = ap.parse_args(argv)
    chuan = dat_nen(ap, a, NEN_BSC, a.F or a.F_pwr or a.ne or a.tdsc or a.tdsc_wid or a.tdsc_H or a.tdsc_heso or a.tdsc_nn or a.F_wid or a.tuong_cu)
    a.phien = a.phien or ("v5" if chuan and a.F else "v4")
    if a.m_LA:
        if not (a.F or a.F_pwr or a.F_wid):
            ap.error("--m_LA chỉ dùng với --F, --F_pwr hoặc --F_wid")
        if a.F_pwr or a.F_wid:
            M_LA_F_PWR = [float(x) for x in a.m_LA.split(",")]
        else:
            M_LA = [float(x) for x in a.m_LA.split(",")]
    if a.co_tuong and not a.ne:
        ap.error("--co_tuong chỉ dùng với --ne")
    if a.chia and a.gop:
        ap.error("--gop không đi cùng --chia")
    chia = None
    if a.chia:
        i, n = (int(x) for x in a.chia.split("/"))
        if not 0 <= i < n:
            ap.error("--chia i/n cần 0 ≤ i < n")
        chia = (i, n)
    if a.so_luat:
        import pandas as pd
        pd.set_option("display.width", 250, "display.max_columns", 30)
        print(so_luat(a.so_luat).round(2)[["luat", "victim", "bp", "n_cap", "tk_goc", "tk_bp", "hieu", "hieu_lo", "hieu_hi",
                                         "pct", "pct_lo", "pct_hi", "pct_trung_vi"]].to_string(index=False))
        raise SystemExit
    if a.so_phat_b7:
        import pandas as pd
        pd.set_option("display.width", 300, "display.max_columns", 60)
        t = tom_tat_phat_b7().round(2)
        print(t[["victim", "bp", "bao_phat", "kappa", "n", "phat_tuong", "phat_nan_nhan", "giu_pct", "loi_goc_pct",
                 "loi_rong_hieu", "loi_rong_lo", "loi_rong_hi", "loi_rong_pct", "rb_loi_rong_hieu", "rb_loi_rong_pct",
                 "nn_net_hieu", "nn_net_lo", "nn_net_hi", "rb_nn_net_hieu", "cu_pct_loi", "cu_hieu_nn_net"]].to_string(index=False))
        raise SystemExit
    if a.so_moi_gio:
        import pandas as pd
        pd.set_option("display.width", 300, "display.max_columns", 60)
        print(so_moi_gio().round(2)[["attacker", "victim", "bp", "n_cap", "tk_goc", "tk_bp", "hieu", "hieu_lo", "hieu_hi",
                                     "pct", "pct_lo", "pct_hi", "pct_trung_vi", "t_rut_tv", "mu_tv", "n_chinh_tb"]]
              .to_string(index=False))
        raise SystemExit
    if a.bien_the is None:
        a.bien_the = "f001" if (a.luat or a.phat_b7 or a.moi_gio or a.tdsc or a.tdsc_wid or a.tdsc_cu
                                or a.tdsc_heso or a.tdsc_nn or a.F_pwr or a.tdsc_H or a.ne or a.F_wid or a.tuong_cu) else "goc"
    k_muc = [float(x) for x in a.k_muc.split(",")] if a.k_muc else None
    che = ("farm_" if a.farm else ("knho_rat_" if k_muc else "knho_") if a.k_nho else "luoi_" if a.luoi else "phat_" if a.phat
           else "F_" if a.F else "V_" if a.V else "")
    bt = "" if a.bien_the == "goc" else f"{a.bien_the}_"
    mac_dinh = (f"ket_qua/gd2/tomtat_luat_{a.luat}_{bt[:-1] or 'goc'}.csv" if a.luat
                else f"ket_qua/gd2/tomtat_phat_b7_{bt[:-1] or 'goc'}.csv" if a.phat_b7
                else f"ket_qua/gd2/tomtat_moi_gio_{bt[:-1] or 'goc'}.csv" if a.moi_gio
                else f"ket_qua/gd2/tomtat_tdsc_{bt[:-1] or 'goc'}.csv" if a.tdsc
                else f"ket_qua/gd2/tomtat_tdsc_wid_{bt[:-1] or 'goc'}.csv" if a.tdsc_wid
                else f"ket_qua/gd2/tomtat_tdsc_cu_{bt[:-1] or 'goc'}.csv" if a.tdsc_cu
                else f"ket_qua/gd2/tomtat_Fwid_{bt[:-1] or 'goc'}.csv" if a.F_wid
                else f"ket_qua/gd2/tomtat_tuong_cu_{bt[:-1] or 'goc'}.csv" if a.tuong_cu
                else file_tdsc_heso(a.bien_the) if a.tdsc_heso
                else file_tdsc_nn(a.bien_the) if a.tdsc_nn
                else f"ket_qua/gd2/tomtat_Fpwr_{bt[:-1] or 'goc'}.csv" if a.F_pwr
                else f"ket_qua/gd2/tomtat_tdsc_H_{bt[:-1] or 'goc'}.csv" if a.tdsc_H
                else f"ket_qua/gd2/tomtat_ne_{bt[:-1] or 'goc'}.csv" if a.ne
                else f"ket_qua/gd2/tomtat_{che}{bt}{a.phien}.csv")
    if a.c_V_gop:
        mac_dinh = mac_dinh.replace(".csv", "_cVgop.csv")
    if a.arb_truoc:
        mac_dinh = mac_dinh.replace(".csv", "_at.csv")
    them_co = tuple(co for co in CO_THEM if getattr(a, co))
    for co in them_co:
        mac_dinh = mac_dinh.replace(".csv", f"{CO_THEM[co]}.csv")
    if a.co_tuong:
        mac_dinh = mac_dinh.replace(".csv", "_tuchon.csv")
    TAU_NN = a.tau_nn
    out = a.out or (mac_dinh.replace(".csv", "_nhanh.csv") if a.nhanh else mac_dinh)
    chay(a.seeds, Path(out), a.nhanh, a.farm, a.k_nho, a.luoi, a.bien_the, a.phat, a.F, a.V, k_muc, a.luat, a.phat_b7, a.moi_gio, a.tdsc,
         a.tdsc_wid, a.tdsc_cu, a.tdsc_heso, [float(x) for x in a.he_so.split(",")] if a.he_so else None, a.tdsc_nn,
         a.c_V_gop, F_pwr=a.F_pwr, tdsc_H=a.tdsc_H, chia=chia, chi_gop=a.gop, arb_truoc=a.arb_truoc,
         bp=[b.strip() for b in a.bp.split(",") if b.strip()] if a.bp else None, ne=a.ne,
         co_tuong=Path(a.co_tuong) if a.co_tuong else None, them_co=them_co, F_wid=a.F_wid, tuong_cu=a.tuong_cu)


if __name__ == "__main__":
    main()

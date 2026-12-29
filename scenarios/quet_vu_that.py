from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import math
import time
import warnings
from functools import lru_cache
from pathlib import Path

import pandas as pd

from scenarios.nen_chuan import NEN_VU, dat_nen, them_co_nen
from engine import MAX_TICK, MIN_TICK
from scenarios.ghi_csv import cat_dong_cut, doc_dong_du
from scenarios.hieu_chinh_V import doc_h, ghi_h
from scenarios.quet_gd2 import (BIEN_PHAP, BIEN_PHAP_TDSC, BIEN_PHAP_TDSC_H, COT_ARB_TRUOC, COT_C_V_GOP, dong_ket_qua, file_phan, kiem_noi_tiep,
                                ti_so_kich_ban)

GOC = Path("ket_qua/that")
L_A_MP = 4e8
BP_VU = {k: BIEN_PHAP[k] for k in ("khong", "cap50", "cap25", "cap05", "delay168", "warn15", "warn40", "dyncap")}
BP_VU_PWR = {**BP_VU, **{k: BIEN_PHAP_TDSC[k] for k in ("pwr", "pwrd", "pwrd1d")}}
BP_VU_PWR_H = {**BP_VU_PWR, **BIEN_PHAP_TDSC_H, "tat_thuong": {"name": "cap", "ty_le": 0.0}}
CFG_PWR = {"bg_tuoi_dau": 720, "pwr_bong": True}
KHOA = ["scenario_id", "bp", "victim_type", "seed"]
SAP_MAX = 0.95
FILE_MANH = Path(__file__).resolve().parents[1] / "ket_qua" / "that" / "phan_ung_lp" / "manh_tuong.csv"
FILE_NEN = FILE_MANH.with_name("nen_luc_rut.json")
FILE_L_TRUOC = FILE_MANH.with_name("L_truoc_tuong.json")
NN_DONG_BANG = {"p": 0.0, "d": 0, "dong_bang": True}
KHAC = ("mac_dinh", "mot_chieu")
PHAN_TUONG_MIN = 0.2
NGOAI_MIN = 0.05
S_MIN = 1e-3
MOI = 0.01
SUC_CHUA_VONG = 0.6e-5
VONG_MAX = 300
DU_KHO = 5.0
DAT_THEO_LU = {"het_thanh_khoan": "toi_gioi_han", "gioi_han_gia": 0.05, "_ba_gia": True}


def tuong_theo_manh(manh: list[tuple[int, int, float]], giu: int, t_m: int) -> dict:
    """Cấu hình để tường đi đúng đường đo được: mảnh (tuổi nạp, tuổi rút, tỉ lệ) tính lùi từ giờ rút t_m + giu, tuổi rút 0 là còn
    đứng tới lúc rút. Vụ mà giờ đầu không còn mảnh nào thì có lô mồi (`MOI` cỡ tường) đứng tới khi mảnh đầu tới: từ giờ
    t_m tick tường đã định và giá ngoài đứng yên, nạn nhân nạp cùng tick."""
    t_0, con, quay = t_m + giu, {}, []
    dau = max(a for a, _, _ in manh)
    if dau < giu:
        quay.append([t_m, t_0 - dau, MOI])
    for a, b, x in sorted(manh, reverse=True):
        if b == 0:
            con[t_0 - a] = con.get(t_0 - a, 0.0) + float(x)
        else:
            quay.append([int(t_0 - a), int(t_0 - b), float(x)])
    return {"wall_schedule": [[int(t), x] for t, x in sorted(con.items())], "tuong_quay_vong": quay}


@lru_cache(maxsize=4)
def vu_con_tuong(moc: str = "") -> tuple[dict, ...]:
    """Các vụ thật có người kẹt mà ngay trước lúc rút hẳn, tường còn ít nhất 1/5 tổng L của tường và nạn nhân (8 vụ; vụ 2 còn
    17%, vụ 26 không có tường, vụ 6, 14, 15, 27 không ai kẹt hoặc chỉ kẹt dưới 1/1000 tường). Tính cả nền ở tick tường thì vụ 8 còn
    19%. giu: giờ từ lần nạp đầu tới lúc rút hẳn; tre: giờ từ lúc rút hẳn tới khi giá rời tick; s = L nạn nhân / L tường và L_tuong đo
    ngay trước lúc rút hẳn (phan_ung_lp/do_manh_tuong.py). Lúc rút hẳn là lần cuối tường xuống dưới 1/5 độ dày lúc t_0; đổi ngưỡng này trong
    0,1–0,3 thì bảy vụ giữ nguyên s, riêng vụ 22 (rút dần) từ 2,80 xuống 0,58. moc: "" chốt nạn nhân lúc giá rời tick,
    "_tb" lúc giá thủng, "_v2" lúc giá rời hẳn, từ 10 phút trở lên (do_moc_roi.py; chỉ có 8 vụ này). Bản _v2 có trễ xả thì s đo ở đúng lúc giá rời
    (cột s_roi), vì nạn nhân còn nạp thêm sau khi tường rút."""
    d = pd.read_csv(FILE_MANH.with_name(f"{FILE_MANH.stem}{moc}.csv"))
    d = d[(d.s_rut >= S_MIN) & (1 / (1 + d.s_rut) >= PHAN_TUONG_MIN)]
    s = d.s_rut.where(d.tre_xa == 0, d.s_roi) if "s_roi" in d else d.s_rut
    return tuple(dict(vu=int(vu), vu_id=g.vu_id.iloc[0], giu=int(g.gio_giu.iloc[0]), s=float(s[g.index[0]]),
                      tre=int(g.tre_xa.iloc[0]), L_tuong=float(g.L_tuong.iloc[0]),
                      manh=tuple((int(a), int(b), float(x)) for a, b, x in zip(g.tuoi_nap, g.tuoi_rut, g.ti_le)))
                 for vu, g in d.groupby("vu"))


def _kiem_tuong_that(out, cot: list | None, tuong_that: bool) -> None:
    if cot is not None and ("tuong_that" in cot) != tuong_that:
        raise ValueError(f"{out} đo với tuong_that = {not tuong_that}, không nối tiếp được. Dùng --out file khác.")


def _kiem_khac(out, cot: list | None, khac: str) -> None:
    if cot is not None and ("khac_mot_chieu" in cot) != (khac == "mot_chieu"):
        raise ValueError(f"{out} đo với cách tính khối lượng không nhạy thưởng khác {khac}, không nối tiếp được. Dùng --out file khác.")


def _kiem_theo_lu(out, cot: list | None, theo_lu: bool) -> None:
    if cot is not None and ("theo_lu" in cot) != theo_lu:
        raise ValueError(f"{out} đo với theo_lu = {not theo_lu}, không nối tiếp được. Dùng --out file khác.")


def _kiem_dong_sau(out, cot: list | None, dong_sau: bool) -> None:
    if cot is not None and ("dong_sau" in cot) != dong_sau:
        raise ValueError(f"{out} đo với dong_sau = {not dong_sau}, không nối tiếp được. Dùng --out file khác.")


def _kiem_co(out, cot: list | None, ten: str, bat: bool) -> None:
    if cot is not None and (ten in cot) != bat:
        raise ValueError(f"{out} đo với {ten} = {not bat}, không nối tiếp được. Dùng --out file khác.")


def _kiem_pwr(out, cot: list | None, pwr: bool) -> None:
    if cot is not None and ("pwr" in cot) != pwr:
        raise ValueError(f"{out} đo với pwr = {not pwr}, không nối tiếp được. Dùng --out file khác.")


BIEN_THE_THUONG = {False: "f001", True: "f001_s5"}


def ten_file(min_: bool = False, tham_so: str = "cu", c_V_gop: bool = False, theo_lu: bool = False,
             dong_sau: bool = False, pwr: bool = False, nhanh: bool = False, tuong_that: bool = False, khac: str = "mac_dinh",
             moc_ben: bool = False, nen_truoc: bool = False, hai_chieu: bool = False, thuong_5: bool = False, gia_xa: bool = False) -> str:
    return ("kich_ban_vu" + ("_min" if min_ else "") + THAM_SO[tham_so][0] + ("_cVgop" if c_V_gop else "") + ("_lu" if theo_lu else "")
            + ("_dong" if dong_sau else "") + ("_pwr" if pwr else "") + ("_tuong" if tuong_that else "")
            + ("_1chieu" if khac == "mot_chieu" else "") + ("_v2" if moc_ben and nen_truoc else "_ben" if moc_ben else "_truoc" if nen_truoc else "")
            + ("_2chieu" if hai_chieu else "") + ("_s5" if thuong_5 else "") + ("_gx" if gia_xa else "") + ("_nhanh" if nhanh else "") + ".csv")


class _DanhSachKhongSaoChep(list):
    def __deepcopy__(self, memo):
        return self


class _TuDienKhongSaoChep(dict):
    def __deepcopy__(self, memo):
        return self


@contextlib.contextmanager
def chay_nhe_meta():
    """Chỉ để chạy nhanh: pandas deepcopy df.attrs ở mỗi phép lọc; với pwrd, meta["pld_bao_dong"] có hàng chục nghìn bộ
    (mỗi tick bị báo động một bộ) và với pwr/pwrd, meta["pwr_ghi"] có một bộ (t, seq, e) cho mỗi swap của farmer, nên mỗi
    lượt mất hàng phút (pwr: 90% thời gian). Bọc hai cấu trúc đó để deepcopy trả chính nó (chỉ đọc), không đổi số liệu.
    Đặt lại run_frame của quet_gd2 khi thoát."""
    import scenarios.quet_gd2 as g
    goc = g.run_frame

    def nhe(cfg, seed):
        df = goc(cfg, seed)
        m = df.attrs["meta"]
        if m.get("pld_bao_dong") is not None:
            m["pld_bao_dong"] = _DanhSachKhongSaoChep(m["pld_bao_dong"])
        if m.get("pwr_ghi") is not None:
            m["pwr_ghi"] = _TuDienKhongSaoChep(m["pwr_ghi"])
        return df

    g.run_frame = nhe
    try:
        yield
    finally:
        g.run_frame = goc


def dong_cua_vu(id_vu: str, f: Path | None = None) -> list[list[float]]:
    """Giao dịch thật trong một giờ sau cú sập của vụ (metrics/dong_sau_sap.py). Giá chặn dưới ở đáy của cú xả mô phỏng
    (−95%), để lúc phát lại bể không phải đi xuyên lớp thanh khoản nằm dưới đáy đó."""
    f = GOC / "dong_sau_sap.json" if f is None else Path(f)
    d = json.loads(f.read_text(encoding="utf-8"))
    if id_vu[3:] not in d:
        raise ValueError(f"dong_sau_sap chưa đo cho vụ {id_vu}; chạy python -m metrics.dong_sau_sap")
    return [[max(r, 1 - SAP_MAX), y] for r, y in d[id_vu[3:]]["o"]]


def nen_va_khoi_luong(cfg: dict, nen: dict, s: float) -> dict:
    """Các khóa của một vụ `tuong_that` theo số đo lúc rút: nền ngoài tick tường (phần rút cùng tường có giờ rút t_0), từng lô nền phủ tick
    tường với giờ nạp và giờ rút thật, k tính cả các lô còn đứng ngay trước lúc rút, và khối lượng không nhạy thưởng. Lệnh nền ngẫu
    nhiên có sẵn (bg_rate lệnh mỗi giờ, cỡ bg_size) tính vào khối lượng đó, phần còn thiếu là V_nen."""
    from scenarios.run import nap_config
    L_A, t_0 = cfg["L_A"], cfg["t_0"]
    b0 = sum(x for *_, vao, ra, x in nen["manh"] if vao < 0 and (ra is None or ra >= 0))
    vt = vi_the_nen(nen["mep"], nen["nen_xa"], nen["nen_kia"], L_A)
    vt += [[*v, t_0] for v in vi_the_nen(nen["mep"], nen["rut_xa"], nen["rut_kia"], L_A)]
    vt += [[lo, hi, x * L_A, None if ra is None else t_0 + ra, t_0 + vao] for lo, hi, vao, ra, x in nen["manh"]]
    khac, moi_co = nen["khac_24h"] * L_A, 12 * nap_config("co_so")["bg_rate"] * math.exp(0.125)
    co = min(cfg["bg_size"], khac / moi_co)
    ra = dict(bg_vi_the=vt, k=(1 + b0) / (s + 1 + b0) ** 2, bg_size=co, V_nen=max(khac - moi_co * co, 0.0))
    Q = nen["farm_24h"] * L_A
    n = math.ceil((Q + ra["V_nen"]) / 24 / (3 * SUC_CHUA_VONG * L_A))
    return dict(ra, buoc_con=min(max(n, 1), VONG_MAX), Q=Q / 3, farm_phu=1.0)


def _z(tick: float) -> float:
    return 1.0001 ** (tick / 2)


def vi_the_nen(mep: list[int], nen_xa: list[float], nen_kia: list[float], L_A: float = L_A_MP) -> list[list[float]]:
    vt = []
    for i in range(len(mep) - 1):
        lo, hi = mep[i], min(mep[i + 1], MAX_TICK)
        vt.append([max(-hi, MIN_TICK), -lo, nen_xa[i] * L_A])
        vt.append([lo, hi, nen_kia[i] * L_A])
    return [v for v in vt if v[2] > 0 and v[0] < v[1]]


def kho_xa(sap: float, k: float, vt: list[list[float]], L_A: float = L_A_MP) -> float:
    dich = math.log(1 + max(sap, -SAP_MAX)) / math.log(1.0001)
    doan = [(lo, hi, L) for lo, hi, L in vt] + [(0, 1, L_A * (1 / math.sqrt(k) - 1))]
    tong = 0.0
    for lo, hi, L in doan:
        a, b = max(lo, dich), min(hi, 1.0)
        if b > a:
            tong += L * (1 / _z(a) - 1 / _z(b))
    return tong


@lru_cache(maxsize=4)
def nen_luc_rut(moc: str = "") -> dict[str, dict]:
    """Nền và khối lượng quanh tường đo ở lúc rút, đơn vị L tường lúc rút (phan_ung_lp/do_nen_luc_rut.py); moc như `vu_con_tuong`."""
    return json.loads(FILE_NEN.with_name(f"{FILE_NEN.stem}{moc}.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def L_truoc_tuong() -> dict[str, list[float]]:
    """L ở tick giá hiện tại cuối từng giờ trong 48 giờ trước khi dựng tường, đơn vị L tường lúc rút (phan_ung_lp/do_L_truoc_tuong.py)."""
    return {v: r["vi_the"] for v, r in json.loads(FILE_L_TRUOC.read_text(encoding="utf-8")).items()}


def L_giu_ngoai(vu_id: str) -> list[float | None] | None:
    """L ở tick giá thật đang đứng, từng giờ tường đứng mà giá nằm ngoài tick tường (giờ khác: None). Chỉ có ở vụ mà các giờ đó từ NGOAI_MIN trở
    lên (vụ 16: 68%, vụ 23: 12%; sáu vụ kia 0–3 giờ)."""
    do = json.loads(FILE_L_TRUOC.read_text(encoding="utf-8"))[vu_id]["giu_ngoai"]
    return do if sum(x is not None for x in do) >= NGOAI_MIN * len(do) else None


def bu_luc_giu(do: list[float | None], manh: list[tuple[int, int, float]], giu: int) -> list[float]:
    """L (đơn vị tường) phải thêm vào tick tường ở cuối từng giờ tường đứng để tổng với phần tường còn đứng bằng số đo; giờ giá ở tick tường thì 0."""
    dung = [sum(x for a, b, x in manh if giu - a <= h < giu - b) for h in range(giu)]
    return [0.0 if x is None else max(x - w, 0.0) for x, w in zip(do, dung)]


def lop_theo_gio(vt: list[list], do: dict[int, float], L_A: float) -> list[list]:
    """Lô nền một tick để cuối giờ h tổng nền phủ tick tường bằng do[h]·L_A; nền sẵn có (vt) dày hơn thì giữ. Lớp của giờ h rút ở cuối giờ h + 1."""
    them = []
    for h, x in do.items():
        co = 0.0
        for lo, hi, L, *gio in vt:
            ra, vao = (gio + [None, None])[:2]
            if lo <= 0 < hi and (vao is None or vao <= h) and (ra is None or ra > h):
                co += L
        if x * L_A > co:
            them.append([0, 1, x * L_A - co, h + 1, h])
    return them


def lop_truoc_tuong(vt: list[list], do: list[float], t_m: int, L_A: float) -> list[list]:
    """Lô nền một tick thêm vào `bg_vi_the` để cuối mỗi giờ h < t_m tổng L phủ tick tường đúng bằng do[h]·L_A. Chỉ bù phần nền có sẵn (vt)
    còn thiếu; nền dày hơn số đo thì giữ. Lớp của giờ h rút ở cuối giờ h + 1, nên từ t_m trở đi nền như cũ."""
    return lop_theo_gio(vt, dict(enumerate(do[-t_m:])), L_A)


def cau_hinh_vu(r, nen: dict, min_: bool = False, cot_giu: str = "gio_tuong") -> dict:
    vt = vi_the_nen(nen["mep"], nen["nen_xa"], nen["nen_kia"]) + [[lo, hi, x * L_A_MP] for lo, hi, _, ra, x in nen.get("manh", []) if ra is None]
    gan = [(hi - lo, L) for lo, hi, L in vt if -1000 <= lo and hi <= 1000]
    L_gan = sum(w * L for w, L in gan) / max(sum(w for w, _ in gan), 1)
    giu = int(min(max(round(getattr(r, cot_giu)), 24), 336))
    b0 = sum(L for lo, hi, L in vt if lo <= 0 < hi) / L_A_MP
    lv = 1 / math.sqrt(float(r.k)) - 1
    k_mp = (1 + b0) / (lv + 1 + b0) ** 2
    cfg = {"id": f"VU_{r.vu_id}", "k": k_mp, "k_that": float(r.k), "L_A": L_A_MP, "bg_vi_the": vt, "bg_band": None, "bg_tail": 0.0,
            "bg_size": max(500 * L_gan / 2e5, 1e-3), "vol_pre": 0.0,
            "attacker_inventory": DU_KHO * kho_xa(float(r.sap_400), float(r.k), vt),
            "c_A": 1.0, "c_A_ty_le": (1 + max(float(r.sap_400), -SAP_MAX)) * (1 - 1e-4), "dump_steps": 1,
            "t_m": 48, "wall_schedule": [[48, 1.0]], "t_0": 48 + giu, "steps": 48 + giu + 72,
            "victim_delay": int(min(30, max(1, giu // 4)))}
    if min_ and float(r.farm_24h) > 0:
        Q = float(r.farm_24h) * L_A_MP / 3
        suc_chua = SUC_CHUA_VONG * L_A_MP
        n = int(min(max(math.ceil(Q / 24 / suc_chua), 1), VONG_MAX))
        Q_mp = min(Q, n * 24 * suc_chua)
        cfg.update(Q=Q_mp, buoc_con=n, farm_phu=Q_mp / Q)
    return cfg


BO_VU = {"cu": ["tham_so_vu"], "moi": ["tham_so_vu_moi"], "tat_ca": ["tham_so_vu", "tham_so_vu_moi"]}
THAM_SO = {"cu": ("", "gio_tuong"), "swap": ("_swap", "gio_giu")}


def danh_sach_vu(k_max: float = 0.99, min_: bool = False, bo_vu: str = "cu", goc: Path | None = None,
                 tham_so: str = "cu", tuong_that: bool = False, khac: str = "mac_dinh",
                 moc_ben: bool = False, nen_truoc: bool = False) -> list[dict]:
    """bo_vu: cu = 29 vụ Lu (tham_so_vu.csv, mặc định), moi = 12 vụ mới từ subgraph (tham_so_vu_moi.csv), tat_ca.
    tham_so: cu = giá gốc theo block, giữ tường tới t_b (mặc định); swap = bộ file _swap, giữ tường tới t_0 (gio_giu).
    tuong_that: chỉ các vụ còn tường lúc rút (`vu_con_tuong`, khi đó k_max không dùng), tường đi đúng đường đo được từ t_m
    tới lúc rút hẳn thay vì đủ cỡ từ giờ đầu, k, nền và khối lượng đo ngay trước lúc rút (bảng gốc đo ở lúc sập, khi tường đã
    rút; xem `nen_luc_rut`), xả trễ như trên chuỗi, giờ giữ không kẹp. L_A của mô phỏng khi đó là tường lúc rút, nên dòng sau sập nhân với
    ti_L_A = L_A của bảng / tường; `chay` khi đó bật arb_truoc_nn (lúc tường còn mỏng farmer đẩy giá khỏi tick, nạn nhân không nạp thêm được) và đo tỉ
    số c_V gộp ở cùng giờ rút.
    khac (chỉ khi tuong_that): mac_dinh = ví không có dạng cày là không nhạy thưởng; mot_chieu = chỉ ví mua hoặc bán một chiều, mọi ví hai
    chiều coi là ví cày (cận dưới của khối lượng không nhạy thưởng).
    moc_ben (chỉ khi tuong_that): số đo lúc rút tính theo lần giá rời tick kéo dài từ 10 phút, thay cho lần rời đầu của Lu; đổi vụ 7, 21, 22.
    nen_truoc (chỉ khi tuong_that): 48 giờ trước khi dựng tường, tick tường dày đúng như bể thật (`lop_truoc_tuong`) thay vì gần như trống; ở vụ 16 và 23, cả
    những giờ sau đó mà giá thật nằm ở tick khác (`L_giu_ngoai`)."""
    if khac not in KHAC or khac != "mac_dinh" and not tuong_that:
        raise ValueError(f"khac không hợp lệ: {khac} (chọn {KHAC}; mot_chieu cần tuong_that)")
    if tuong_that and tham_so != "swap":
        raise ValueError("tuong_that cần tham_so = swap (giữ tường tới t_0, đúng lúc đo đường tường)")
    if tuong_that and not min_:
        raise ValueError("tuong_that cần min_ (khối lượng thật bằng nhiều lần sức chứa của tick mỗi giờ, phải chia thành nhiều vòng)")
    if (moc_ben or nen_truoc) and not tuong_that:
        raise ValueError("moc_ben và nen_truoc cần tuong_that")
    moc = "_v2" if moc_ben else ""
    con = {x["vu_id"]: x for x in vu_con_tuong(moc)} if tuong_that else {}
    if bo_vu not in BO_VU:
        raise ValueError(f"bo_vu không hợp lệ: {bo_vu}")
    if tham_so not in THAM_SO:
        raise ValueError(f"tham_so không hợp lệ: {tham_so}")
    duoi, cot_giu = THAM_SO[tham_so]
    goc = GOC if goc is None else Path(goc)
    ds = []
    for ten in (t + duoi for t in BO_VU[bo_vu]):
        b = pd.read_csv(goc / f"{ten}.csv")
        nen = json.loads((goc / f"{ten}_nen.json").read_text(encoding="utf-8"))
        if tuong_that:
            b = b[b.vu_id.isin(con)].assign(k=lambda x: [1 / (1 + con[v]["s"]) ** 2 for v in x.vu_id])
        b = b[(b["k"] < (k_max if not tuong_that else 1)) & (b["sap_400"] < 0)]
        for r in b.itertuples(index=False):
            n, ti = nen[r.vu_id], 1.0
            if tuong_that:
                ti = float(r.L_A) / con[r.vu_id]["L_tuong"]
                n = nen_luc_rut(moc)[r.vu_id]
                if khac == "mot_chieu":
                    n = dict(n, farm_24h=n["farm_24h"] + n["khac_24h"] - n["mot_chieu_24h"], khac_24h=n["mot_chieu_24h"])
                r = r._replace(farm_24h=n["farm_24h"])
            c = cau_hinh_vu(r, n, min_, cot_giu)
            gc = getattr(r, "ghi_chu", "")
            c["ghi_chu"] = gc if isinstance(gc, str) else ""
            if tuong_that:
                x, t_m = con[r.vu_id], c["t_m"]
                c["ti_L_A"] = ti
                c.update(tuong_theo_manh(x["manh"], x["giu"], t_m), t_0=t_m + x["giu"], tre_xa=x["tre"],
                         steps=t_m + x["giu"] + x["tre"] + 72, victim_delay=int(min(30, max(1, x["giu"] // 4))))
                c.update(nen_va_khoi_luong(c, n, x["s"]))
                if nen_truoc:
                    vt, ngoai = c["bg_vi_the"], L_giu_ngoai(r.vu_id)
                    bu = {} if ngoai is None else {t_m + h: b for h, b in enumerate(bu_luc_giu(ngoai, x["manh"], x["giu"])) if b > 0}
                    c["bg_vi_the"] = vt + lop_truoc_tuong(vt, L_truoc_tuong()[r.vu_id], t_m, c["L_A"]) + lop_theo_gio(vt, bu, c["L_A"])
            ds.append(c)
    return ds


def _doc_da_co(f: Path) -> tuple[set, list | None]:
    s = doc_dong_du(f)
    if not s:
        return set(), None
    rd = csv.DictReader(io.StringIO(s, newline=""))
    return {tuple(row[k] for k in KHOA) for row in rd}, rd.fieldnames


def gop(out: Path) -> int:
    ds = [out] if out.exists() else []
    ds += sorted(out.parent.glob(f"{out.stem}_phan*.csv"))
    nd = [s for s in map(doc_dong_du, ds) if s]
    d = pd.concat([pd.read_csv(io.StringIO(s)) for s in nd], ignore_index=True).drop_duplicates(KHOA)
    d.to_csv(out, index=False)
    return len(d)


def chon_bien_phap(bang: dict, bp: list[str] | None, pwr: bool, mac_dinh: dict | None = None) -> list[str]:
    """Danh sách biện pháp cần chạy: mặc định mọi biện pháp của `mac_dinh` (không nêu thì của bảng); có `bp` thì đúng các
    tên đó trong bảng (giữ thứ tự, bỏ trùng). Tên pwr*, pwrd* chỉ có khi bật --pwr; pwr336, pwr504, pwrd336, pwrd504 chỉ
    chạy khi nêu trong `bp`."""
    if bp is None:
        return list(bang if mac_dinh is None else mac_dinh)
    la = [b for b in bp if b not in bang]
    if la:
        goi_y = " (pwr, pwrd, pwrd1d, pwr336, pwr504, pwrd336, pwrd504 cần thêm --pwr)" if not pwr and any(b in BP_VU_PWR_H for b in la) else ""
        raise ValueError(f"biện pháp không có: {la}; chọn trong {list(bang)}{goi_y}")
    return list(dict.fromkeys(bp))


def danh_sach_luot(seeds: int, nhanh: bool = False, k_max: float = 1.01, min_: bool = False, tham_so: str = "cu",
                   pwr: bool = False, bp: list[str] | None = None, tuong_that: bool = False,
                   khac: str = "mac_dinh", moc_ben: bool = False, nen_truoc: bool = False) -> tuple[list[dict], list[tuple]]:
    """Các vụ và mọi lượt (vụ, biện pháp, loại nạn nhân, seed) của một cấu hình, thứ tự cố định, chưa trừ lượt đã có.
    --chia cắt trên danh sách này nên các phần không đổi khi bị ngắt rồi chạy tiếp."""
    them = {} if tham_so == "cu" else {"tham_so": tham_so}
    if tuong_that:
        them.update(tuong_that=True, khac=khac)
    them.update({k: True for k, x in (("moc_ben", moc_ben), ("nen_truoc", nen_truoc)) if x})
    bps = chon_bien_phap(BP_VU_PWR_H if pwr else BP_VU, bp, pwr, BP_VU_PWR if pwr else BP_VU)
    ds = danh_sach_vu(k_max, min_, **them)
    if nhanh:
        ds, bps, seeds = ds[:2], bps[:2], 1
    return ds, [(vu, b, vt, sd) for vu in ds for b in bps for vt in ("omniscient", "adaptive") for sd in range(seeds)]


def _khoa_luot(luot: tuple) -> tuple:
    vu, bp, vt, sd = luot
    return vu["id"], bp, vt, str(sd)


def dem_thieu(out: Path, seeds: int, **cau_hinh) -> tuple[int, int, int, int]:
    """(số lượt chưa có trong out, số lượt, số vụ, số seed của danh sách đầy đủ). Số seed lấy mức lớn hơn giữa
    `seeds` và file, để quên --seeds lúc gộp không làm con số thiếu nhỏ đi."""
    da_co, _ = _doc_da_co(out)
    seeds = max([seeds, *(int(k[3]) + 1 for k in da_co)])
    ds, viec = danh_sach_luot(seeds, **cau_hinh)
    return sum(_khoa_luot(v) not in da_co for v in viec), len(viec), len(ds), len({v[3] for v in viec})


def cfg_chung(vu: dict, engine: str, theo_lu: bool, dong_sau: bool, pwr: bool, tuong_that: bool, hai_chieu: bool = False,
              gia_xa: bool = False) -> dict:
    """cfg thêm giống nhau ở mọi biện pháp và loại nạn nhân của một vụ."""
    return {"engine": engine, **(DAT_THEO_LU if theo_lu else {}), **(CFG_PWR if pwr else {}),
            **({"farmer_hai_chieu": True} if hai_chieu else {}), **({"gia_ngoai_luc_xa": True} if gia_xa else {}),
            **({"arb_truoc_nn": True, "do_V_luc_rut": True, "victim_phan_ung": NN_DONG_BANG} if tuong_that else {}),
            **({"dong_sau_sap": [[r, y * vu.get("ti_L_A", 1.0)] for r, y in dong_cua_vu(vu["id"])]} if dong_sau else {})}


def chay(seeds: int, out: Path, nhanh: bool = False, k_max: float = 1.01, min_: bool = False,
         phan: tuple[int, int] | None = None, engine: str = "int_nhanh",
         tham_so: str = "cu", c_V_gop: bool = False, theo_lu: bool = False, dong_sau: bool = False,
         pwr: bool = False, bp: list[str] | None = None, tuong_that: bool = False, khac: str = "mac_dinh",
         moc_ben: bool = False, nen_truoc: bool = False, hai_chieu: bool = False, thuong_5: bool = False, gia_xa: bool = False) -> None:
    if dong_sau and not theo_lu:
        raise ValueError("--dong_sau cần đi cùng --theo_lu (bể cạn thì giá phải chạy tới giới hạn lệnh)")
    warnings.filterwarnings("ignore")
    bang = BP_VU_PWR_H if pwr else BP_VU
    ds, viec = danh_sach_luot(seeds, nhanh, k_max, min_, tham_so, pwr, bp, tuong_that, khac, moc_ben, nen_truoc)
    ban = {"moc_ben": moc_ben, "nen_truoc": nen_truoc, "farmer_hai_chieu": hai_chieu, "thuong_5_phi": thuong_5, "gia_ngoai_luc_xa": gia_xa}
    bien_the = BIEN_THE_THUONG[thuong_5]
    if tuong_that:
        from scenarios.quet_tn_that import luot_kem_doi_chung

    def doc(f: Path) -> tuple[set, list | None]:
        thay, ten = _doc_da_co(f)
        kiem_noi_tiep(f, ten, c_V_gop, tuong_that)
        _kiem_theo_lu(f, ten, theo_lu)
        _kiem_dong_sau(f, ten, dong_sau)
        _kiem_pwr(f, ten, pwr)
        _kiem_tuong_that(f, ten, tuong_that)
        _kiem_khac(f, ten, khac)
        for co, bat in ban.items():
            _kiem_co(f, ten, co, bat)
        return thay, ten

    da_co, cot = doc(out)
    goc_out = out
    if phan is not None:
        for f in sorted(out.parent.glob(f"{out.stem}_phan*.csv")):
            da_p, cot_p = doc(f)
            da_co |= da_p
            if f == file_phan(out, phan[0]):
                cot = cot_p or cot
        out = file_phan(out, phan[0])
        viec = viec[phan[0]::phan[1]]
    viec = [v for v in viec if _khoa_luot(v) not in da_co]
    print(f"{len(ds)} vụ; {len(da_co)} lượt đã có, còn {len(viec)} lượt → {out}", flush=True)
    t0 = time.time()
    ti_so = doc_h(goc_out) if c_V_gop else {}
    out.parent.mkdir(parents=True, exist_ok=True)
    cat_dong_cut(out)
    with out.open("a", encoding="utf-8", newline="") as f, (chay_nhe_meta() if pwr else contextlib.nullcontext()):
        w = None
        for i, (vu, bp, vt, sd) in enumerate(viec):
            cfg_them, cot_them = cfg_chung(vu, engine, theo_lu, dong_sau, pwr, tuong_that, hai_chieu, gia_xa), None
            if c_V_gop:
                h = 1.0
                if vt != "omniscient":
                    if vu["id"] not in ti_so:
                        ti_so[vu["id"]] = ti_so_kich_ban(vu, bien_the, cfg_them)
                    h = ti_so[vu["id"]]
                    cfg_them[COT_C_V_GOP] = h
                cot_them = {COT_C_V_GOP: h}
            if tuong_that:
                cot_them = {**(cot_them or {}), COT_ARB_TRUOC: 1}
            mot = (lambda *a, **k: luot_kem_doi_chung(*a, **k)[0]) if tuong_that else dong_ket_qua
            r = mot(vu, bp, vt, sd, None, bang, bien_the, cfg_them=cfg_them, cot_them=cot_them)
            r.update(ghi_chu=vu.get("ghi_chu", ""), kho=vu["attacker_inventory"], giu_tuong=vu["t_0"] - vu["t_m"], k_that=vu["k_that"], buoc_con=vu.get("buoc_con", 1), farm_phu=vu.get("farm_phu", float("nan")))
            if theo_lu:
                r["theo_lu"] = 1
            if dong_sau:
                r["dong_sau"] = 1
            if pwr:
                r["pwr"] = 1
            if tuong_that:
                r["tuong_that"] = 1
            if khac == "mot_chieu":
                r["khac_mot_chieu"] = 1
            r.update({co: 1 for co, bat in ban.items() if bat})
            if w is None:
                cot = cot or list(r)
                w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
                if f.tell() == 0:
                    w.writeheader()
            w.writerow(r)
            f.flush()
            if (i + 1) % 20 == 0 or i == len(viec) - 1:
                da = time.time() - t0
                print(f"{i + 1}/{len(viec)} · {da:.0f}s · còn ≈ {da / (i + 1) * (len(viec) - i - 1) / 60:.1f} phút", flush=True)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--nhanh", action="store_true", help="2 vụ × 2 biện pháp × 1 seed, ghi file _nhanh")
    ap.add_argument("--k_max", type=float, default=1.01, help="chỉ chạy vụ có k nhỏ hơn mức này (mặc định 1,01 để vụ k ≈ 1 không bị lọc)")
    ap.add_argument("--engine", choices=["float", "int", "int_nhanh"], default="int_nhanh", help="mặc định int_nhanh (PoolInt không dừng ở biên word)")
    ap.add_argument("--min", dest="min_", action="store_true", help="bước thời gian mịn: khối lượng cày thật, nhiều vòng mua–bán mỗi giờ; ghi kich_ban_vu_min.csv")
    ap.add_argument("--tham_so", choices=list(THAM_SO), default=None, help="cu: tham_so_vu.csv; swap: tham_so_vu_swap.csv (giá gốc theo swap, giữ tường tới t_0), file ra thêm đuôi _swap")
    ap.add_argument("--out", default=None)
    ap.add_argument("--chia", default=None, help="i/n: chạy phần i (0 ≤ i < n) của danh sách đầy đủ, bỏ lượt đã có trong <out> và mọi <out>_phan*.csv, ghi <out>_phan<i>.csv; mở n lệnh song song")
    ap.add_argument("--do_h", type=int, default=0, help="chỉ đo trước tỉ số c_V gộp của mọi vụ bằng n tiến trình, ghi <out>_h.json rồi thoát (cần --c_V_gop); chạy trước các lệnh --chia để khỏi đo lại ở từng phần")
    ap.add_argument("--gop", action="store_true", help="gộp <out> và <out>_phan*.csv vào <out>, bỏ lượt trùng, in số lượt còn thiếu theo các cờ của lệnh, rồi thoát")
    ap.add_argument("--c_V_gop", action="store_true",
                    help="nhân c_V của nạn nhân thích nghi với tỉ số khối lượng gộp / khối lượng farmer của kịch bản; file ra thêm đuôi _cVgop")
    ap.add_argument("--theo_lu", action="store_true", help="V5 + V13: bể cạn thì giá chạy tới giới hạn lệnh, ghi thêm thiệt hại theo ba cách lấy giá (loss_*); file ra thêm đuôi _lu")
    ap.add_argument("--dong_sau", action="store_true", help="phát lại giao dịch thật trong giờ sau cú sập (cần --theo_lu); file ra thêm đuôi _dong")
    ap.add_argument("--pwr", action="store_true", help="E7 bài TDSC: chạy thêm pwr, pwrd, pwrd1d (nền đặt tuổi 720 giờ cho mọi biện pháp); file ra thêm đuôi _pwr")
    ap.add_argument("--tuong_that", action="store_true", help="8 vụ còn tường lúc rút, tường nạp và rút đúng từng mảnh đo trên chuỗi, k, nền và khối lượng đo ngay trước lúc rút, xả trễ như thật (cần --min và --tham_so swap); file ra thêm đuôi _tuong")
    ap.add_argument("--khac", choices=KHAC, default="mac_dinh", help="mot_chieu: chỉ ví mua hoặc bán một chiều là không nhạy thưởng (cần --tuong_that); file ra thêm đuôi _1chieu")
    ap.add_argument("--moc_ben", action="store_true", help="số đo lúc rút theo lần giá rời tick kéo dài từ 10 phút thay cho lần rời đầu của Lu (cần --tuong_that); đuôi _ben, đi cùng --nen_truoc thì _v2")
    ap.add_argument("--nen_truoc", action="store_true", help="48 giờ trước khi dựng tường, bể dày đúng như đo trên chuỗi (cần --tuong_that); đuôi _truoc, đi cùng --moc_ben thì _v2")
    ap.add_argument("--farmer_hai_chieu", action="store_true", help="độ nhạy: farmer trả phí cả lượt mua lẫn lượt bán lại; file ra thêm đuôi _2chieu")
    ap.add_argument("--thuong_5_phi", action="store_true", help="độ nhạy: phần thưởng bằng 5 lần phí một lượt thay cho 4 lần; file ra thêm đuôi _s5")
    ap.add_argument("--gia_ngoai_luc_xa", action="store_true", help="arbitrageur kéo giá bể về giá ngoài ngay trước lệnh xả; file ra thêm đuôi _gx")
    ap.add_argument("--bp", default=None, help="chỉ chạy các biện pháp này, cách nhau dấu phẩy (ví dụ pwr,pwrd,pwrd1d; pwr*, pwrd* cần --pwr; pwr336, pwr504, pwrd336, pwrd504 chỉ chạy khi nêu ở đây); mặc định: mọi biện pháp của bảng như cũ")
    them_co_nen(ap, NEN_VU)
    a = ap.parse_args(argv)
    dat_nen(ap, a, NEN_VU)
    a.tham_so = a.tham_so or "cu"
    ten = ten_file(a.min_, a.tham_so, a.c_V_gop, a.theo_lu, a.dong_sau, a.pwr, a.nhanh, a.tuong_that, a.khac, a.moc_ben, a.nen_truoc, a.farmer_hai_chieu, a.thuong_5_phi, a.gia_ngoai_luc_xa)
    out = Path(a.out or GOC / ten)
    bp = None if a.bp is None else [b.strip() for b in a.bp.split(",") if b.strip()]
    if a.do_h:
        if not a.c_V_gop:
            ap.error("--do_h cần --c_V_gop")
        vu, _ = danh_sach_luot(a.seeds, a.nhanh, a.k_max, a.min_, a.tham_so, a.pwr, bp, a.tuong_that, a.khac, a.moc_ben, a.nen_truoc)
        ghi_h(out, {v["id"]: (v, BIEN_THE_THUONG[a.thuong_5_phi], cfg_chung(v, a.engine, a.theo_lu, a.dong_sau, a.pwr, a.tuong_that, a.farmer_hai_chieu, a.gia_ngoai_luc_xa)) for v in vu}, a.do_h)
    elif a.gop:
        print(f"đã gộp → {out}: {gop(out)} dòng")
        thieu, du, so_vu, seeds = dem_thieu(out, a.seeds, nhanh=a.nhanh, k_max=a.k_max, min_=a.min_, tham_so=a.tham_so, pwr=a.pwr, bp=bp, tuong_that=a.tuong_that, khac=a.khac,
                                          moc_ben=a.moc_ben, nen_truoc=a.nen_truoc)
        print(f"thiếu {thieu}/{du} lượt so với danh sách đầy đủ (theo các cờ của lệnh này: {so_vu} vụ, {seeds} seed)")
    else:
        i, n = map(int, a.chia.split("/")) if a.chia else (0, 0)
        chay(a.seeds, out, a.nhanh, a.k_max, a.min_, (i, n) if a.chia else None, a.engine, a.tham_so, a.c_V_gop, a.theo_lu, a.dong_sau, a.pwr, bp, a.tuong_that, a.khac,
             a.moc_ben, a.nen_truoc, a.farmer_hai_chieu, a.thuong_5_phi, a.gia_ngoai_luc_xa)


if __name__ == "__main__":
    main()

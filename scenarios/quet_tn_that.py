"""Lưới với tác nhân giống thật: 10 nạn nhân chia nhau mức nạp của một nạn nhân và có phản ứng khi tường rút, bot tạo lập
thị trường, đường tường (nạp, rút rồi nạp lại từng mảnh), trễ xả và k lấy theo từng vụ thật. Kiểu `that` có đủ, theo 8 vụ
mà ngay trước lúc rút tường còn đứng. Các kiểu độ nhạy: `that_giu_som` dựng xong tường từ sớm (tường già, bất lợi nhất cho PWR), `that_nen03` cho
lệnh giao dịch nền nhỏ còn 0,3 lần, `that_bot1` cho bot dày bằng tường gốc, `that_canh_tranh` để 10 nạn nhân cạnh tranh nhau. `that_tb` chốt nạn nhân lúc giá thủng
thay vì lúc giá rời tick. Bản `_v2` của các kiểu này (trừ `that_tb`): số đo vụ thật theo lần giá rời tick kéo dài từ 10 phút thay cho lần rời đầu (đổi vụ 7, 21, 22),
trong 48 giờ trước khi dựng tường bể dày sẵn như đo trên chuỗi, và ở vụ 16, 23 bot dày lên những giờ giá thật nằm ở tick khác. `that_v2_2chieu`: farmer trả phí cả lượt mua lẫn lượt bán lại, thưởng 5 lần phí ở mọi
kịch bản (tỉ số thưởng trên chi phí 2,5, cỡ ước từ dữ liệu bunching). Đuôi `_gx`: giá bể được
kéo về giá ngoài ngay trước lệnh xả (cfg `gia_ngoai_luc_xa`). `that_13vu` là cách đo cũ theo ví (VU_THAT), giữ để chạy lại số cũ, không
nằm trong danh sách mặc định.

python -m scenarios.quet_tn_that [--kieu a,b] [--bp a,b] [--m 0.1,0.25] [--seeds 6 | --seed_ds 0,2] [--chia i/n | --gop] [--out file]
Ghi dần từng dòng, chạy lại thì bỏ lượt đã có."""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import time
import warnings
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from scenarios.nen_chuan import NEN_TN, dat_nen, them_co_nen
from engine import sqrt_price_at_tick
from metrics.phases import phases
from metrics.pnl import gia_mot_gio, victim_loss
from scenarios import quet_gd2
from scenarios.batch import FILE_TO_HOP, cau_hinh, cau_hinh_bien_the
from scenarios.ghi_csv import cat_dong_cut, doc_dong_du
from scenarios.hieu_chinh_V import doc_h, ghi_h
from scenarios.quet_gd2 import (
    BIEN_PHAP_TDSC, CFG_NN_THAT, COT_ARB_TRUOC, COT_C_V_GOP, dong_ket_qua, file_phan, gop, ti_so_kich_ban,
)
from scenarios import quet_vu_that

NAN = float("nan")
PHAN_UNG_THAT = {"p": 0.25, "d": 0, "dong_bang": True, "trong_khoang": True}
BOT = {"bot01": (0.1, 4), "bot1": (1.0, 4), "bot1_rong": (1.0, 20)}
NN = {**CFG_NN_THAT, "victim_tran_lemma4": False, "victim_nhom": True, "victim_phan_ung": PHAN_UNG_THAT}
KIEU = {"goc": {}, "nn10": NN, **{ten: {"lp_bot": ten} for ten in BOT},
        "nn10_bot1": {**NN, "lp_bot": "bot1"}, "nn10_bot01": {**NN, "lp_bot": "bot01"},
        "nn10_lich": {**NN, "lich_that": True},
        "that": {**NN, "lp_bot": "bot01", "tuong_that": "duong"},
        "that_giu_som": {**NN, "lp_bot": "bot01", "tuong_that": "som"},
        "that_bot1": {**NN, "lp_bot": "bot1", "tuong_that": "duong"},
        "that_13vu": {**NN, "lich_that": True, "lp_bot": "bot01", "k_that": True},
        "that_k_goc": {**NN, "lich_that": True, "lp_bot": "bot01"}}
KIEU["that_canh_tranh"] = {**KIEU["that"], "victim_nhom": False}
KIEU["that_nen03"] = {**KIEU["that"], "nhan_nen": 0.3}
KIEU["that_tb"] = {**KIEU["that"], "moc_nn": "_tb"}
KIEU.update({f"{ten}_v2": {**KIEU[ten], "moc_nn": "_v2", "nen_truoc": True}
             for ten in ("that", "that_giu_som", "that_bot1", "that_canh_tranh", "that_nen03")})
KIEU_V2 = tuple(ten for ten in KIEU if ten.endswith("_v2"))
KIEU["that_v2_2chieu"] = {**KIEU["that_v2"], "farmer_hai_chieu": True, "sigma": 5e-4}
KIEU.update({f"{ten}_gx": {**KIEU[ten], "gia_ngoai_luc_xa": True} for ten in ("that_v2", "that_v2_2chieu")})
KIEU.update({f"{ten}_2chieu_gx": {**KIEU[ten], "farmer_hai_chieu": True, "sigma": 5e-4, "gia_ngoai_luc_xa": True} for ten in KIEU_V2 if ten != "that_v2"})
KIEU.update({f"that_v2_2chieu_gx_s{k}": {**KIEU["that_v2_2chieu_gx"], "sigma": k / 1e4} for k in (3, 8)})
KIEU["that_v2_2chieu_gx_kh"] = {**KIEU["that_v2_2chieu_gx"], "farmer_khu_hoi": True}
KIEU.update({f"{ten}_ap": {**KIEU[ten], "arb_theo_phi": True} for ten in ("that_v2_2chieu_gx", "that_v2_2chieu_gx_kh")})
KIEU["that_v2_2chieu_gx_cn"] = {**KIEU["that_v2_2chieu_gx"], "victim_chi_nap": True}
KIEU.update({f"that_v2_2chieu_gx_{ten}": {**KIEU["that_v2_2chieu_gx"], "cung_eps": e} for ten, e in (("e05", 0.5), ("e1", 1.0), ("e2", 2.0))})
KIEU.update({goc: {**KIEU[goc.replace("_ds", "")], "farm_beta": 0.45} for goc in ("that_v2_2chieu_gx_ds", "that_v2_2chieu_gx_ds_e1", "that_v2_2chieu_gx_ds_e2")})
KIEU.update({f"{ten}_{dau}": {**KIEU[ten], "nen_theo_vu": dau} for dau in ("nentren", "nenduoi")
             for ten in ("that_v2_2chieu_gx", "that_v2_2chieu_gx_kh", "that_v2_2chieu_gx_kh_ap", "that_v2_2chieu_gx_e1")})
KIEU.update({f"{ten}_tq{b}": {**KIEU[ten], "att_tu_quay": float(b)} for b in (1, 4) for ten in ("that_v2_2chieu_gx", "that_v2_2chieu_gx_e1")})
KIEU.update({f"{ten}_tq{b:g}_{h}g": {**KIEU[ten], "att_tu_quay": float(b), "tu_quay_gio_cuoi": h} for b, h in ((0.25, 24), (1, 24), (4, 24), (0.25, 72))
             for ten in ("that_v2_2chieu_gx", "that_v2_2chieu_gx_e1")})
KIEU["that_bot1_v2_2chieu_gx_e1"] = {**KIEU["that_bot1_v2_2chieu_gx"], "cung_eps": 1.0}
KIEU.update({f"{ten}_gia400": {**KIEU[ten], "tuong_that": "som", "giu_it_nhat": 400}
             for ten in (*(f"that_v2_2chieu_gx{a}{b}" for a in ("", "_e1") for b in ("", "_nentren", "_nenduoi")), "that_bot1_v2_2chieu_gx", "that_bot1_v2_2chieu_gx_e1")})
GOC_NUOI = tuple(ten.removesuffix("_gia400") for ten in KIEU if ten.endswith("_gia400"))
KIEU_H: dict[str, str] = {}


def _ghep(ten: str, dau: str, them: dict) -> str:
    """Thêm kiểu `ten + dau`. Chi phí vốn của kiểu mới đo ở kiểu gốc của `ten` (`cfg_do_h`), không đo lại theo phần thêm."""
    KIEU.setdefault(ten + dau, {**KIEU[ten], **them})
    if ten + dau not in KIEU_CU:
        KIEU_H[ten + dau] = KIEU_H.get(ten, ten.split("_tq")[0])
    return ten + dau


KIEU_CU = frozenset(KIEU)
for _ten in GOC_NUOI:
    _nhom = [_ten]
    if _ten.startswith("that_v2"):
        _nhom += [_ghep(_ten, d, {"att_tu_quay": 1.0, **x}) for d, x in (("_tq1", {}), ("_tq1_24g", {"tu_quay_gio_cuoi": 24}))]
    _nhom += [_ghep(k, "_nuoi400", {"tuong_that": "som", "giu_it_nhat": 400}) for k in list(_nhom)]
    if _ten in ("that_v2_2chieu_gx", "that_v2_2chieu_gx_e1"):
        _nhom += [_ghep(k, "_vi", {"vi_that": True}) for k in (_ten, _ten + "_nuoi400")]
    if _ten.startswith("that_v2"):
        for _k in _nhom:
            for _p in (80, 50):
                _ghep(_k, f"_nghe{_p}", {"nghe_canh_bao": {"p": _p / 100}})
HE_SO_NEN = 1.5
KIEU_MAC_DINH = ("that", "that_giu_som", "that_bot1", "that_canh_tranh", "that_nen03", "that_tb")
VU_THAT = ((2, 120, 0.1239, 0), (4, 265, 0.6442, 0), (6, 47, 0.8777, 11), (7, 304, 0.303, 2), (8, 318, 0.0216, 45),
           (14, 5, 0.932, 1), (15, 19, 0.8251, 57), (16, 107, 0.188, 1), (20, 113, 0.9102, 4), (21, 93, 0.7072, 0),
           (22, 326, 0.2685, 1), (23, 101, 0.1522, 0), (26, 78, 0.0155, 1))
BP = ("khong", "cap50", "cap05", "delay168", "warn15", "warn40", "dyncap", "pwr", "pwrd", "pwrd_cho1", "pwrd_cho1_15",
      "tat_thuong", "tat_w40", "tat_w15", "pwrd15", "pwrd1000", *quet_gd2.BIEN_PHAP_CO_HEP)
BP_MAC_DINH = BP[:BP.index("pwrd1000")]
BANG = {**BIEN_PHAP_TDSC, "warn15": quet_gd2.BIEN_PHAP["warn15"], "pwrd_cho1": dict(BIEN_PHAP_TDSC["pwrd"], cho=1),
        "pwrd_cho1_15": dict(BIEN_PHAP_TDSC["pwrd"], cho=1, he_so=1.5), **quet_gd2.MOC_GOI_TEN,
        "pwrd1000": dict(BIEN_PHAP_TDSC["pwrd"], he_so=100.0), **quet_gd2.BIEN_PHAP_CO_HEP}
M = (0.01, 0.1, 0.25, 0.5, 1.0)
KHOA = ["scenario_id", "kieu_tn", "m_LA", "bp", "victim_type", "seed"]
COT_NN = ("n_nn_vao", "n_nn_mint", "nn_t_vao", "nn_L_tran")


def kich_ban() -> list[dict]:
    return json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))


def _chia_deu(vu: tuple) -> dict:
    ds = [v["id"] for v in kich_ban()]
    thu_tu = np.random.default_rng(0).permutation(len(ds))
    return {ds[i]: vu[j % len(vu)] for j, i in enumerate(thu_tu)}


@lru_cache(maxsize=1)
def _vu_theo_kich_ban() -> dict[str, tuple]:
    return _chia_deu(VU_THAT)


@lru_cache(maxsize=None)
def _vu_con_tuong_theo_kich_ban(moc: str = "") -> dict[str, dict]:
    """Chia vụ cho 10 kịch bản của từng mức σ theo một hoán vị cố định: mỗi mức gặp đủ các vụ, phần dư xoay vòng sang vụ khác."""
    vu = quet_vu_that.vu_con_tuong(moc)
    ds, rng, ra = kich_ban(), np.random.default_rng(0), {}
    for lan, sigma in enumerate(sorted({v["sigma"] for v in ds})):
        ma = [v["id"] for v in ds if v["sigma"] == sigma]
        ra.update({ma[i]: vu[(j + lan * (len(ma) % len(vu))) % len(vu)] for j, i in enumerate(rng.permutation(len(ma)))})
    return ra


def vu_con_tuong(vu_id: str, moc: str = "") -> dict:
    """Vụ thật gán cho kịch bản, chỉ lấy vụ mà ngay trước lúc rút, tường còn ít nhất 1/5 tổng L của tường và
    nạn nhân (`quet_vu_that.vu_con_tuong`)."""
    vu = _vu_con_tuong_theo_kich_ban(moc)
    if vu_id not in vu:
        raise ValueError(f"kịch bản không có trong tổ hợp gốc: {vu_id}")
    return vu[vu_id]


def vu_that(vu_id: str) -> tuple[int, int, float, int]:
    """Bộ (vụ, giờ giữ tường, k đo ở đỉnh, trễ xả giờ) của vụ thật gán cho kịch bản; 13 vụ chia đều theo một hoán vị cố
    định. Nguồn: `ket_qua/that/phan_ung_lp/do_k_truoc_rut.csv` và `do_tre_xa_theo_vu.csv`. Vụ có trễ xả không tin cậy
    lấy 1 giờ, cùng số với `tham_so_mo_phong_doi_chung.json`."""
    vu = _vu_theo_kich_ban()
    if vu_id not in vu:
        raise ValueError(f"kịch bản không có trong tổ hợp gốc: {vu_id}")
    return vu[vu_id]


def _k_tu_s(s: float, tre: int) -> float:
    """s đo tính trên ví còn kẹt tới lúc sập, nên khi trễ xả > 0 (1/4 số ví nhận ra và thoát kịp) L trước lúc rút phải lớn
    hơn: s' = s/0,75, k' = 1/(1 + s')²."""
    return 1 / (1 + (s / (1 - PHAN_UNG_THAT["p"]) if tre else s)) ** 2


def k_that(vu_id: str) -> float:
    """k (độ sâu tường so với cầu của nạn nhân) của kiểu `that_13vu`."""
    _, _, k, tre = vu_that(vu_id)
    return k if tre == 0 else _k_tu_s(1 / math.sqrt(k) - 1, tre)


def _lich_som(giu: int, tre: int, t_m: int) -> dict:
    """Dựng 60% tường ở giờ nạp đầu, 40% ở 20% thời gian giữ, đúng tỉ lệ của lịch gốc 120 giờ."""
    return {"wall_schedule": [[t_m, 0.6], [t_m + max(1, round(0.2 * giu)), 0.4]], "t_0": t_m + giu, "tre_xa": tre,
            "steps": t_m + giu + tre + 72}


def lich_that(vu_id: str, t_m: int) -> dict:
    """Lịch theo số giờ giữ (nạp lần đầu tới lúc rút) và trễ xả của vụ thật, tường đủ cỡ từ sớm."""
    _, giu, _, tre = vu_that(vu_id)
    return _lich_som(giu, tre, t_m)


def lich_duong(vu_id: str, t_m: int, moc: str = "") -> dict:
    """Tường nạp và rút đúng từng mảnh đo ở vụ thật, từ lần nạp đầu tới lúc rút hẳn."""
    x = vu_con_tuong(vu_id, moc)
    t_0 = t_m + x["giu"]
    return {**quet_vu_that.tuong_theo_manh(x["manh"], x["giu"], t_m), "t_0": t_0, "tre_xa": x["tre"],
            "steps": t_0 + x["tre"] + 72}


def vu_goc(vu_id: str, kieu: str) -> float:
    """Số thứ tự vụ thật mà kiểu này gán cho kịch bản, NaN nếu kiểu không theo vụ thật."""
    if "tuong_that" in KIEU[kieu]:
        return vu_con_tuong(vu_id, KIEU[kieu].get("moc_nn", ""))["vu"]
    return vu_that(vu_id)[0] if KIEU[kieu].get("lich_that") else NAN


def c_V_voi_bot(cfg: dict, r: float, n: int = 1) -> float:
    """Chi phí vốn để tường gốc L_A cộng bot r·L_A khiến n nạn nhân toàn tri cạnh tranh nhau nạp tổng đúng L_V = s·L_A
    (nạn nhân chia nhóm `victim_nhom` thì gọi với n = 1),
    s = 1/√k − 1. Mỗi ví nạp s·L_A/n theo Lemma 4 với phần còn lại là tường, bot và n − 1 ví kia; f·V = c_V·L_A / k.
    Thay cho trần mỗi ví của `victim_tran_lemma4`: trần chặn cứng nên biện pháp giảm thưởng không làm ví nạp ít đi."""
    s = 1 / math.sqrt(cfg["k"]) - 1
    return cfg["c_V"] * (1 + r + s * (n - 1) / n) / (cfg["k"] * (1 + r + s) ** 2)


def co_nen_theo_vu(vu_id: str, goc: dict, dau: str, moc: str) -> float:
    """Cỡ lệnh nền để phần phí không vì thưởng trong tick tường bằng số đo 24 giờ trước lúc rút của vụ thật. nentren: mọi ví ngoài
    ví cày (ví cày: mua và bán khớp nhau từ 90% hoặc lệch không quá một lệnh); nenduoi: chỉ ví giao dịch một chiều. Hai quy tắc nhận ví chứ
    không phải hai cận: đổi ngưỡng khớp thì trung bình 8 vụ đi từ 2 tới 45%. HE_SO_NEN: trên lưới gốc, tỉ số phí nền trên phí farm đo được gấp 1,5 lần tỉ số tính từ tham số, vì farmer không mua hết Q và giá ngoài trôi cũng sinh giao dịch."""
    o = _do_nen_luc_rut()[vu_con_tuong(vu_id, moc)["vu_id"]]
    r = o[{"nentren": "khac_24h", "nenduoi": "mot_chieu_24h"}[dau]] / (o["khac_24h"] + o["farm_24h"])
    return r / (1 - r) / HE_SO_NEN * goc["n_farmers"] * goc["Q"] / (12 * goc["bg_rate"] * math.exp(0.125))


@lru_cache(maxsize=1)
def _do_nen_luc_rut() -> dict:
    return json.loads((Path(__file__).resolve().parents[1] / "ket_qua/that/phan_ung_lp/nen_luc_rut_v2.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def ti_trong_vi() -> dict[int, list[float]]:
    """Vụ → tỉ trọng vốn của 10 ví nạn nhân, xếp giảm dần (`ket_qua/that/phan_ung_lp/do_ti_trong_vi.py`)."""
    x = json.loads((Path(__file__).resolve().parents[1] / "ket_qua/that/phan_ung_lp/ti_trong_vi.json").read_text(encoding="utf-8"))
    return {int(v): a for v, a in x.items()}


def cfg_do_h(vu: dict, kieu: str, bien_the: str) -> dict:
    """cfg để đo hệ số chi phí vốn của một kiểu. Kẻ tấn công nuôi tường hay tự quay khối lượng, LP nghe cảnh báo hay không và chia vốn
    ra sao đều không làm đổi chi phí vốn của LP, nên các kiểu ghép dùng số của kiểu gốc: cùng nền, cùng mô hình LP, lịch tường thật. Các
    kiểu `_gia400` cũ đo ở chính lịch nuôi tường; `_nuoi400` là bản đã sửa, không trộn hai loại dòng."""
    return cfg_kieu(vu, KIEU_H.get(kieu, kieu), bien_the)


def cfg_kieu(vu: dict, kieu: str, bien_the: str) -> dict:
    """cfg thêm của một kiểu. L của bot theo L_A gốc, không theo cỡ tường kẻ tấn công chọn.

    Với k_that hoặc tuong_that: k nhỏ hơn nghĩa là nạn nhân nạp thêm nhiều hơn, nên kho kẻ tấn công tăng đủ để xuyên phần thêm đó (tường
    ở tick 0 tới 1, căn giá 1 tới 1.0001^0.5). Kẻ tấn công chỉ ra tay khi đủ kho; giữ nguyên kho thì k nhỏ không sập
    được."""
    them = {"khong_ke_tan_cong": False, "bg_tuoi_dau": 720, "pwr_bong": True, "arb_truoc_nn": True, **KIEU[kieu]}
    ten, lich = them.pop("lp_bot", None), them.pop("lich_that", False)
    duong, moc, giu_it_nhat = them.pop("tuong_that", None), them.pop("moc_nn", ""), them.pop("giu_it_nhat", 0)
    nen_truoc, eps = them.pop("nen_truoc", False), them.pop("cung_eps", None)
    farm_beta, nen_theo_vu = them.pop("farm_beta", None), them.pop("nen_theo_vu", None)
    doi_k, nhan_nen = them.pop("k_that", False) or duong is not None, them.pop("nhan_nen", None)
    if them.pop("vi_that", False):
        them["victim_ti_trong"] = list(ti_trong_vi()[vu_con_tuong(vu["id"], moc)["vu"]])
    goc = cau_hinh(vu) if bien_the == "goc" else cau_hinh_bien_the(vu, bien_the)
    if nhan_nen is not None:
        them["bg_size"] = nhan_nen * goc["bg_size"]
    if nen_theo_vu is not None:
        them["bg_size"] = co_nen_theo_vu(vu["id"], goc, nen_theo_vu, moc)
    if doi_k:
        x = None if duong is None else vu_con_tuong(vu["id"], moc)
        k = k_that(vu["id"]) if x is None else _k_tu_s(x["s"], x["tre"])
        du = max(0.0, 1 / math.sqrt(k) - 1 / math.sqrt(goc["k"]))
        goc = dict(goc, k=k, c_V=k * goc["fee"] * goc["n_farmers"] * goc["Q"] / goc["L_A"])
        them.update(k=k, c_V=goc["c_V"], attacker_inventory=goc["attacker_inventory"]
                    + du * goc["L_A"] * (1 / sqrt_price_at_tick(0) - 1 / sqrt_price_at_tick(1)))
    if lich:
        them.update(lich_that(vu["id"], goc["t_m"]))
    if duong is not None:
        them["do_V_luc_rut"] = True
    if duong == "duong":
        them.update(lich_duong(vu["id"], goc["t_m"], moc))
    elif duong == "som":
        x = vu_con_tuong(vu["id"], moc)
        them.update(_lich_som(max(x["giu"], giu_it_nhat), x["tre"], goc["t_m"]))
    r, w = BOT[ten] if ten is not None else (0.0, None)
    if ten is not None:
        them["lp_bot"] = {"L": r * goc["L_A"], "w": w}
        if nen_truoc:
            x = vu_con_tuong(vu["id"], moc)
            them["lp_bot"]["L_truoc"] = [y * goc["L_A"] for y in quet_vu_that.L_truoc_tuong()[x["vu_id"]][-goc["t_m"]:]]
            ngoai = quet_vu_that.L_giu_ngoai(x["vu_id"])
            if ngoai is not None:
                them["lp_bot"]["L_truoc"] += [max(b * goc["L_A"], r * goc["L_A"]) for b in quet_vu_that.bu_luc_giu(ngoai, x["manh"], x["giu"])]
    n = them.get("n_victims", 1)
    if ten is not None or n > 1:
        n = 1 if them.get("victim_nhom") else n
        them["c_V"] = c_V_voi_bot(goc, r, n)
    if farm_beta is not None:
        them["farm_do_sau"] = {"beta": farm_beta, "L_ref": goc["L_A"]}
    if eps is not None:
        s = 1 / math.sqrt(goc["k"]) - 1
        them["victim_cung"] = {"eps": eps, "S0": s * goc["L_A"], "q": (1 + r + s) / (1 + r)}
    return them


def danh_sach_viec(kieu: list, bp: list, m: list, seeds: int | list[int]) -> list[tuple]:
    """Biện pháp ở vòng ngoài cùng để `--chia` rải đều các kịch bản kể cả khi lọc còn vài biện pháp. seeds: số seed, hoặc danh
    sách seed nêu đích danh."""
    seeds = range(seeds) if isinstance(seeds, int) else seeds
    la = [x for x in kieu if x not in KIEU] + [x for x in bp if x not in BP]
    if la:
        raise ValueError(f"kiểu hoặc biện pháp lạ: {la}")
    ds = kich_ban()
    return [(vu, k, co, b, sd) for b in bp for k in kieu for co in m for vu in ds for sd in seeds]


def _farm_moi_gio(df, a: int, b: int) -> float:
    """Khối lượng farmer mua mỗi giờ trên [a, b)."""
    x = df[(df.role == "farmer") & (df.kind == "swap")]
    return float(x[(x.t >= a) & (x.t < b)].amount1.clip(lower=0).sum()) / (b - a)


def _lift_farm(df, t_m: int, t_rut: int | None) -> float:
    """Khối lượng farmer mua mỗi giờ khi tường đã đứng (bỏ 24 giờ đầu) chia cho trước tường (bỏ 24 giờ đầu)."""
    if t_rut is None or t_rut <= t_m + 24 or t_m <= 24:
        return NAN
    truoc = _farm_moi_gio(df, 24, t_m)
    return _farm_moi_gio(df, t_m + 24, t_rut) / truoc if truoc else NAN


def loi_xa(df) -> float:
    """token1 kẻ tấn công thu từ các lệnh bán token0, cộng phần kho chưa bán định giá ở c_A."""
    meta = df.attrs["meta"]
    ban = df[(df.kind == "swap") & (df.owner == "attacker:0") & (df.amount0 > 0)]
    return float(-ban.amount1.sum() + (meta["attacker_inventory"] - ban.amount0.sum()) * meta["c_A"])


def gia_sau_xa(df) -> float:
    """Giá ngay sau lệnh xả cuối của kẻ tấn công, kể cả lệnh chạy trong bể rỗng (lượng bằng 0, giá vẫn đi tới giới hạn của lệnh)."""
    xa = df[(df.kind == "swap") & (df.owner == "attacker:0") & (df.amount0 >= 0) & (df.amount1 <= 0)].sort_values(["t", "seq"])
    return float(xa.sqrt_price_after.iloc[-1]) ** 2


def thiet_hai_sau_xa(df) -> float:
    """Tổng thiệt hại nạn nhân, phần token0 còn giữ định giá ngay sau lệnh xả cuối của kẻ tấn công. `victim_loss_full` lấy
    trung bình giá giờ t_b và giờ sau; giá thủng 10% ở giờ xả đầu thì trung bình đó gồm cả giao dịch trước lúc sập, mà biện
    pháp làm đổi giờ thủng, nên hai cột chỉ so được với nhau khi giờ thủng như nhau."""
    ph = phases(df)
    if not ph["breached"]:
        return NAN
    v = victim_loss(df, ph)
    if not len(v):
        return 0.0
    v = v.drop(index="TOTAL")
    p = gia_sau_xa(df)
    return float((v.y_dep - v.y_back + p * (v.x_dep - v.x_back)).clip(lower=0).sum())


def thiet_hai_theo_lo(df, mot_gio: bool = False) -> float:
    """Tổng thiệt hại nạn nhân tính theo từng lô: lô đã rút so với tiền nạp ở giá lúc rút, phần còn kẹt so ở giá sau sập (ngay sau xả;
    mot_gio: trung bình một giờ từ lệnh sập như Lu et al.). `thiet_hai_sau_xa` tính cả token đã rút từ trước theo giá sau sập, nên nạn nhân ra
    vào nhiều lần bị cộng hoặc trừ một phần không do cú sập: giá xê dịch trong tick làm số token0 lúc rút khác lúc nạp."""
    ph = phases(df)
    if not ph["breached"]:
        return NAN
    v = victim_loss(df, ph)
    if not len(v):
        return 0.0
    v = v.drop(index="TOTAL")
    p = gia_mot_gio(df, ph, ph["t_b"]) if mot_gio else NAN
    p = p if p == p else gia_sau_xa(df)
    lp = df[df.owner.isin(v.index) & df.kind.isin(["mint", "burn"]) & (df.t <= ph["t_b"])]
    nap = lp[lp.kind == "mint"].groupby("position_id")[["amount0", "liquidity"]].sum().astype(float)
    b = lp[lp.kind == "burn"]
    x_nap = b.position_id.map(nap.amount0) * b.liquidity.astype(float) / b.position_id.map(nap.liquidity)
    doi = ((b.sqrt_price_after.astype(float) ** 2 - p) * (x_nap + b.amount0.astype(float))).groupby(b.owner).sum()
    return float((v.y_dep - v.y_back + p * (v.x_dep - v.x_back) + doi.reindex(v.index, fill_value=0.0)).clip(lower=0).sum())


def luot_kem_doi_chung(*args, **kw) -> tuple[dict, object]:
    """`quet_gd2.dong_ket_qua` kèm một lượt đối chứng: cùng cấu hình và seed nhưng không có nạn nhân. dc_excess_chay = tiền xả thu được hơn
    lượt đối chứng. Trả về (dòng kết quả, log của lượt chính)."""
    goc, log = quet_gd2.run_frame, []

    def giu_log(cfg, s):
        log.append((dict(cfg), goc(cfg, s)))
        return log[-1][1]
    quet_gd2.run_frame = giu_log
    try:
        r = dong_ket_qua(*args, **kw)
    finally:
        quet_gd2.run_frame = goc
    cfg, df = log[-1]
    cfg = {k: v for k, v in cfg.items() if k not in ("nghe_canh_bao", "victim_ti_trong")}
    doi_chung = loi_xa(goc(dict(cfg, n_victims=0, victim_tran_lemma4=False), df.attrs["meta"]["seed"]))
    r.update(dc_excess_chay=loi_xa(df) - doi_chung, ban_doi_chung=doi_chung, loss_sau_xa=thiet_hai_sau_xa(df), loss_theo_lo=thiet_hai_theo_lo(df),
             loss_theo_lo_1h=thiet_hai_theo_lo(df, True))
    return r, df


def mot_luot(vu: dict, kieu: str, m: float, bp: str, seed: int, bien_the: str, h: float) -> dict:
    r, df = luot_kem_doi_chung(dict(vu, _m_LA=m), bp, "adaptive", seed, bang=BANG, bien_the=bien_the,
                               cfg_them={**cfg_kieu(vu, kieu, bien_the), COT_C_V_GOP: h,
                                         **({"dem_hoi": True} if bp in quet_gd2.BIEN_PHAP_CO_HEP else {})},
                               cot_them={"kieu_tn": kieu, COT_C_V_GOP: h, COT_ARB_TRUOC: 1})
    meta = df.attrs["meta"]
    r["vu_goc"] = vu_goc(vu["id"], kieu)
    for c in COT_NN:
        r.setdefault(c, NAN)
    r.update(lift_farm=_lift_farm(df, meta["t_m"], meta["t_rut"]), pwr_giu_bot=NAN, pld_bot=NAN,
             gio_bot_bao_dong_truoc=NAN,
             farm_truoc=_farm_moi_gio(df, 24, meta["t_m"]) if meta["t_m"] > 24 else NAN)
    if "lp_bot_kq" in meta:
        r["pwr_giu_bot"] = meta["pwr_giu_bot"]
        if meta["pld_bao_dong_bot"] is not None:
            gio = {t for t, _, chu, _ in meta["pld_bao_dong"] if chu.startswith("lpbot:") and t < meta["t_m"]}
            r.update(pld_bot=meta["pld_bao_dong_bot"], gio_bot_bao_dong_truoc=len(gio) / meta["t_m"])
    return r


def _da_co(f: Path) -> tuple[set, list | None]:
    s = doc_dong_du(f)
    if not s:
        return set(), None
    rd = csv.DictReader(io.StringIO(s, newline=""))
    return {tuple(row.get(k) for k in KHOA) for row in rd}, rd.fieldnames


def chay(kieu: list, bp: list, m: list, seeds: int | list[int], bien_the: str, out: Path,
         chia: tuple[int, int] | None = None) -> None:
    danh_sach_viec(kieu, bp, m, seeds)
    viec = danh_sach_viec(kieu, list(BP), m, seeds)
    dich, nguon = out, [out]
    if chia is not None:
        i, n = chia
        viec = [v for j, v in enumerate(viec) if (j + j // n) % n == i]
        dich = file_phan(out, i)
        nguon += sorted(out.parent.glob(f"{out.stem}_phan*.csv"))
    da_co, tieu_de = set(), {}
    for f in nguon:
        thay, cot = _da_co(f)
        da_co |= thay
        if cot:
            tieu_de[f] = cot
    viec = [v for v in viec if v[3] in bp and (v[0]["id"], v[1], str(v[2]), v[3], "adaptive", str(v[4])) not in da_co]
    print(f"[tn_that] {len(da_co)} lượt đã có, còn {len(viec)} lượt → {dich}")
    if not viec:
        return
    dich.parent.mkdir(parents=True, exist_ok=True)
    cot = tieu_de.get(dich)
    cat_dong_cut(dich)
    t0, h = time.time(), {tuple(x.split("|")[::-1]): v for x, v in doc_h(out).items()}
    with dich.open("a", encoding="utf-8", newline="") as fh:
        w = None
        for j, (vu, k, co, b, sd) in enumerate(viec):
            if (vu["id"], k) not in h:
                h[vu["id"], k] = ti_so_kich_ban(vu, bien_the, cfg_do_h(vu, k, bien_the))
            r = mot_luot(vu, k, co, b, sd, bien_the, h[vu["id"], k])
            if w is None:
                for f, cu in tieu_de.items():
                    if set(cu) != set(r):
                        raise ValueError(f"{f} có tập cột khác mã đang chạy: {sorted(set(cu) ^ set(r))[:8]}. "
                                         "Dùng --out file mới.")
                w = csv.DictWriter(fh, fieldnames=cot or list(r))
                if fh.tell() == 0:
                    w.writeheader()
            w.writerow(r)
            fh.flush()
            if (j + 1) % 50 == 0 or j == len(viec) - 1:
                da = time.time() - t0
                print(f"{j + 1}/{len(viec)} · {da:.0f}s · còn ≈ {da / (j + 1) * (len(viec) - j - 1) / 60:.1f} phút",
                      flush=True)
    print(f"Xong → {dich}")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=6)
    ap.add_argument("--seed_ds", default=None, help="các seed nêu đích danh, cách nhau dấu phẩy, thay cho --seeds")
    ap.add_argument("--bien_the", default="f001_sau045_that")
    ap.add_argument("--kieu", default=None, help="các kiểu cách nhau dấu phẩy, trong KIEU")
    ap.add_argument("--bp", default=",".join(BP_MAC_DINH))
    ap.add_argument("--m", default=",".join(str(x) for x in M))
    ap.add_argument("--chia", default=None, help="i/n: chạy phần i (0 ≤ i < n), ghi <out>_phan<i>.csv")
    ap.add_argument("--do_h", type=int, default=0, help="chỉ đo trước tỉ số c_V gộp của mọi kịch bản bằng n tiến trình, ghi <out>_h.json rồi thoát; chạy trước các lệnh --chia để khỏi đo lại ở từng phần")
    ap.add_argument("--gop", action="store_true", help="gộp <out> và <out>_phan*.csv vào <out> rồi thoát")
    ap.add_argument("--out", default=None)
    them_co_nen(ap, NEN_TN)
    a = ap.parse_args(argv)
    chuan = dat_nen(ap, a, NEN_TN)
    a.kieu = a.kieu or ",".join(KIEU_MAC_DINH)
    out = Path(a.out or f"ket_qua/gd2/tomtat_tn_{a.kieu if chuan else 'that'}_{a.bien_the}_cVgop_at.csv")
    if a.chia and a.gop:
        ap.error("--gop không đi cùng --chia")
    if a.gop:
        print(f"đã gộp → {out}: {gop(out, KHOA)} dòng")
        return
    if a.do_h:
        ghi_h(out, {f"{k}|{v['id']}": (v, a.bien_the, cfg_do_h(v, k, a.bien_the)) for k in a.kieu.split(",") for v in kich_ban()}, a.do_h)
        return
    chia = None
    if a.chia:
        i, n = (int(x) for x in a.chia.split("/"))
        if not 0 <= i < n:
            ap.error("--chia i/n cần 0 ≤ i < n")
        chia = (i, n)
    warnings.filterwarnings("ignore")
    chay(a.kieu.split(","), a.bp.split(","), [float(x) for x in a.m.split(",")],
         [int(x) for x in a.seed_ds.split(",")] if a.seed_ds else a.seeds, a.bien_the, out, chia)


if __name__ == "__main__":
    main()

from __future__ import annotations

import argparse
import contextlib
import csv
import json
import math
import time
import warnings
from pathlib import Path

import pandas as pd

from engine import MAX_TICK, MIN_TICK
from scenarios.quet_gd2 import (BIEN_PHAP, BIEN_PHAP_TDSC, BIEN_PHAP_TDSC_H, COT_C_V_GOP, dong_ket_qua, file_phan, kiem_noi_tiep,
                                ti_so_kich_ban)

GOC = Path("ket_qua/that")
L_A_MP = 4e8
BP_VU = {k: BIEN_PHAP[k] for k in ("khong", "cap50", "cap25", "cap05", "delay168", "warn15", "warn40", "dyncap")}
BP_VU_PWR = {**BP_VU, **{k: BIEN_PHAP_TDSC[k] for k in ("pwr", "pwrd", "pwrd1d")}}
BP_VU_PWR_H = {**BP_VU_PWR, **BIEN_PHAP_TDSC_H}
CFG_PWR = {"bg_tuoi_dau": 720, "pwr_bong": True}
KHOA = ["scenario_id", "bp", "victim_type", "seed"]
SAP_MAX = 0.95
SUC_CHUA_VONG = 0.6e-5
VONG_MAX = 300
DU_KHO = 5.0
DAT_THEO_LU = {"het_thanh_khoan": "toi_gioi_han", "gioi_han_gia": 0.05, "_ba_gia": True}


def _kiem_theo_lu(out, cot: list | None, theo_lu: bool) -> None:
    if cot is not None and ("theo_lu" in cot) != theo_lu:
        raise ValueError(f"{out} đo với theo_lu = {not theo_lu}, không nối tiếp được. Dùng --out file khác.")


def _kiem_dong_sau(out, cot: list | None, dong_sau: bool) -> None:
    if cot is not None and ("dong_sau" in cot) != dong_sau:
        raise ValueError(f"{out} đo với dong_sau = {not dong_sau}, không nối tiếp được. Dùng --out file khác.")


def _kiem_pwr(out, cot: list | None, pwr: bool) -> None:
    if cot is not None and ("pwr" in cot) != pwr:
        raise ValueError(f"{out} đo với pwr = {not pwr}, không nối tiếp được. Dùng --out file khác.")


def ten_file(min_: bool = False, tham_so: str = "cu", c_V_gop: bool = False, theo_lu: bool = False,
             dong_sau: bool = False, pwr: bool = False, nhanh: bool = False) -> str:
    return ("kich_ban_vu" + ("_min" if min_ else "") + THAM_SO[tham_so][0] + ("_cVgop" if c_V_gop else "") + ("_lu" if theo_lu else "")
            + ("_dong" if dong_sau else "") + ("_pwr" if pwr else "") + ("_nhanh" if nhanh else "") + ".csv")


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


def cau_hinh_vu(r, nen: dict, min_: bool = False, cot_giu: str = "gio_tuong") -> dict:
    vt = vi_the_nen(nen["mep"], nen["nen_xa"], nen["nen_kia"])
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
                 tham_so: str = "cu") -> list[dict]:
    """bo_vu: cu = 29 vụ Lu (tham_so_vu.csv, mặc định), moi = 12 vụ mới từ subgraph (tham_so_vu_moi.csv), tat_ca.
    tham_so: cu = giá gốc theo block, giữ tường tới t_b (mặc định); swap = bộ file _swap, giữ tường tới t_0 (gio_giu)."""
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
        b = b[(b["k"] < k_max) & (b["sap_400"] < 0)]
        for r in b.itertuples(index=False):
            c = cau_hinh_vu(r, nen[r.vu_id], min_, cot_giu)
            gc = getattr(r, "ghi_chu", "")
            c["ghi_chu"] = gc if isinstance(gc, str) else ""
            ds.append(c)
    return ds


def _doc_da_co(f: Path) -> tuple[set, list | None]:
    if not (f.exists() and f.stat().st_size > 0):
        return set(), None
    with f.open(encoding="utf-8", newline="") as fh:
        rd = csv.DictReader(fh)
        return {tuple(row[k] for k in KHOA) for row in rd}, rd.fieldnames


def gop(out: Path) -> int:
    ds = [out] if out.exists() else []
    ds += sorted(out.parent.glob(f"{out.stem}_phan*.csv"))
    d = pd.concat([pd.read_csv(f) for f in ds], ignore_index=True).drop_duplicates(KHOA)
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


def chay(seeds: int, out: Path, nhanh: bool = False, k_max: float = 1.01, min_: bool = False,
         phan: tuple[int, int] | None = None, engine: str = "int_nhanh",
         tham_so: str = "cu", c_V_gop: bool = False, theo_lu: bool = False, dong_sau: bool = False,
         pwr: bool = False, bp: list[str] | None = None) -> None:
    if dong_sau and not theo_lu:
        raise ValueError("--dong_sau cần đi cùng --theo_lu (bể cạn thì giá phải chạy tới giới hạn lệnh)")
    warnings.filterwarnings("ignore")
    them = {} if tham_so == "cu" else {"tham_so": tham_so}
    bang = BP_VU_PWR_H if pwr else BP_VU
    bps = chon_bien_phap(bang, bp, pwr, BP_VU_PWR if pwr else BP_VU)
    ds = danh_sach_vu(k_max, min_, **them)
    if nhanh:
        ds, bps, seeds = ds[:2], bps[:2], 1
    da_co, cot = _doc_da_co(out)
    kiem_noi_tiep(out, cot, c_V_gop)
    _kiem_theo_lu(out, cot, theo_lu)
    _kiem_dong_sau(out, cot, dong_sau)
    _kiem_pwr(out, cot, pwr)
    if phan is not None:
        da_p, cot_p = _doc_da_co(file_phan(out, phan[0]))
        kiem_noi_tiep(file_phan(out, phan[0]), cot_p, c_V_gop)
        _kiem_theo_lu(file_phan(out, phan[0]), cot_p, theo_lu)
        _kiem_dong_sau(file_phan(out, phan[0]), cot_p, dong_sau)
        _kiem_pwr(file_phan(out, phan[0]), cot_p, pwr)
        da_co |= da_p
        cot = cot_p or cot
        out = file_phan(out, phan[0])
    viec = [(vu, bp, vt, sd) for vu in ds for bp in bps for vt in ("omniscient", "adaptive") for sd in range(seeds)
            if (vu["id"], bp, vt, str(sd)) not in da_co]
    if phan is not None:
        viec = viec[phan[0]::phan[1]]
    print(f"{len(ds)} vụ; {len(da_co)} lượt đã có, còn {len(viec)} lượt → {out}", flush=True)
    t0 = time.time()
    ti_so: dict[str, float] = {}
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8", newline="") as f, (chay_nhe_meta() if pwr else contextlib.nullcontext()):
        w = None
        for i, (vu, bp, vt, sd) in enumerate(viec):
            cfg_them, cot_them = {"engine": engine, **(DAT_THEO_LU if theo_lu else {}), **(CFG_PWR if pwr else {})}, None
            if dong_sau:
                cfg_them["dong_sau_sap"] = dong_cua_vu(vu["id"])
            if c_V_gop:
                h = 1.0
                if vt != "omniscient":
                    if vu["id"] not in ti_so:
                        ti_so[vu["id"]] = ti_so_kich_ban(vu, "f001", cfg_them)
                    h = ti_so[vu["id"]]
                    cfg_them[COT_C_V_GOP] = h
                cot_them = {COT_C_V_GOP: h}
            r = dong_ket_qua(vu, bp, vt, sd, None, bang, "f001", cfg_them=cfg_them, cot_them=cot_them)
            r.update(ghi_chu=vu.get("ghi_chu", ""), kho=vu["attacker_inventory"], giu_tuong=vu["t_0"] - vu["t_m"], k_that=vu["k_that"], buoc_con=vu.get("buoc_con", 1), farm_phu=vu.get("farm_phu", float("nan")))
            if theo_lu:
                r["theo_lu"] = 1
            if dong_sau:
                r["dong_sau"] = 1
            if pwr:
                r["pwr"] = 1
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
    ap.add_argument("--tham_so", choices=list(THAM_SO), default="cu", help="cu: tham_so_vu.csv (mặc định); swap: tham_so_vu_swap.csv (giá gốc theo swap, giữ tường tới t_0), file ra thêm đuôi _swap")
    ap.add_argument("--out", default=None)
    ap.add_argument("--chia", default=None, help="i/n: chạy phần i (0 ≤ i < n) của các lượt còn thiếu, ghi <out>_phan<i>.csv; mở n lệnh song song")
    ap.add_argument("--gop", action="store_true", help="gộp <out> và <out>_phan*.csv vào <out>, bỏ lượt trùng, rồi thoát")
    ap.add_argument("--c_V_gop", action="store_true",
                    help="nhân c_V của nạn nhân thích nghi với tỉ số khối lượng gộp / khối lượng farmer của kịch bản; file ra thêm đuôi _cVgop")
    ap.add_argument("--theo_lu", action="store_true", help="V5 + V13: bể cạn thì giá chạy tới giới hạn lệnh, ghi thêm thiệt hại theo ba cách lấy giá (loss_*); file ra thêm đuôi _lu")
    ap.add_argument("--dong_sau", action="store_true", help="phát lại giao dịch thật trong giờ sau cú sập (cần --theo_lu); file ra thêm đuôi _dong")
    ap.add_argument("--pwr", action="store_true", help="E7 bài TDSC: chạy thêm pwr, pwrd, pwrd1d (nền đặt tuổi 720 giờ cho mọi biện pháp); file ra thêm đuôi _pwr")
    ap.add_argument("--bp", default=None, help="chỉ chạy các biện pháp này, cách nhau dấu phẩy (ví dụ pwr,pwrd,pwrd1d; pwr*, pwrd* cần --pwr; pwr336, pwr504, pwrd336, pwrd504 chỉ chạy khi nêu ở đây); mặc định: mọi biện pháp của bảng như cũ")
    a = ap.parse_args(argv)
    ten = ten_file(a.min_, a.tham_so, a.c_V_gop, a.theo_lu, a.dong_sau, a.pwr, a.nhanh)
    out = Path(a.out or GOC / ten)
    if a.gop:
        print(f"đã gộp → {out}: {gop(out)} dòng")
    else:
        i, n = map(int, a.chia.split("/")) if a.chia else (0, 0)
        chay(a.seeds, out, a.nhanh, a.k_max, a.min_, (i, n) if a.chia else None, a.engine, a.tham_so, a.c_V_gop, a.theo_lu, a.dong_sau, a.pwr,
             None if a.bp is None else [b.strip() for b in a.bp.split(",") if b.strip()])


if __name__ == "__main__":
    main()

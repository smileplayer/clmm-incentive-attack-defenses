"""Quét ρ cho RQ1 của bài TDSC (experiment_guide E1 bước 5; Fig. 3, Sec. 7.1).

Mỗi kịch bản (30 kịch bản của lưới E2, nạn nhân fee-chasing `adaptive`, nền cũ 720 h ở t = 0):
1. lượt không trần (rho_muc = 1, ty_le = 1) cho mọi seed;
2. với mỗi ρ ∈ MUC_RHO, chia đôi tỉ lệ trần c của {"name": "cap", "ty_le": c} (Q_eff = c·Q) đến khi
   vol_farmer(c) / vol_farmer(không trần) trên seed 0 lệch ρ không quá TOL; đoán đầu c = ρ;
3. chạy mọi seed ở trần đó (lượt seed 0 lấy lại từ phép chia đôi).
`metrics/frontier.py` đọc bảng này: ρ quan sát = phí tick tường có / không trần, phần giữ lại = L_V/L_A có / không trần.

Ghi dần từng dòng; chạy lại thì bỏ các (kịch bản, mức, seed) đã có và dùng lại trần đã tìm.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
import warnings
from pathlib import Path

from scenarios.nen_chuan import NEN_BSC, dat_nen, them_co_nen
from scenarios.batch import FILE_TO_HOP

MUC_RHO = [round(0.1 * i, 1) for i in range(1, 10)]
MUC_GOC = 1.0
TOL = 0.02
MAX_LAN = 12
CFG_RHO = {"bg_tuoi_dau": 720}
VICTIM = "adaptive"


def tim_tran(f, rho: float, tol: float = TOL, max_lan: int = MAX_LAN) -> tuple[float, float]:
    """c ∈ (0, 1] với |f(c) − ρ| ≤ tol, f tăng, f(0) = 0, f(1) = 1; trả (c, f(c)) tốt nhất đã thử."""
    lo, hi, c = 0.0, 1.0, rho
    tot = None
    for _ in range(max_lan):
        v = f(c)
        if tot is None or abs(v - rho) < abs(tot[1] - rho):
            tot = (c, v)
        if abs(v - rho) <= tol:
            break
        lo, hi = (lo, c) if v > rho else (c, hi)
        c = 0.5 * (lo + hi)
    return tot


def danh_sach_kich_ban() -> list[dict]:
    return json.loads(FILE_TO_HOP.read_text(encoding="utf-8"))


def chay_mot(vu: dict, ty_le: float | None, seed: int, bien_the: str, he_so: float | None = None,
             arb_truoc: bool = False, them_co: tuple[str, ...] = ()) -> dict:
    """he_so: None = c_V gốc, không thêm cột; số = nhân c_V của nạn nhân thích nghi, ghi cột he_so_c_V_thich_nghi.
    arb_truoc: bật cfg arb_truoc_nn, ghi cột arb_truoc_nn = 1. them_co: các khóa của quet_gd2.CO_THEM cần bật, mỗi khóa một cột = 1."""
    from scenarios.quet_gd2 import COT_ARB_TRUOC, COT_C_V_GOP, dong_ket_qua
    bp = "khong" if ty_le is None else "cap_rho"
    bang = {bp: None if ty_le is None else {"name": "cap", "ty_le": ty_le}}
    cfg, cot = dict(CFG_RHO), None
    if he_so is not None:
        cfg[COT_C_V_GOP], cot = he_so, {COT_C_V_GOP: he_so}
    if arb_truoc:
        cfg[COT_ARB_TRUOC], cot = True, {**(cot or {}), COT_ARB_TRUOC: 1}
    for co in them_co:
        cfg[co], cot = True, {**(cot or {}), co: 1}
    return dong_ket_qua(vu, bp, VICTIM, seed, None, bang, bien_the, cfg, cot)


def ti_so(vu: dict, bien_the: str, arb_truoc: bool = False, them_co: tuple[str, ...] = ()) -> float:
    """Tỉ số V_gộp/V_farmer của kịch bản, đo với đúng CFG_RHO của lưới này (thêm arb_truoc_nn khi arb_truoc, và các khóa them_co)."""
    from scenarios.quet_gd2 import COT_ARB_TRUOC, ti_so_kich_ban
    cfg = dict(CFG_RHO, **({COT_ARB_TRUOC: True} if arb_truoc else {}), **{co: True for co in them_co})
    return ti_so_kich_ban({k: v for k, v in vu.items() if k != "_m_LA"}, bien_the, cfg)


def _k(m) -> float:
    return round(float(m), 6)


def lam_kich_ban(vu: dict, mod, muc: list[float], seeds: int, bien_the: str, tol: float, c_V_gop: bool,
                 da_co: set, tran: dict, vol0: float | None, arb_truoc: bool = False, them_co: tuple[str, ...] = ()):
    """Sinh từng dòng của một kịch bản, rồi ("xong", số lượt chạy). da_co: {(m, seed)} đã có; tran: {m: (c, ρ_vol0)};
    mod cung cấp chay_mot và ti_so. Tỉ số c_V gộp đo một lần, dùng cho mọi ρ, trần và seed (kể cả lúc chia đôi)."""
    from scenarios.quet_gd2 import COT_ARB_TRUOC, COT_C_V_GOP
    nho, n_chay = {}, 0
    can_lam = any((_k(m), sd) not in da_co for m in [MUC_GOC, *muc] for sd in range(seeds))
    kw_at = {**({"arb_truoc": True} if arb_truoc else {}), **({"them_co": them_co} if them_co else {})}
    h = mod.ti_so(vu, bien_the, **kw_at) if c_V_gop and can_lam else None
    kw = {**({} if h is None else {"he_so": h}), **kw_at}
    them = {**({} if h is None else {COT_C_V_GOP: h}), **({COT_ARB_TRUOC: 1} if arb_truoc else {}), **{co: 1 for co in them_co}}

    def lay(c, sd):
        nonlocal n_chay
        if (c, sd) not in nho:
            nho[(c, sd)] = mod.chay_mot(vu, None if c == MUC_GOC else c, sd, bien_the, **kw)
            n_chay += 1
        return nho[(c, sd)]

    tran = dict(tran)
    for sd in range(seeds):
        if (MUC_GOC, sd) not in da_co:
            r = lay(MUC_GOC, sd)
            yield {**r, **them, "rho_muc": MUC_GOC, "ty_le": 1.0, "rho_vol0": 1.0}
            if sd == 0:
                vol0 = r["vol_farmer"]
    for m in muc:
        if all((_k(m), sd) in da_co for sd in range(seeds)):
            continue
        if _k(m) not in tran:
            if vol0 is None:
                vol0 = lay(MUC_GOC, 0)["vol_farmer"]
            tran[_k(m)] = tim_tran(lambda c: lay(c, 0)["vol_farmer"] / vol0, m, tol)
        c, v = tran[_k(m)]
        for sd in range(seeds):
            if (_k(m), sd) not in da_co:
                yield {**lay(c, sd), **them, "rho_muc": m, "ty_le": c, "rho_vol0": v}
    yield "xong", n_chay


_HANG_DOI = None


def _khoi_con(hang_doi) -> None:
    global _HANG_DOI
    _HANG_DOI = hang_doi


def _viec_con(tham_so: tuple) -> None:
    """Chạy một kịch bản trong tiến trình con, đẩy từng dòng về hàng đợi; lỗi gửi về dạng ("loi", sid, văn bản)."""
    import importlib
    import traceback
    vu, mod_ten, muc, seeds, bien_the, tol, c_V_gop, da_co, tran, vol0, arb_truoc, them_co = tham_so
    warnings.filterwarnings("ignore")
    try:
        mod = importlib.import_module(mod_ten)
        for r in lam_kich_ban(vu, mod, muc, seeds, bien_the, tol, c_V_gop, da_co, tran, vol0, arb_truoc, them_co):
            _HANG_DOI.put(("xong", vu["id"], r[1]) if isinstance(r, tuple) else ("dong", vu["id"], r))
    except BaseException:
        _HANG_DOI.put(("loi", vu["id"], traceback.format_exc()))


def chay(out: Path, ds: list[dict] | None = None, muc: list[float] | None = None, seeds: int = 10,
         bien_the: str = "f001", tol: float = TOL, c_V_gop: bool = False, luong: int = 1,
         mod_thuc_thi: str | None = None, arb_truoc: bool = False, them_co: tuple[str, ...] = ()) -> None:
    """luong > 1: các kịch bản độc lập nhau, chạy song song theo kịch bản (spawn), tiến trình này giữ việc ghi file.
    mod_thuc_thi: tên mô-đun cung cấp chay_mot và ti_so (mặc định chính mô-đun này; để test thay bản giả)."""
    from scenarios.quet_gd2 import kiem_co_them, kiem_noi_tiep
    warnings.filterwarnings("ignore")
    kiem_co_them(out, None, them_co)
    ds = danh_sach_kich_ban() if ds is None else ds
    muc = MUC_RHO if muc is None else muc
    mod_ten = mod_thuc_thi or __name__
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cot, da_co, tran, vol0 = None, {}, {}, {}
    if out.exists() and out.stat().st_size > 0:
        with out.open(encoding="utf-8", newline="") as f:
            rd = csv.DictReader(f)
            cot = rd.fieldnames
            kiem_noi_tiep(out, cot or [], c_V_gop, arb_truoc)
            kiem_co_them(out, cot or [], them_co)
            for r in rd:
                sid, m, sd = r["scenario_id"], _k(r["rho_muc"]), int(r["seed"])
                da_co.setdefault(sid, set()).add((m, sd))
                if m != MUC_GOC:
                    tran.setdefault(sid, {})[m] = (float(r["ty_le"]), float(r["rho_vol0"]))
                if m == MUC_GOC and sd == 0:
                    vol0[sid] = float(r["vol_farmer"])
    con = sum((_k(m), sd) not in da_co.get(vu["id"], ()) for vu in ds for m in [MUC_GOC, *muc] for sd in range(seeds))
    print(f"[rho] {sum(map(len, da_co.values()))} dòng đã có, còn {con} dòng (chưa tính lượt chia đôi), "
          f"{luong} luồng → {out}")
    t0, n_chay, xong = time.time(), 0, 0
    with out.open("a", encoding="utf-8", newline="") as f:
        w = None

        def ghi(r):
            nonlocal w, cot
            if w is None:
                cot = cot or list(r)
                w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
                if f.tell() == 0:
                    w.writeheader()
            w.writerow(r)
            f.flush()

        def tien_do(them_chay):
            nonlocal xong, n_chay
            xong += 1
            n_chay += them_chay
            da = time.time() - t0
            print(f"{xong}/{len(ds)} kịch bản · {n_chay} lượt · {da:.0f}s · còn ≈ "
                  f"{da / xong * (len(ds) - xong) / 60:.1f} phút")

        def tham_so(vu):
            sid = vu["id"]
            return (vu, mod_ten, muc, seeds, bien_the, tol, c_V_gop, da_co.get(sid, set()), tran.get(sid, {}),
                    vol0.get(sid), arb_truoc, them_co)

        if luong <= 1:
            import importlib
            mod = importlib.import_module(mod_ten) if mod_thuc_thi else sys.modules[__name__]
            for vu in ds:
                _, _, *con = tham_so(vu)
                for r in lam_kich_ban(vu, mod, *con):
                    if isinstance(r, tuple):
                        tien_do(r[1])
                    else:
                        ghi(r)
        else:
            import multiprocessing as mp
            ctx = mp.get_context("spawn")
            hang = ctx.Queue()
            viec = [vu for vu in ds]
            with ctx.Pool(min(luong, max(1, len(viec))), initializer=_khoi_con, initargs=(hang,)) as pool:
                for vu in viec:
                    pool.apply_async(_viec_con, (tham_so(vu),))
                con_lai = len(viec)
                while con_lai:
                    loai, sid, nd = hang.get()
                    if loai == "dong":
                        ghi(nd)
                    elif loai == "xong":
                        con_lai -= 1
                        tien_do(nd)
                    else:
                        pool.terminate()
                        raise RuntimeError(f"kịch bản {sid} lỗi ở tiến trình con:\n{nd}")
    print(f"Xong → {out}")


def ten_file(bien_the: str, c_V_gop: bool, arb_truoc: bool, them_co: tuple[str, ...], nhanh: bool) -> Path:
    from scenarios.quet_gd2 import CO_THEM
    duoi = "".join(d for co, d in CO_THEM.items() if co in them_co)
    return Path(f"ket_qua/gd2/quet_rho_{bien_the}{'_cVgop' if c_V_gop else ''}{'_at' if arb_truoc else ''}{duoi}{'_nhanh' if nhanh else ''}.csv")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Quét ρ cho RQ1 (Fig. 3)")
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--bien_the", default=None, help="họ f001 (phí 0,01%%): f001, f001_sau045, f001_sau045_that…")
    ap.add_argument("--muc", type=float, nargs="*", default=None, help="các mức ρ (mặc định 0,1…0,9)")
    ap.add_argument("--nhanh", action="store_true", help="2 kịch bản × ρ {0,3; 0,7} × 1 seed")
    ap.add_argument("--c_V_gop", action="store_true",
                    help="nhân c_V của nạn nhân thích nghi với tỉ số V_gộp/V_farmer đo một lần cho mỗi kịch bản; file ra thêm đuôi _cVgop")
    ap.add_argument("--arb_truoc", action="store_true",
                    help="cfg arb_truoc_nn: giá bể ra khỏi tick của giá ngoài thì arbitrageur kéo về trước khi nạn nhân nạp; file ra thêm đuôi _at")
    ap.add_argument("--farmer_hai_chieu", action="store_true", help="farmer trả phí cả lượt mua lẫn lượt bán lại; file ra thêm đuôi _2chieu")
    ap.add_argument("--gia_ngoai_luc_xa", action="store_true", help="arbitrageur kéo giá bể về giá ngoài ngay trước lệnh xả; file ra thêm đuôi _gx")
    ap.add_argument("--victim_chi_nap", action="store_true", help="nạn nhân chỉ nạp thêm, không rút bớt cho tới khi tường rút; file ra thêm đuôi _cn")
    ap.add_argument("--luong", type=int, default=1, help="số tiến trình chạy song song theo kịch bản (mặc định 1)")
    ap.add_argument("--out", default=None)
    them_co_nen(ap, NEN_BSC)
    a = ap.parse_args(argv)
    dat_nen(ap, a, NEN_BSC)
    a.bien_the = a.bien_the or "f001"
    ds = danh_sach_kich_ban()
    muc, seeds = a.muc, a.seeds
    if a.nhanh:
        ds, muc, seeds = ds[:2], [0.3, 0.7], 1
    them_co = tuple(co for co in ("farmer_hai_chieu", "gia_ngoai_luc_xa", "victim_chi_nap") if getattr(a, co))
    out = Path(a.out) if a.out else ten_file(a.bien_the, a.c_V_gop, a.arb_truoc, them_co, a.nhanh)
    chay(out, ds=ds, muc=muc, seeds=seeds, bien_the=a.bien_the, c_V_gop=a.c_V_gop, luong=a.luong, arb_truoc=a.arb_truoc, them_co=them_co)


if __name__ == "__main__":
    main()

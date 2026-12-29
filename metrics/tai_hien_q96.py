"""Phát lại vụ thật bằng engine số nguyên (engine/pool_q96.py), KHÔNG đồng bộ giá giữa chừng.

Giá chỉ được đặt theo log ở swap đầu của mỗi cửa sổ dữ liệu (chỗ dữ liệu bị đứt, không có cách nào khác);
trong cửa sổ, engine tự chạy. Mỗi swap thật thử theo thứ tự:
  1. vào chính xác (amount_specified = lượng token vào ghi trong log);
  2. ra chính xác (amount_specified = −lượng token ra);
  3. vào chính xác có giới hạn giá = giá trong log (người dùng đặt sqrtPriceLimit, swap bị cắt giữa chừng).
Khớp = (amount0, amount1, sqrtPriceX96) trùng từng wei. Không khớp thì vẫn ghi theo cách 1 và đếm lệch.

Tùy chọn --mb_bo_sung <thư mục>: bù mint/burn từ lúc tạo bể (03_empirical/subgraph_analysis/ket_qua/mb_day_du/<bể10>.csv) vào dữ liệu đóng băng.
Chạy (đọc dữ liệu RPC ở 02_data/raw/rpc, chỉ đọc; kết quả ghi vào ket_qua/that/tai_hien):
  python -m metrics.tai_hien_q96 --tat_ca
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd

from metrics import ngoai_repo
from engine.pool_q96 import PoolQ96

VU_RPC = ngoai_repo.RAW_RPC / "vu"
RA = Path(__file__).resolve().parents[1] / "ket_qua" / "that" / "tai_hien"
PHI_THU = (100, 500, 2500, 10000)


def _i(x) -> int:
    s = str(x).strip()
    return int(float(s)) if "e" in s.lower() else (int(s) if s not in ("", "nan", "None") else 0)


def doc(vao: Path) -> tuple[pd.DataFrame, list[tuple[int, int]]]:
    from metrics.tai_hien_vu import cua_so_swap, doc_su_kien
    return doc_su_kien(vao), cua_so_swap(vao)


def them_mb_bo_sung(d: pd.DataFrame, mb: pd.DataFrame) -> pd.DataFrame:
    """Thêm mint/burn từ lịch sử đầy đủ (subgraph: kind, block, log_index, tickLower, tickUpper, amount) vào `d`.

    Chỉ thêm dòng chưa có trong `d` (khóa block, log_index của mint/burn), có L > 0 và block ≤ block lớn nhất của `d`.
    Dòng thêm không có tx_index, nên sắp lại theo (block, log_index); log_index là chỉ số trong block nên đúng thứ tự."""
    top = int(d["block"].max())
    m = mb.copy()
    m["kind"] = m["kind"].str.lower()
    m["liquidity"] = [str(int(str(x).split(".")[0])) for x in m["amount"]]
    m = m[(m["liquidity"] != "0") & (m["block"].astype(int) <= top)]
    co = d[d["kind"].isin(["mint", "burn"])]
    da_co = set(zip(co["block"].astype(int), co["log_index"].astype(int)))
    m = m[[(int(b), int(i)) not in da_co for b, i in zip(m["block"], m["log_index"])]]
    m = m.drop_duplicates(["block", "log_index", "kind"])
    them = pd.DataFrame(dict(kind=m["kind"], block=m["block"].astype(int), tx_index=0, log_index=m["log_index"].astype(int),
                             tick_lower=m["tickLower"], tick_upper=m["tickUpper"], liquidity=m["liquidity"]))
    out = pd.concat([d, them], ignore_index=True)
    return out.sort_values(["block", "log_index"], kind="stable").reset_index(drop=True)


def _khop(p: PoolQ96, zfo: bool, a0: int, a1: int, z_log: int, gioi_han_du: bool = False) -> str | None:
    vao, ra = (a0, a1) if zfo else (a1, a0)
    thu = [("vao", vao, None), ("ra", ra, None), ("gioi_han", vao, z_log)]
    if gioi_han_du:
        thu.append(("gioi_han", 2 * vao + 1, z_log))
    for ten, spec, lim in thu:
        if spec == 0:
            continue
        try:
            kq = p.swap(zfo, spec, lim, ghi=False)
        except (ValueError, ArithmeticError):
            continue
        if kq == (a0, a1) and p.sau_hoi[0] == z_log:
            p.sqrt_price_x96, p.tick, p.liquidity = p.sau_hoi
            return ten
    return None


def phat_lai(d: pd.DataFrame, cua_so: list[tuple[int, int]], phi: int, toi_da: int | None = None, gioi_han_du: bool = False) -> dict:
    sw_idx = d.index[d["kind"] == "swap"]
    if not cua_so:
        cua_so = [(int(d.at[sw_idx[0], "block"]), int(d.at[sw_idx[-1], "block"]))]
    dau = [a for a, _ in cua_so]
    p: PoolQ96 | None = None
    cs = -1
    dem = dict(n_swap=0, khop_vao=0, khop_ra=0, khop_gioi_han=0, lech=0, n_reset=0, L_reset_lech=0,
               burn_thieu=0, mint_bo=0, lech_gia_max=0.0, L_lech_sau_swap=0)
    lech_dau = None
    cho = []
    for r in d.itertuples(index=False):
        if r.kind != "swap":
            L = _i(r.liquidity)
            if L <= 0:
                continue
            lo, hi = int(r.tick_lower), int(r.tick_upper)
            dL = L if r.kind == "mint" else -L
            if p is None:
                cho.append((lo, hi, dL))
                continue
            try:
                p.modify(lo, hi, dL)
            except ValueError:
                dem["burn_thieu" if dL < 0 else "mint_bo"] += 1
            continue
        z_log, t_log, L_log = _i(r.sqrt_price_x96), int(r.tick), _i(r.liquidity_active)
        moi_cs = max((i for i, a in enumerate(dau) if r.block >= a), default=0)
        if p is None:
            p = PoolQ96(phi, z_log)
            for lo, hi, dL in cho:
                try:
                    p.modify(lo, hi, dL)
                except ValueError:
                    dem["burn_thieu" if dL < 0 else "mint_bo"] += 1
        if moi_cs != cs:
            cs = moi_cs
            p.dat_gia(z_log, t_log)
            dem["n_reset"] += 1
            dem["L_reset_lech"] += int(p.liquidity != L_log)
            continue
        a0, a1 = _i(r.amount0), _i(r.amount1)
        if a0 == 0 and a1 == 0:
            continue
        dem["n_swap"] += 1
        zfo = a0 > 0
        ten = _khop(p, zfo, a0, a1, z_log, gioi_han_du)
        if ten:
            dem["khop_" + ten] += 1
        else:
            dem["lech"] += 1
            try:
                p.swap(zfo, a0 if zfo else a1)
            except (ValueError, ArithmeticError):
                pass
            sai = abs((p.sqrt_price_x96 / z_log) ** 2 - 1)
            dem["lech_gia_max"] = max(dem["lech_gia_max"], sai)
            if lech_dau is None:
                lech_dau = dict(block=int(r.block), log_index=int(r.log_index), tick_log=t_log, tick_q96=p.tick,
                                L_log=L_log, L_q96=p.liquidity, sai_gia=sai)
        dem["L_lech_sau_swap"] += int(p.liquidity != L_log)
        if toi_da and dem["n_swap"] >= toi_da:
            break
    dem["ti_le_khop"] = 1 - dem["lech"] / max(dem["n_swap"], 1)
    dem["lech_dau"] = lech_dau
    return dem


def chon_phi(d: pd.DataFrame, cua_so) -> int:
    tot = max(PHI_THU, key=lambda f: phat_lai(d, cua_so, f, toi_da=300)["ti_le_khop"])
    return tot


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vao", nargs="*", default=[])
    ap.add_argument("--tat_ca", action="store_true")
    ap.add_argument("--goc_vu", default=str(VU_RPC), help="thư mục chứa các vụ, dùng với --tat_ca")
    ap.add_argument("--mb_bo_sung", default=None,
                    help="thư mục chứa <bể10>.csv (kéo bằng 03_empirical/subgraph_analysis/s5_mb_day_du.py): bù mint/burn từ lúc tạo bể")
    ap.add_argument("--gioi_han_du", action="store_true",
                    help="thử thêm: swap cắt ở giá giới hạn với lượng vào chỉ định dư (log chỉ ghi lượng đã dùng)")
    ap.add_argument("--out", default=str(RA / "tom_tat_q96.csv"))
    a = ap.parse_args()
    out = Path(a.out).resolve()
    mb_dir = Path(a.mb_bo_sung).resolve() if a.mb_bo_sung else None
    ds = [Path(x).resolve() for x in a.vao]
    if a.tat_ca:
        ds += sorted(p.resolve() for p in Path(a.goc_vu).iterdir()
                     if p.is_dir() and not p.name.endswith("_nhanh") and (p / "swap_day_du.csv").exists())
    bang = []
    for vao in ds:
        t0 = time.time()
        d, cs = doc(vao)
        if mb_dir is not None:
            f_mb = mb_dir / f"{vao.name.split('_')[0][:10]}.csv"
            if f_mb.exists():
                d = them_mb_bo_sung(d, pd.read_csv(f_mb, dtype={"amount": str}))
        phi = chon_phi(d, cs)
        kq = phat_lai(d, cs, phi, gioi_han_du=a.gioi_han_du)
        ld = kq.pop("lech_dau") or {}
        bang.append(dict(thu_muc=vao.name, phi=phi, **kq, **{f"lech_dau_{k}": v for k, v in ld.items()},
                         giay=round(time.time() - t0)))
        print(f"== {vao.name}: phí {phi}, {kq['n_swap']} swap, khớp từng wei {kq['ti_le_khop']:.6%} "
              f"(vào {kq['khop_vao']}, ra {kq['khop_ra']}, giới hạn {kq['khop_gioi_han']}), lệch {kq['lech']}, "
              f"giá lệch max {kq['lech_gia_max']:.1e}; {kq['n_reset']} cửa sổ, L lệch lúc đặt giá {kq['L_reset_lech']}; "
              f"burn thiếu {kq['burn_thieu']}; {time.time() - t0:.0f}s", flush=True)
        out.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(bang).to_csv(out, index=False)


if __name__ == "__main__":
    main()

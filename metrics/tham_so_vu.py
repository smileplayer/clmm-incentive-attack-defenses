from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from engine.tick_math import MAX_TICK, MIN_TICK
from metrics.so_bai_goc import BANG, VU
from metrics.tai_hien_vu import doc_su_kien
from metrics.thoi_gian_block import block_cach, gio_giua
from scenarios.tai_vu_that import doc_bang_vu

GOC = Path(__file__).resolve().parents[1]
RA = GOC / "ket_qua" / "that" / "tham_so_vu.csv"
RA_NEN = GOC / "ket_qua" / "that" / "tham_so_vu_nen.json"
MEP = [0, 10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000, MAX_TICK]
CUA_SO_SAP, CUA_SO_2H, TRUOC_XA, BO_TRUOC_RUT = 300, 7200, 37.5, 900
CUA_SO_VWAP = 3600
CACH_GOC = ("block", "swap")
LU_BREACH = GOC.parents[1] / "00_Bai_goc" / "submission" / "Part1" / "15-tick_breach_report.json"


def huong_lu(f: Path = LU_BREACH) -> dict[tuple[str, int], int]:
    """(pool chữ thường, tick_lower) → huong theo `which_token` của Lu (các vụ status breached)."""
    kq: dict[tuple[str, int], int] = {}
    for x in json.loads(Path(f).read_text(encoding="utf-8"))["breached"]:
        k = (x["pool"].lower(), int(x["tick_key_used"].split("_")[0]))
        h = -1 if x["which_token"] == "token0" else 1
        if kq.setdefault(k, h) != h:
            raise ValueError(f"artifact Lu có hai hướng cho {k}")
    return kq


def huong_tu_swap(sw: pd.DataFrame, vu) -> int:
    """Dự phòng khi vụ không có trong artifact Lu: tick của swap cuối tới t_b + 5 phút nằm dưới tường → −1, trên → +1.
    (Trước 10/12/2026 suy từ swap ở đúng tick tường trong 2 giờ trước t_b; đổi cửa sổ làm lật hướng vụ 0xbaf9_-41499.)"""
    s = sw[sw["block"] <= block_cach(vu.t_b, CUA_SO_SAP)]
    return -1 if int(s["tick"].iloc[-1]) < int(vu.tick_lower) else 1


def ban_do(ev: pd.DataFrame, den_block: int, bo: tuple[int, int] | None = None) -> tuple[np.ndarray, np.ndarray]:
    e = ev[ev["block"] <= den_block]
    if bo is not None:
        e = e[~((e["tick_lower"] == bo[0]) & (e["tick_upper"] == bo[1]))]
    dau = np.where(e["kind"] == "mint", 1.0, -1.0) * e["L"].to_numpy()
    net = pd.concat([pd.Series(dau, index=e["tick_lower"].to_numpy()), pd.Series(-dau, index=e["tick_upper"].to_numpy())])
    net = net.groupby(level=0).sum().sort_index()
    return net.index.to_numpy(dtype=float), np.maximum(net.cumsum().to_numpy(), 0.0)


def l_tuong_duong(mep: np.ndarray, L: np.ndarray, a: float, b: float) -> float:
    if b <= a or len(mep) == 0:
        return 0.0
    diem = np.unique(np.concatenate([[a, b], mep[(mep > a) & (mep < b)]]))
    z = 1.0001 ** ((diem - a) / 2)
    chi_so = np.searchsorted(mep, diem[:-1], side="right") - 1
    Ld = np.where(chi_so >= 0, L[np.clip(chi_so, 0, len(L) - 1)], 0.0)
    return float((Ld * np.diff(z)).sum() / (z[-1] - z[0]))


def ho_so_nen(mep: np.ndarray, L: np.ndarray, tick_tuong: int, huong: int, mep_dung: bool = False,
              cac_mep: list[int] | None = None) -> tuple[list[float], list[float]]:
    """L trung bình từng dải `cac_mep` (mặc định MEP) ở phía xả và phía kia. Mô phỏng (vi_the_nen) đặt tường ở [0, 1), xả xuống, tick tường
    thuộc phía kia. mep_dung: lấy mép đúng như thế cho cả hai hướng; mặc định False giữ cách cũ, mép luôn ở
    tick_tuong + 1, nên vụ sập xuống (huong −1) bị lệch một tick."""
    goc = tick_tuong if mep_dung and huong < 0 else tick_tuong + 1
    ds = MEP if cac_mep is None else cac_mep

    def dai(i: int, phia: int) -> tuple[float, float]:
        lo, hi = ds[i], ds[i + 1]
        if phia > 0:
            return min(goc + lo, MAX_TICK), min(goc + hi, MAX_TICK)
        return max(goc - hi, MIN_TICK), max(goc - lo, MIN_TICK)
    xa = [l_tuong_duong(mep, L, *dai(i, huong)) for i in range(len(ds) - 1)]
    kia = [l_tuong_duong(mep, L, *dai(i, -huong)) for i in range(len(ds) - 1)]
    return xa, kia


GIO_GIU_LAU = 1000.0
TY_LE_CUNG_BLOCK = 0.9


def ghi_chu_vu(d: pd.DataFrame, vu, gio_tuong: float) -> str:
    """Cờ chú thích vụ (không loại vụ): tuong_mint_burn_cung_block nếu ≥ 90% thanh khoản burn trong tường (đúng
    khoảng tick, block t_m..t_b) nằm cùng block và cùng chủ với một mint (giống JIT hơn tường thật);
    tuong_giu_lau nếu không thuộc nhóm đó mà giữ > 1.000 giờ. Rỗng nếu không có cờ. d cần cột block, kind, owner,
    tick_lower, tick_upper, L (burn/mint)."""
    t = d[(d["tick_lower"] == vu.tick_lower) & (d["tick_upper"] == vu.tick_upper) & (d["block"] >= vu.t_m)
          & (d["block"] <= vu.t_b) & d["kind"].isin(["mint", "burn"])]
    bu, mi = t[t["kind"] == "burn"], t[t["kind"] == "mint"]
    if len(bu) and bu["L"].sum() > 0:
        cap = set(zip(mi["block"], mi["owner"]))
        cung = bu[[(b, o) in cap for b, o in zip(bu["block"], bu["owner"])]]["L"].sum()
        if cung / bu["L"].sum() >= TY_LE_CUNG_BLOCK:
            return "tuong_mint_burn_cung_block"
    return "tuong_giu_lau" if gio_tuong > GIO_GIU_LAU else ""


def block_rut_dau(trong: pd.Series, t_b: int) -> int:
    """t_0 của Lu: block của sự kiện đầu tiên SAU đỉnh thanh khoản tường mà tổng L ≤ 95% đỉnh; không có thì t_b.
    `trong`: tổng L sau từng sự kiện trong t_m..t_b (index = block). Nhiều đỉnh bằng nhau (sai số cộng dồn số thực
    < 1e-9) thì lấy đỉnh cuối."""
    x = trong.to_numpy()
    if len(x) == 0 or x.max() <= 0:
        return int(t_b)
    i = np.flatnonzero(x >= x.max() * (1 - 1e-9))[-1] + 1
    rut = np.flatnonzero(x[i:] <= 0.95 * x.max())
    return int(trong.index[i + rut[0]]) if len(rut) else int(t_b)


def sap_vwap(sw: pd.DataFrame, t_b: int, huong: int, gia_goc: float, moc: pd.DataFrame | None = None) -> float:
    """VWAP giá Alpha trong [t_b, t_b + 1 giờ] so với giá gốc, trừ 1; không có khối lượng thì NaN."""
    s = sw[(sw["block"] >= t_b) & (sw["block"] <= block_cach(t_b, CUA_SO_VWAP, moc))]
    alpha, kia = (s["a0"], s["a1"]) if huong < 0 else (s["a1"], s["a0"])
    tong = float(alpha.abs().sum())
    return float(kia.abs().sum()) / tong / gia_goc - 1 if tong > 0 else float("nan")


def mot_vu(d: pd.DataFrame, vu, LA_goc: float, moc: pd.DataFrame | None = None, huong: int | None = None,
           cach_goc: str = "block") -> dict:
    """Giờ (gio_tuong, gio_giu, gio_do_farm) lấy từ timestamp thật trong `moc` (block, ts); thiếu moc thì theo mốc nâng cấp BSC
    (metrics/thoi_gian_block.py). Trước 10/12/2026 gán cứng 0,75 giây/block, sai ×2 cho các vụ trước 30/06/2025.
    cach_goc: "block" = giá gốc là swap cuối của cả block b0 (có khi đã vượt tường); "swap" = đúng swap cuối chưa vượt
    tường, "sau" là các swap đứng sau nó kể cả cùng block; không có swap nào chưa vượt thì lấy giá ở biên tường.
    "swap" cũng lấy mép nền đúng cho vụ sập xuống (ho_so_nen, mep_dung)."""
    if cach_goc not in CACH_GOC:
        raise ValueError(f"cach_goc không hợp lệ: {cach_goc}")
    ev, sw = d[d["kind"] != "swap"], d[d["kind"] == "swap"]
    b_sap, b_2h = block_cach(vu.t_b, CUA_SO_SAP), block_cach(vu.t_b, CUA_SO_2H)
    if huong is None:
        huong = huong_tu_swap(sw, vu)
        warnings.warn(f"{vu.vu_id}: không có trong artifact Lu, huong = {huong} suy từ swap", UserWarning)
    chua_vuot = sw["tick"] >= vu.tick_lower if huong < 0 else sw["tick"] <= vu.tick_lower
    vi_tri = np.flatnonzero((chua_vuot & (sw["block"] <= vu.t_b)).to_numpy())
    goc_gia = cach_goc
    if len(vi_tri):
        b0 = int(sw["block"].iloc[vi_tri[-1]])
    else:
        b0 = int(vu.t_b) - 1
        if cach_goc == "swap":
            goc_gia = "bien_tuong"
        warnings.warn(f"{vu.vu_id}: không có swap nào chưa vượt tường trước t_b; b0 = t_b − 1", UserWarning)
    n_truoc = vi_tri[-1] + 1 if goc_gia == "swap" else int((sw["block"] <= b0).sum())
    truoc, con_lai = sw.iloc[:n_truoc], sw.iloc[n_truoc:]
    sau = con_lai[con_lai["block"] <= b_sap]
    sau2 = con_lai[con_lai["block"] <= b_2h]
    if sau.empty or (truoc.empty and goc_gia != "bien_tuong"):
        return dict(vu_id=vu.vu_id, loi="thiếu swap quanh t_b")
    if goc_gia == "bien_tuong":
        tick0 = int(vu.tick_lower)
        z0 = 1.0001 ** ((tick0 if huong < 0 else tick0 + 1) / 2)
    else:
        z0, tick0 = float(truoc["sqrtP"].iloc[-1]), int(truoc["tick"].iloc[-1])
    can_p0 = z0 if huong < 0 else 1 / z0
    p = (lambda s: s["sqrtP"] ** 2 if huong < 0 else 1 / s["sqrtP"] ** 2)
    gia_goc = p({"sqrtP": z0})
    tuong = ev[(ev["tick_lower"] == vu.tick_lower) & (ev["tick_upper"] == vu.tick_upper)]
    dau = np.where(tuong["kind"] == "mint", 1.0, -1.0) * tuong["L"].to_numpy()
    luy = pd.Series(np.cumsum(dau), index=tuong["block"].to_numpy())
    trong = luy[(luy.index >= vu.t_m) & (luy.index <= vu.t_b)]
    L_dinh = float(trong.max()) if len(trong) else 0.0
    L_V = max(float(luy[luy.index <= vu.t_b].iloc[-1]) if (luy.index <= vu.t_b).any() else 0.0, 0.0)
    L_A = LA_goc if LA_goc and LA_goc > 0 else max(L_dinh - L_V, 0.0)
    mep, L = ban_do(ev, vu.t_b, bo=(vu.tick_lower, vu.tick_upper))
    nen_xa, nen_kia = ho_so_nen(mep, L, int(vu.tick_lower), huong, mep_dung=cach_goc == "swap")
    cs = sau
    D_vao = float((cs["a0"] if huong < 0 else cs["a1"]).sum())
    fm = sw[(sw["block"] >= block_cach(b0, -CUA_SO_2H)) & (sw["block"] < block_cach(b0, -BO_TRUOC_RUT))]
    gio_block = int(fm["block"].max() - fm["block"].min()) if len(fm) > 1 else 0
    gio = gio_giua(fm["block"].min(), fm["block"].max(), moc) if len(fm) > 1 else 0.0
    Qt = float((fm["a1"] if huong < 0 else fm["a0"]).abs().sum())
    gio_tuong = gio_giua(vu.t_m, vu.t_b, moc)
    return dict(vu_id=vu.vu_id, ghi_chu=ghi_chu_vu(ev, vu, gio_tuong), huong=huong, tick_truoc=tick0, block_truoc=b0, block_day=int(sau.loc[p(sau).idxmin(), "block"]), tick_tuong=int(vu.tick_lower),
                gio_tuong=gio_tuong, L_A=L_A, L_A_nguon="bai_goc" if LA_goc and LA_goc > 0 else "dinh",
                L_dinh=L_dinh, L_V=L_V, k=1 / (1 + L_V / L_A) ** 2 if L_A > 0 else float("nan"),
                xa=D_vao * can_p0 / L_A if L_A > 0 else float("nan"),
                farm_24h=(Qt / 2 / gio * 24) / can_p0 / L_A if gio > 0 and L_A > 0 else float("nan"), gio_do_farm=gio, gio_do_farm_block=gio_block,
                sap_400=float(p(sau).min() / gia_goc - 1), sap_2h=float(p(sau2).iloc[-1] / gia_goc - 1),
                nen_xa=[x / L_A if L_A > 0 else float("nan") for x in nen_xa],
                nen_kia=[x / L_A if L_A > 0 else float("nan") for x in nen_kia],
                goc_gia=goc_gia, sap_vwap1h=sap_vwap(sw, vu.t_b, huong, gia_goc, moc),
                gio_giu=gio_giua(vu.t_m, block_rut_dau(trong, vu.t_b), moc))


GOC_04 = GOC.parents[1] / "04_Simulator" / "ket_qua" / "that"


def _nguon(ten: str) -> Path:
    tai_cho = GOC / "ket_qua" / "that" / ten
    return tai_cho if tai_cho.exists() else GOC_04 / ten


def doc_moc(thu_muc: Path) -> pd.DataFrame | None:
    f = Path(thu_muc) / "moc.csv"
    return pd.read_csv(f) if f.exists() else None


def vu_goc() -> Path:
    return VU if VU.exists() else _nguon("vu")


GOC_MOI = GOC / "ket_qua" / "that" / "vu_moi"
BANG_MOI = GOC_MOI / "bang_vu_moi.csv"
RA_MOI = GOC / "ket_qua" / "that" / "tham_so_vu_moi.csv"
RA_NEN_MOI = GOC / "ket_qua" / "that" / "tham_so_vu_moi_nen.json"


def duong_dan(bo_vu: str = "cu", cach_goc: str = "block") -> dict:
    """Đường dẫn vào/ra theo bộ vụ: cu = 29 vụ Lu (mặc định, như trước), moi = 12 vụ mới. cach_goc = "swap" thì file
    ra có đuôi _swap."""
    if cach_goc not in CACH_GOC:
        raise ValueError(f"cach_goc không hợp lệ: {cach_goc}")
    if bo_vu == "cu":
        dd = dict(bang=None, goc_vu=None, ra=RA, ra_nen=RA_NEN)
    elif bo_vu == "moi":
        dd = dict(bang=BANG_MOI, goc_vu=GOC_MOI, ra=RA_MOI, ra_nen=RA_NEN_MOI)
    else:
        raise ValueError(f"bo_vu không hợp lệ: {bo_vu}")
    if cach_goc == "swap":
        ten = f"{dd['ra'].stem}_swap"
        dd.update(ra=dd["ra"].with_name(f"{ten}.csv"), ra_nen=dd["ra_nen"].with_name(f"{ten}_nen.json"))
    return dd


def bang_vu(nguon: Path | None = None) -> pd.DataFrame:
    """Không truyền: 29 vụ Lu (bảng md + so_bai_goc.csv). Truyền `nguon`: bảng CSV có sẵn các cột vu_id, pool,
    tick_lower, tick_upper, t_m, t_b (block), thu_muc, LA_goc, n_nan_nhan_goc (tùy chọn huong)."""
    if nguon is not None:
        return pd.read_csv(nguon, dtype={"LA_goc": str})
    s = pd.read_csv(_nguon("so_bai_goc.csv"))
    return doc_bang_vu(BANG).merge(s[["vu_id", "thu_muc", "LA_goc", "n_nan_nhan_goc"]], on="vu_id")


def _huong_bang(v, hl: dict) -> int | None:
    h = getattr(v, "huong", None)
    if h is not None and pd.notna(h):
        return int(h)
    return hl.get((v.pool.lower(), int(v.tick_lower)))


def chay(ra: Path | None = None, ra_nen: Path | None = None, bang: Path | None = None, goc_vu: Path | None = None,
         cach_goc: str = "block") -> pd.DataFrame:
    """ra, ra_nen bỏ trống: file mặc định của bộ 29 vụ theo cach_goc (xem duong_dan)."""
    md = duong_dan("cu", cach_goc)
    ra, ra_nen = ra or md["ra"], ra_nen or md["ra_nen"]
    vu, g0, hl = bang_vu(bang), (Path(goc_vu) if goc_vu is not None else vu_goc()), huong_lu()
    dong = []
    for th, g in vu[vu["thu_muc"] != "THIẾU"].groupby("thu_muc"):
        d = doc_su_kien(g0 / th)
        moc = doc_moc(g0 / th)
        for v in g.itertuples(index=False):
            r = mot_vu(d, v, float(v.LA_goc) if pd.notna(v.LA_goc) else 0.0, moc=moc, huong=_huong_bang(v, hl),
                       cach_goc=cach_goc)
            dong.append(dict(r, thu_muc=th, n_nan_nhan_goc=int(v.n_nan_nhan_goc)))
            print(f"{v.vu_id}: k = {r.get('k', float('nan')):.3g}, xả {r.get('xa', float('nan')):.3g}, sập 5 phút (cột sap_400) {r.get('sap_400', float('nan')):.1%}", flush=True)
    b = pd.DataFrame(dong)
    ra.parent.mkdir(parents=True, exist_ok=True)
    b.drop(columns=["nen_xa", "nen_kia"], errors="ignore").to_csv(ra, index=False, encoding="utf-8")
    nen = {r["vu_id"]: dict(mep=MEP, nen_xa=r["nen_xa"], nen_kia=r["nen_kia"]) for r in dong if "nen_xa" in r}
    ra_nen.write_text(json.dumps(nen), encoding="utf-8")
    return b


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--bo_vu", default="cu", choices=["cu", "moi"],
                    help="cu: 29 vụ Lu → tham_so_vu.csv (mặc định); moi: 12 vụ mới → tham_so_vu_moi.csv")
    ap.add_argument("--cach_goc", default="block", choices=CACH_GOC,
                    help="giá gốc: block = swap cuối của block b0 (mặc định); swap = đúng swap cuối chưa vượt tường, "
                         "file ra thêm đuôi _swap")
    ap.add_argument("--bang", default=None, help="bảng vụ CSV thay thế (ghi đè --bo_vu)")
    ap.add_argument("--goc_vu", default=None, help="thư mục chứa các thư mục vụ (ghi đè --bo_vu)")
    ap.add_argument("--ra", default=None)
    ap.add_argument("--ra_nen", default=None)
    a = ap.parse_args()
    dd = duong_dan(a.bo_vu, a.cach_goc)
    dd.update({k: Path(x) for k, x in (("bang", a.bang), ("goc_vu", a.goc_vu), ("ra", a.ra), ("ra_nen", a.ra_nen)) if x})
    b = chay(**dd, cach_goc=a.cach_goc)
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(b[["vu_id", "n_nan_nhan_goc", "huong", "goc_gia", "gio_tuong", "gio_giu", "L_A_nguon", "k", "xa", "farm_24h", "sap_400", "sap_2h",
             "sap_vwap1h"]]
          .to_string(index=False, float_format=lambda x: f"{x:.3g}"))

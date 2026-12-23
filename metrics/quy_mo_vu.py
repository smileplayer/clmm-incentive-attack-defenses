from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

from scenarios.quet_vu_that import L_A_MP, vu_con_tuong
from scenarios.tai_vu_that import _o

GOC = Path(__file__).resolve().parents[1]
BAI_GOC = next((p / "00_Bai_goc" for p in (GOC.parent, GOC.parents[1]) if (p / "00_Bai_goc").is_dir()), GOC.parent / "00_Bai_goc")
BANG = BAI_GOC / "manual-validation-events-table.md"
TOP5 = BAI_GOC / "top5-pool-loss-tb.md"
VAO = GOC / "ket_qua" / "that" / "kich_ban_vu.csv"
RA = GOC / "ket_qua" / "that" / "quy_mo_vu.csv"
THAM_SO = GOC / "ket_qua" / "that" / "tham_so_vu.csv"


def _f(x: str) -> float:
    x = str(x).strip()
    return float(x) if x not in ("", "nan") else 0.0


def doc_thiet_hai_that(bang: Path = BANG, top5: Path = TOP5) -> pd.DataFrame:
    dong_ = []
    for d in Path(bang).read_text(encoding="utf-8").splitlines():
        if not d.startswith("| `0x"):
            continue
        c = [_o(x) for x in d.strip().strip("|").split("|")]
        c += [""] * (15 - len(c))
        s3 = _f(c[10]) + _f(c[12]) + _f(c[14])
        dong_.append(dict(vu_id=c[0].lower()[:6] + "_" + str(int(c[1])), n_victim=int(c[7]), thiet_hai_that_usd=s3,
                          chinh_xac=int(c[7]) <= 3))
    out = pd.DataFrame(dong_)
    if Path(top5).exists():
        for d in Path(top5).read_text(encoding="utf-8").splitlines():
            m = re.match(r"\|\s*`(0x[0-9a-fA-F]{2,}).*?`\s*\|\s*(-?\d+)\s*\|.*\|\s*([\d.]+)\s*\|\s*$", d)
            if m:
                k = m.group(1).lower()[:6] + "_" + m.group(2)
                i = out.index[out["vu_id"] == k]
                out.loc[i, ["thiet_hai_that_usd", "chinh_xac"]] = [float(m.group(3)), True]
    return out


BE_WBNB = ("0x7d94", "0xce94", "0xf8f0")


def he_so_usd(tham_so: pd.DataFrame) -> pd.Series:
    """USD ứng với một token1 của mô phỏng, theo vu_id. Mô phỏng đặt mọi vụ ở tường L_A_MP, giá 1; bể thật có tường L_A,
    giá Alpha P nên tiền quote của cùng một cú sập gấp L_A/L_A_MP·√P lần, chia 10^18 (quote là stablecoin 18 chữ số; bể WBNB ra NaN).
    Alpha là token0 (huong −1): P = 1,0001^tick; Alpha là token1 (huong +1): P = 1,0001^−tick."""
    P = 1.0001 ** (-tham_so["huong"] * tham_so["tick_tuong"].astype(float))
    h = (tham_so["L_A"] / L_A_MP * np.sqrt(P) / 1e18).where(~tham_so["vu_id"].str.startswith(BE_WBNB))
    return pd.Series(h.to_numpy(), index=tham_so["vu_id"].to_numpy())


def tham_so_tuong_that(tham_so: pd.DataFrame, moc_ben: bool = False) -> pd.DataFrame:
    """Bảng tham số cho file chạy với --tuong_that: chỉ các vụ còn tường lúc rút, L_A là tường đo lúc rút (mô phỏng đặt đúng
    mức đó bằng L_A_MP) và gio_giu tính tới lúc rút hẳn. Dùng L_A của bảng gốc thì hệ số USD sai tới 62 lần giữa các vụ.
    moc_ben: file chạy với --moc_ben (số đo theo lần giá rời tick từ 10 phút)."""
    con = {x["vu_id"]: x for x in vu_con_tuong("_v2" if moc_ben else "")}
    t = tham_so[tham_so.vu_id.isin(con)]
    return t.assign(L_A=[con[v]["L_tuong"] for v in t.vu_id], gio_giu=[float(con[v]["giu"]) for v in t.vu_id])


def kiem_du_luot(d: pd.DataFrame, cot: list[str]) -> None:
    """Mọi (vụ, loại nạn nhân) phải có cùng tập seed ở mọi biện pháp, không trùng lượt, không ô trống ở `cot`. Thiếu một
    seed mà vẫn lấy trung bình thì hai vế của phần trăm cắt đo trên hai tập seed khác nhau."""
    khoa = ["scenario_id", "bp", "victim_type", "seed"]
    if d.duplicated(khoa).any():
        raise ValueError(f"trùng {int(d.duplicated(khoa).sum())} lượt")
    if d[cot].isna().any(axis=None):
        raise ValueError(f"có ô trống ở cột {list(d[cot].columns[d[cot].isna().any()])}")
    for (vu, vt), g in d.groupby(["scenario_id", "victim_type"]):
        tap = g.groupby("bp").seed.agg(frozenset).reindex(d.bp.unique())
        du = frozenset(g.seed)
        thieu = [b for b, s in tap.items() if s != du]
        if thieu:
            raise ValueError(f"thiếu seed ở vụ {vu}, {vt}, biện pháp {thieu}")


def _doi_usd(g: pd.DataFrame, he_so: pd.Series) -> pd.DataFrame:
    """g: hàng = vụ, đơn vị token1 mô phỏng của từng vụ. Vụ không có hệ số hoặc có ô trống thì báo lỗi: bỏ qua lặng lẽ sẽ
    cộng thiếu vụ, và ô trống cộng thành 0 USD."""
    h = he_so.reindex(g.index)
    if h.isna().any():
        raise ValueError(f"chưa có hệ số USD cho vụ {list(g.index[h.isna()])} (bể quote WBNB, hoặc vụ không có trong bảng tham số)")
    if g.isna().any(axis=None):
        raise ValueError(f"thiếu số liệu ở vụ {list(g.index[g.isna().any(axis=1)])}, cột {list(g.columns[g.isna().any()])}")
    return g.mul(h, axis=0)


def cat_gop_usd(g: pd.DataFrame, he_so: pd.Series, goc: str = "khong") -> pd.Series:
    """Phần trăm bị cắt của tổng USD mô phỏng qua các vụ trong g (cột = biện pháp), so với cột goc. Hệ số nhân từng vụ
    TRƯỚC khi cộng, vì một token1 mô phỏng ứng với số USD khác nhau tùy vụ (he_so_usd)."""
    t = _doi_usd(g, he_so).sum()
    return 100 * (1 - t / t[goc])


def ti_trong_usd(goc: pd.Series, he_so: pd.Series) -> pd.Series:
    """Phần (%) của từng vụ trong tổng USD mô phỏng."""
    u = _doi_usd(goc.to_frame(), he_so).iloc[:, 0]
    return 100 * u / u.sum()


def bang(vao: pd.DataFrame, that: pd.DataFrame, tham_so: pd.DataFrame | None = None) -> pd.DataFrame:
    """tham_so (bảng tham_so_vu): thêm he_so_usd và thiet_hai_sim_usd. Chỉ cột USD so được giữa các vụ."""
    s = vao[vao["bp"] == "khong"].copy()
    s["vu_id"] = s["scenario_id"].str.replace("VU_", "", regex=False)
    g = (s.groupby(["scenario_id", "vu_id", "victim_type"])
         .agg(k=("k_that", "first"), n_seed=("seed", "nunique"), thiet_hai_sim_token1=("victim_loss_full", "median"))
         .reset_index())
    g = g.merge(that, on="vu_id", how="left")
    g["ty_so"] = g["thiet_hai_sim_token1"] / g["thiet_hai_that_usd"].where(g["thiet_hai_that_usd"] > 0)
    cot = ["scenario_id", "victim_type", "k", "n_seed", "thiet_hai_sim_token1", "thiet_hai_that_usd", "ty_so",
           "chinh_xac", "n_victim"]
    if tham_so is not None:
        g["he_so_usd"] = g["vu_id"].map(he_so_usd(tham_so))
        g["thiet_hai_sim_usd"] = g["thiet_hai_sim_token1"] * g["he_so_usd"]
        cot += ["he_so_usd", "thiet_hai_sim_usd"]
    return g[cot].rename(columns={"scenario_id": "vu"})


def spearman(a: pd.Series, b: pd.Series) -> float:
    d = pd.concat([a, b], axis=1).dropna()
    return float(d.iloc[:, 0].rank().corr(d.iloc[:, 1].rank())) if len(d) >= 3 else np.nan


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vao", default=str(VAO))
    ap.add_argument("--ra", default=str(RA))
    ap.add_argument("--tham_so", default=str(THAM_SO), help="bảng tham số đã dùng để chạy --vao (tham_so_vu.csv hoặc tham_so_vu_swap.csv)")
    a = ap.parse_args(argv)
    b = bang(pd.read_csv(a.vao), doc_thiet_hai_that(), pd.read_csv(a.tham_so))
    Path(a.ra).parent.mkdir(parents=True, exist_ok=True)
    b.to_csv(a.ra, index=False)
    print(b.round(3).to_string(index=False))
    for vt, g in b.groupby("victim_type"):
        print(f"Spearman sim vs thật, cùng đơn vị USD ({vt}): {spearman(g['thiet_hai_sim_usd'], g['thiet_hai_that_usd']):.2f}"
              f" (n = {g[['thiet_hai_sim_usd', 'thiet_hai_that_usd']].dropna().shape[0]}; chưa đổi đơn vị: "
              f"{spearman(g['thiet_hai_sim_token1'], g['thiet_hai_that_usd']):.2f}, không dùng)")


if __name__ == "__main__":
    main()

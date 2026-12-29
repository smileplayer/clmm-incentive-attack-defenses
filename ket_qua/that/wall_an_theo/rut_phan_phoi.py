"""Phân phối thực nghiệm của wall provider ăn theo (wall_providers − attackers của Lu) trên 29 vụ BSC.

Chạy (thư mục 04_clmm_simulator):  PYTHONIOENCODING=utf-8 python ket_qua/that/wall_an_theo/rut_phan_phoi.py
Chỉ đọc: nhãn Lu (1_role_outputs/*.json), Mint/Burn thô subgraph (02_data/raw/subgraph/tho_mb), swap thô (tho_swap, chỉ
các giờ đã kéo). Không gọi mạng. Dưới 1 phút.

Replay đúng luật Lu (role_replay.py): chỉ vị thế đúng tick [tl, tl+1], sự kiện trong [t_m, t_b], theo (block, logIndex),
L kẹp ≥ 0. Đã kiểm ở 03_empirical/subgraph_analysis/vai_tro (wall 609/609 khớp).

Đầu ra (thư mục này):
  theo_vi.csv     một dòng mỗi (vụ, ví wall không attacker): giờ vào, giữ, rút, L tương đối, tín hiệu
  theo_vu.csv     một dòng mỗi vụ: số ví, tỉ lệ L tổng, mốc
  phan_vi.csv     phân vị (p10, p25, p50, p75, p90) của các đại lượng dùng làm tham số tác nhân
  kiem_dinh.csv   kiểm định giả thuyết tín hiệu rút (quan sát, kỳ vọng dưới giả thuyết không, p)
"""
from __future__ import annotations

import glob
import json
import math
from collections import defaultdict
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DAY = Path(__file__).resolve().parent
sys.path.append(str(Path(__file__).resolve().parents[3]))
from metrics import ngoai_repo  # noqa: E402
ART = ngoai_repo.LU / "Part2" / "2-metrics" / "3-Role_dimension" / "1_role_outputs"
KQ = ngoai_repo.RAW_SUBGRAPH
LN = math.log(1.0001)
CUA_SO_THEO = 600          # giây: "rút theo attacker" nếu attacker có burn trong 10 phút trước
NAM_PHUT = 300
N_NULL = 400
RNG = np.random.default_rng(20261210)


def ts(x) -> int:
    return int(pd.Timestamp(str(x).replace("Z", "")).tz_localize("UTC").timestamp())


_MB: dict = {}


def mb_be(pool: str) -> pd.DataFrame:
    if pool not in _MB:
        fs = sorted((KQ / "tho_mb" / pool[:10]).glob("*.csv.gz"))
        d = pd.concat([pd.read_csv(f, dtype=str) for f in fs], ignore_index=True)
        for c in ["ts", "block", "log_index", "tickLower", "tickUpper"]:
            d[c] = d[c].astype(int)
        d["origin"] = d.origin.str.lower()
        d["Lint"] = d.amount.map(int)
        _MB[pool] = d.sort_values(["block", "log_index"]).reset_index(drop=True)
    return _MB[pool]


def swap_be(pool: str, t_lo: int, t_hi: int) -> pd.DataFrame:
    """Swap trong [t_lo, t_hi] từ các giờ đã kéo; tick ước từ tỉ số lượng (decimals 18/18 ở cả 18 bể)."""
    thu = KQ / "tho_swap" / pool[:10]
    if not thu.exists():
        return pd.DataFrame(columns=["ts", "tick"])
    ds = []
    for f in sorted(thu.glob("*.csv.gz")):
        g = pd.Timestamp(f.name[:13].replace("_", " ") + ":00", tz="UTC").timestamp()
        if g + 3600 < t_lo or g > t_hi:
            continue
        ds.append(pd.read_csv(f, usecols=["ts", "amount0", "amount1"]))
    if not ds:
        return pd.DataFrame(columns=["ts", "tick"])
    s = pd.concat(ds, ignore_index=True)
    s = s[(s.ts >= t_lo) & (s.ts <= t_hi) & (s.amount0 != 0) & (s.amount1 != 0)]
    s = s[(s.amount0 * s.amount1) < 0]
    s = s.assign(tick=np.log((-s.amount1 / s.amount0).abs()) / LN)
    return s.sort_values("ts")[["ts", "tick"]].reset_index(drop=True)


def replay(ev: pd.DataFrame, tl: int, t_m: int, t_b: int, attackers: set):
    """Chuỗi sự kiện theo ví ở đúng tick; trả (theo_vi: dict ví -> list (ts, block, L_sau)), chuỗi L attacker tổng."""
    e = ev[(ev.tickLower == tl) & (ev.tickUpper == tl + 1) & (ev.ts >= t_m) & (ev.ts <= t_b)]
    cur = defaultdict(int)
    vi = defaultdict(list)
    att = []          # (ts, block, L_att_tong, kind)
    L_att = 0
    for r in e.itertuples():
        a = r.origin
        moi = max(cur[a] + (r.Lint if r.kind == "mint" else -r.Lint), 0)
        if a in attackers:
            L_att += moi - cur[a]
            att.append((r.ts, r.block, L_att, r.kind))
        cur[a] = moi
        vi[a].append((r.ts, r.block, moi, r.kind))
    return vi, att


def L_att_luc(att, t: int) -> float:
    L = 0
    for ts_, _, Lt, _ in att:
        if ts_ > t:
            break
        L = Lt
    return float(L)


def doc_vu():
    ds = []
    for f in sorted(glob.glob(str(ART / "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        a = d["anchors"]
        ds.append(dict(episode_id=d["episode_id"], pool=d["pool"].lower(), tl=int(d["tick_key"].split("_")[0]),
                       alpha=d["alpha_side"], t_m=ts(a["t_m"]), t_0=ts(a["t_0"]), t_oot=ts(a["t_oot"]), t_b=ts(a["t_b"]),
                       attackers={x.lower() for x in d["attackers"]}, wall={x.lower() for x in d["wall_providers"]},
                       main=(d.get("main_attacker") or "").lower()))
    so_moc = pd.read_csv(ngoai_repo.SUBGRAPH / "vai_tro" / "ghep_vu.csv")[["vu", "episode_id"]]
    m = dict(zip(so_moc.episode_id, so_moc.vu))
    for x in ds:
        x["vu"] = int(m[x["episode_id"]])
    return sorted(ds, key=lambda x: x["vu"])


def phan_tich():
    dong, vu_dong, null_theo, null_5p, null_theo_som = [], [], [], [], []
    for V in doc_vu():
        ev = mb_be(V["pool"])
        vi, att = replay(ev, V["tl"], V["t_m"], V["t_b"], V["attackers"])
        theo = sorted(V["wall"] - V["attackers"])
        att_burn = np.array([t for t, _, _, k in att if k == "burn"])
        att_block = {b for _, b, _, _ in att}
        L_att_dinh = max((L for _, _, L, _ in att), default=0)
        t_att_vao = min((t for t, _, _, k in att if k == "mint"), default=np.nan)
        s_dump = 1 if V["alpha"] == "token1" else -1       # chiều tick khi Alpha bị xả
        sw = swap_be(V["pool"], V["t_m"], V["t_oot"])
        L_theo_dinh_tong = 0.0
        n_sau_toot = 0
        for a in theo:
            s_all = vi.get(a, [])
            mint = [x for x in s_all if x[3] == "mint"]
            if not mint:
                continue
            if mint[0][0] >= V["t_oot"]:
                n_sau_toot += 1            # vào sau khi giá đã ra khỏi tick: không phải "ăn theo trước xuyên"
                continue
            s = [x for x in s_all if x[0] <= V["t_oot"]]
            t_vao = mint[0][0]
            ve0 = [x for x in s if x[3] == "burn" and x[2] == 0]
            t_ra = ve0[-1][0] if ve0 else V["t_oot"]
            b_ra = ve0[-1][1] if ve0 else None
            n_vong = sum(1 for i, x in enumerate(s) if x[3] == "mint" and (i == 0 or s[i - 1][2] == 0))
            giu_thuc = 0
            for i, x in enumerate(s[:-1]):
                if x[2] > 0:
                    giu_thuc += s[i + 1][0] - x[0]
            L_max = max(x[2] for x in s)
            L_theo_dinh_tong += L_max
            La_vao = L_att_luc(att, t_vao)
            La_ra_truoc = L_att_luc(att, t_ra - 1)
            La_dinh_truoc_ra = max([L for t_, _, L, _ in att if t_ <= t_ra], default=0)
            burn_truoc = att_burn[(att_burn <= t_ra) & (att_burn > t_ra - CUA_SO_THEO)] if len(att_burn) else []
            # null: thời điểm rút đều trên [t_vao, t_oot]
            hi = max(V["t_oot"], t_vao + 1)
            u = RNG.uniform(t_vao, hi, N_NULL)
            if len(att_burn):
                sb = np.sort(att_burn)
                idx = np.searchsorted(sb, u, side="right")
                gan = np.where(idx > 0, u - sb[np.maximum(idx - 1, 0)], np.inf)
                null_theo.append(float(np.mean(gan <= CUA_SO_THEO)))
                som = u <= V["t_oot"] - 3600
                null_theo_som.append(float(np.mean((gan <= CUA_SO_THEO) & som) / max(np.mean(som), 1e-9)) if som.any() else np.nan)
            else:
                null_theo.append(0.0)
                null_theo_som.append(0.0)
            null_5p.append(min(1.0, NAM_PHUT / max(hi - t_vao, 1)))
            # giá: tick của swap cuối trước t_ra, so với giữa tick tường (dương = đã đi về phía bị xuyên)
            d_ra = d_null = np.nan
            if len(sw):
                truoc = sw[sw.ts <= t_ra]
                if len(truoc) and t_ra - truoc.ts.iloc[-1] <= 3600:
                    d_ra = s_dump * (truoc.tick.iloc[-1] - (V["tl"] + 0.5))
                    trong = sw[(sw.ts >= t_vao) & (sw.ts <= t_ra)]
                    if len(trong) >= 5:
                        d_null = float(np.median(s_dump * (trong.tick - (V["tl"] + 0.5))))
            dong.append(dict(
                vu=V["vu"], vi=a, t_vao=t_vao, t_ra=t_ra,
                vao_sau_tm_h=(t_vao - V["t_m"]) / 3600,
                vao_sau_att_h=(t_vao - t_att_vao) / 3600,
                u_vao_toot=(t_vao - V["t_m"]) / max(V["t_oot"] - V["t_m"], 1),
                u_vao_tb=(t_vao - V["t_m"]) / max(V["t_b"] - V["t_m"], 1),
                giu_h=(t_ra - t_vao) / 3600, giu_thuc_h=giu_thuc / 3600, n_vong=n_vong,
                ty_giu_tren_cua_so=(t_ra - t_vao) / max(V["t_oot"] - t_vao, 1),
                rut_truoc_toot_h=(V["t_oot"] - t_ra) / 3600, rut_truoc_t0_h=(V["t_0"] - t_ra) / 3600,
                rut_5p_cuoi=(V["t_oot"] - t_ra) <= NAM_PHUT, rut_1h_cuoi=(V["t_oot"] - t_ra) <= 3600,
                rut_sau_t0=t_ra >= V["t_0"],
                L_max=float(L_max), ty_L_att_dinh=L_max / L_att_dinh if L_att_dinh else np.nan,
                ty_L_att_luc_vao=L_max / La_vao if La_vao else np.nan,
                att_con_luc_ra=La_ra_truoc / La_dinh_truoc_ra if La_dinh_truoc_ra else np.nan,
                att_burn_10p_truoc=len(burn_truoc) > 0,
                cung_block_att=b_ra in att_block if b_ra is not None else False,
                vao_cung_block_att=mint[0][1] in att_block,
                d_tick_ra=d_ra, d_tick_trung_vi_khi_giu=d_null,
            ))
        # độ dày thêm theo thời gian: ∫ΣL_ăn_theo dt / ∫L_attacker dt trên [t_m, t_oot]
        def tich_phan(chuoi):
            acc, L, t_truoc = 0.0, 0.0, V["t_m"]
            for t_, Lt in chuoi:
                if t_ > V["t_oot"]:
                    break
                acc += L * (t_ - t_truoc)
                L, t_truoc = Lt, t_
            return acc + L * (V["t_oot"] - t_truoc)
        I_att = tich_phan([(t_, L) for t_, _, L, _ in att])
        I_theo = sum(tich_phan([(x[0], x[2]) for x in vi.get(a, [])]) for a in theo)
        vu_dong.append(dict(vu=V["vu"], n_attacker=len(V["attackers"]), n_theo=len(theo),
                            n_theo_truoc_toot=sum(1 for d in dong if d["vu"] == V["vu"]), n_theo_vao_sau_toot=n_sau_toot,
                            ty_L_theo_tong_att_dinh=L_theo_dinh_tong / L_att_dinh if L_att_dinh else np.nan,
                            ty_Ldt_theo_att=I_theo / I_att if I_att else np.nan,
                            tm_den_toot_h=(V["t_oot"] - V["t_m"]) / 3600, tm_den_t0_h=(V["t_0"] - V["t_m"]) / 3600,
                            tm_den_tb_h=(V["t_b"] - V["t_m"]) / 3600, co_swap=len(sw) > 0))
    D = pd.DataFrame(dong)
    D["null_theo"] = null_theo
    D["null_5p"] = null_5p
    D["null_theo_som"] = null_theo_som
    return D, pd.DataFrame(vu_dong)


def phan_vi(D: pd.DataFrame) -> pd.DataFrame:
    cot = ["vao_sau_tm_h", "vao_sau_att_h", "u_vao_toot", "u_vao_tb", "giu_h", "giu_thuc_h", "n_vong", "ty_giu_tren_cua_so",
           "rut_truoc_toot_h", "rut_truoc_t0_h", "ty_L_att_dinh", "ty_L_att_luc_vao", "att_con_luc_ra"]
    r = []
    for c in cot:
        x = D[c].replace([np.inf, -np.inf], np.nan).dropna()
        r.append(dict(dai_luong=c, n=len(x), **{f"p{q}": float(np.quantile(x, q / 100)) for q in (10, 25, 50, 75, 90)},
                      tb=float(x.mean())))
    return pd.DataFrame(r)


class stats:
    """Thay scipy (máy không có): p một phía/hai phía bằng hoán vị hoặc xấp xỉ chuẩn."""

    class norm:
        @staticmethod
        def sf(z):
            return 0.5 * math.erfc(z / math.sqrt(2))

    @staticmethod
    def spearmanr(x, y, n_perm=5000):
        rx, ry = pd.Series(np.asarray(x)).rank().values, pd.Series(np.asarray(y)).rank().values
        rho = float(np.corrcoef(rx, ry)[0, 1])
        perm = np.array([np.corrcoef(rx, RNG.permutation(ry))[0, 1] for _ in range(n_perm)])
        return rho, float((np.sum(np.abs(perm) >= abs(rho)) + 1) / (n_perm + 1))

    @staticmethod
    def kruskal(*g, n_perm=5000):
        x = np.concatenate(g)
        nh = np.cumsum([0] + [len(a) for a in g])

        def H(r):
            N = len(r)
            return 12 / (N * (N + 1)) * sum((r[nh[i]:nh[i + 1]].sum()) ** 2 / (nh[i + 1] - nh[i])
                                            for i in range(len(g))) - 3 * (N + 1)
        r = pd.Series(x).rank().values
        h = H(r)
        perm = np.array([H(RNG.permutation(r)) for _ in range(n_perm)])
        return float(h), float((np.sum(perm >= h) + 1) / (n_perm + 1))

    @staticmethod
    def wilcoxon(d, alternative="greater", n_perm=20000):
        d = np.asarray(d, dtype=float)
        d = d[d != 0]
        r = pd.Series(np.abs(d)).rank().values
        w = float(r[d > 0].sum())
        dau = RNG.integers(0, 2, size=(n_perm, len(d))).astype(bool)
        perm = (dau * r).sum(axis=1)
        return w, float((np.sum(perm >= w) + 1) / (n_perm + 1))


def kiem_dinh(D: pd.DataFrame, VU: pd.DataFrame) -> pd.DataFrame:
    r = []
    # H1: rút ngay sau một burn của attacker (≤ 10 phút) nhiều hơn rút đều ngẫu nhiên trên [t_vao, t_oot]
    obs, exp = D.att_burn_10p_truoc.sum(), D.null_theo.sum()
    z = (obs - exp) / math.sqrt(max((D.null_theo * (1 - D.null_theo)).sum(), 1e-9))
    r.append(dict(gia_thuyet="H1 rút theo burn attacker (≤10 phút trước)", n=len(D), quan_sat=int(obs), ky_vong_null=exp,
                  thong_ke=z, p=float(stats.norm.sf(z)), ghi_chu="null: thời điểm rút đều trên [t_vao, t_oot]; z Poisson-nhị thức"))
    ob2 = D[~D.cung_block_att]
    o2, e2 = ob2.att_burn_10p_truoc.sum(), ob2.null_theo.sum()
    z2 = (o2 - e2) / math.sqrt(max((ob2.null_theo * (1 - ob2.null_theo)).sum(), 1e-9))
    r.append(dict(gia_thuyet="H1' như H1, bỏ ví rút cùng block với attacker", n=len(ob2), quan_sat=int(o2), ky_vong_null=e2,
                  thong_ke=z2, p=float(stats.norm.sf(z2)), ghi_chu="cùng block gợi ý cùng chủ (sybil)"))
    S = D[(~D.rut_1h_cuoi) & D.null_theo_som.notna()]
    o4, e4 = S.att_burn_10p_truoc.sum(), S.null_theo_som.sum()
    z4 = (o4 - e4) / math.sqrt(max((S.null_theo_som * (1 - S.null_theo_som)).sum(), 1e-9))
    r.append(dict(gia_thuyet="H1'' như H1, chỉ ví rút sớm hơn 1 giờ trước t_oot", n=len(S), quan_sat=int(o4),
                  ky_vong_null=e4, thong_ke=z4, p=float(stats.norm.sf(z4)),
                  ghi_chu="tách khỏi H2: null đều trên [t_vao, t_oot − 1h]"))
    # H2: dồn rút vào 5 phút cuối trước t_oot
    o3, e3 = D.rut_5p_cuoi.sum(), D.null_5p.sum()
    z3 = (o3 - e3) / math.sqrt(max((D.null_5p * (1 - D.null_5p)).sum(), 1e-9))
    r.append(dict(gia_thuyet="H2 rút trong 5 phút cuối trước t_oot", n=len(D), quan_sat=int(o3), ky_vong_null=e3,
                  thong_ke=z3, p=float(stats.norm.sf(z3)), ghi_chu="null: đều trên [t_vao, t_oot]"))
    # H3: thời gian giữ cố định -> không phụ thuộc độ dài cửa sổ còn lại; tín hiệu -> giữ tăng theo cửa sổ
    x = np.log(np.maximum(D.t_ra - D.t_vao, 1))
    y = np.log(np.maximum(D.rut_truoc_toot_h * 3600 + (D.t_ra - D.t_vao), 1))
    rho, p = stats.spearmanr(x, y)
    r.append(dict(gia_thuyet="H3 giữ cố định (giữ không tương quan với t_oot − t_vao)", n=len(D), quan_sat=float(rho),
                  ky_vong_null=0.0, thong_ke=float(rho), p=float(p),
                  ghi_chu="Spearman log(giữ) vs log(t_oot − t_vao); rho lớn bác bỏ giữ cố định"))
    # H3b: phân phối giữ đồng nhất giữa các vụ (Kruskal-Wallis trên vụ có ≥ 3 ví)
    g = [s.giu_h.values for _, s in D.groupby("vu") if len(s) >= 3]
    if len(g) >= 2:
        h, p = stats.kruskal(*g)
        r.append(dict(gia_thuyet="H3b giữ đồng nhất giữa các vụ", n=sum(len(x) for x in g), quan_sat=float(h),
                      ky_vong_null=np.nan, thong_ke=float(h), p=float(p), ghi_chu=f"Kruskal-Wallis, {len(g)} vụ có ≥ 3 ví"))
    # H4: lúc rút, giá đã đi về phía bị xuyên hơn mức trung vị khi giữ
    P = D.dropna(subset=["d_tick_ra", "d_tick_trung_vi_khi_giu"])
    if len(P) >= 5:
        dd = P.d_tick_ra - P.d_tick_trung_vi_khi_giu
        w, p = stats.wilcoxon(dd, alternative="greater")
        r.append(dict(gia_thuyet="H4 rút khi giá tiến về phía bị xuyên", n=len(P), quan_sat=float(dd.median()),
                      ky_vong_null=0.0, thong_ke=float(w), p=float(p),
                      ghi_chu="Wilcoxon một phía; tick ước từ tỉ số lượng swap; chỉ ví có swap phủ giờ rút"))
    else:
        r.append(dict(gia_thuyet="H4 rút khi giá tiến về phía bị xuyên", n=len(P), quan_sat=np.nan, ky_vong_null=np.nan,
                      thong_ke=np.nan, p=np.nan, ghi_chu="không đủ swap phủ giờ rút"))
    # H5: rút khi thanh khoản attacker đã giảm (< 95% đỉnh tới lúc đó)
    a = D.att_con_luc_ra.dropna()
    r.append(dict(gia_thuyet="H5 rút khi L attacker < 95% đỉnh tới lúc đó", n=len(a), quan_sat=int((a < 0.95).sum()),
                  ky_vong_null=np.nan, thong_ke=float((a < 0.95).mean()), p=np.nan,
                  ghi_chu="mô tả; không có null tự nhiên (attacker rút cuối cửa sổ)"))
    return pd.DataFrame(r)


def main():
    D, VU = phan_tich()
    D.to_csv(DAY / "theo_vi.csv", index=False)
    VU.to_csv(DAY / "theo_vu.csv", index=False)
    PV = phan_vi(D)
    PV.to_csv(DAY / "phan_vi.csv", index=False)
    KD = kiem_dinh(D, VU)
    KD.to_csv(DAY / "kiem_dinh.csv", index=False)
    pd.set_option("display.width", 220)
    print(f"{len(D)} (vụ, ví) wall không attacker ở {D.vu.nunique()} vụ; vụ có attacker: {(VU.n_attacker > 0).sum()}")
    co = VU[VU.n_attacker > 0]
    print("số ví ăn theo/vụ (vụ có attacker): trung vị", co.n_theo.median(), "min", co.n_theo.min(), "max", co.n_theo.max())
    print("vào sau t_oot (bỏ):", int(VU.n_theo_vao_sau_toot.sum()), "; ví ăn theo trước t_oot/vụ: trung vị", co.n_theo_truoc_toot.median())
    print("∫ΣL ăn theo dt / ∫L attacker dt trên [t_m, t_oot]: phân vị 25/50/75 =", co.ty_Ldt_theo_att.quantile([.25, .5, .75]).round(3).tolist())
    print(PV.round(3).to_string(index=False))
    print(KD.round(4).to_string(index=False))
    print("rút 5 phút cuối:", int(D.rut_5p_cuoi.sum()), "/", len(D), "; 1 giờ cuối:", int(D.rut_1h_cuoi.sum()),
          "; rút sau t_0:", int(D.rut_sau_t0.sum()), "; cùng block attacker:", int(D.cung_block_att.sum()),
          "; vào cùng block attacker:", int(D.vao_cung_block_att.sum()), "; n_vong>1:", int((D.n_vong > 1).sum()))


if __name__ == "__main__":
    main()

"""Đọc lưới phí theo độ rộng φ(w) = min{1, (w/w0)^α} (`quet_gd2.py --tdsc_wid`): mức cắt lợi tấn công Δ = dc_excess + dc_farm_pnl và mức
cắt thiệt hại nạn nhân so với không phòng thủ, ghép cặp theo (kịch bản, seed), khoảng 95% bootstrap cụm hai tầng như bảng E2.

python ket_qua/gd2/doc_wid.py ket_qua/gd2/tomtat_tdsc_wid_….csv"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from metrics.e2_tdsc import B_E2, giam_ghep_cap


def bang(d: pd.DataFrame, B: int = B_E2) -> pd.DataFrame:
    """Một dòng mỗi (loại nạn nhân, α, w0), đơn vị %: số âm nghĩa là tăng. kb_tang: số kịch bản có Δ trung bình cao hơn không phòng thủ;
    vol_khong: đổi khối lượng farmer ở bể không có kẻ tấn công."""
    d = d.assign(lt=d.dc_excess + d.dc_farm_pnl, th=d.victim_loss_full.fillna(0.0))
    ra = []
    for loai in ("adaptive", "omniscient"):
        tb = d[(d.victim_type == loai) & (d.ke_tan_cong.astype(int) == 1)].groupby(["scenario_id", "bp"]).lt.mean().unstack()
        for (a, w0), bp in d[d.bp != "khong"].groupby(["alpha", "w0"]).bp.first().items():
            cat, th = (giam_ghep_cap(d, c, bp, loai, B=B) for c in ("lt", "th"))
            vol = giam_ghep_cap(d, "vol_farmer", bp, loai, ke_tan_cong=0, B=0)[0]
            ra.append(dict(loai=loai, alpha=a, w0=w0, cat=100 * cat[0], cat_lo=100 * cat[1], cat_hi=100 * cat[2], thiet_hai=100 * th[0],
                           th_lo=100 * th[1], th_hi=100 * th[2], kb_tang=int((tb[bp] > tb.khong * (1 + 1e-9)).sum()), vol_khong=-100 * vol))
    return pd.DataFrame(ra)


def main(f: str) -> None:
    d = pd.read_csv(f, low_memory=False)
    print(f"{Path(f).name}: {len(d)} dòng, {d.scenario_id.nunique()} kịch bản × {d.seed.nunique()} seed")
    print("Mức cắt (%) so với không phòng thủ, [khoảng 95%]; số âm: tăng\n")
    print(f"{'nạn nhân':11s}{'α':>4s}{'w0':>5s}  {'cắt lợi tấn công Δ':26s}{'cắt thiệt hại nạn nhân':26s}{'Δ tăng ở':>10s}{'  volume, bể không tấn công':s}")
    for r in bang(d).itertuples():
        print(f"{r.loai:11s}{r.alpha:4.1f}{r.w0:5.0f}  {f'{r.cat:.0f} [{r.cat_lo:.0f}; {r.cat_hi:.0f}]':26s}{f'{r.thiet_hai:.0f} [{r.th_lo:.0f}; {r.th_hi:.0f}]':26s}"
              f"{f'{r.kb_tang}/{d.scenario_id.nunique()}':>10s}  {r.vol_khong:+.1f}%")


if __name__ == "__main__":
    main(sys.argv[1])

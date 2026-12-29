"""Đường thanh khoản của tường từ lần nạp đầu (t_m) tới lúc rút hẳn ở các vụ có nạn nhân, gồm cả lô rút ra rồi nạp lại.

python ket_qua/that/phan_ung_lp/do_manh_tuong.py   (thư mục 04_clmm_simulator; cần 03_empirical/subgraph_analysis/s6_vi_the.py chạy trước)

Dựng từ lịch sử từng vị thế NFT ở khoảng một tick [tl, tl+1]. Nạn nhân là lô còn đứng khi giá rời tick (t_oot) mà không thuộc
kẻ tấn công; tường là mọi lô còn lại. Phát lại theo ví như Lu thì lệnh rút từ ví khác ví nạp bị bỏ sót: vụ 14 và 15 có nạn nhân
theo Lu nhưng không còn vị thế nào trong tick, vụ 6 và 27 chỉ còn bụi, tường vụ 22 to gấp đôi thật. Mọi vị thế kẹt không thuộc
kẻ tấn công đều đã có trong danh sách nạn nhân của Lu.

t_0 của Lu là lần đầu tường mỏng đi 5% so với đỉnh; ở nhiều vụ phần lớn tường còn đứng tiếp hàng giờ tới hàng trăm giờ. Mốc rút ở
đây là lần cuối tường xuống dưới 1/5 độ dày lúc t_0, tính tới t_oot. Độ dày tường, mức nạp của nạn nhân và các mảnh còn đứng lấy ở
lúc tường dày nhất trong giờ cuối trước mốc rút (`t_do`), nên phần rút dần trong giờ cuối vẫn là tường.

Rút một phần vị thế thì trừ lần nạp trẻ nhất của nó, như luật tính tuổi của PWR; phần bị trừ thành một mảnh có giờ nạp và giờ rút.
Giờ tính lùi từ mốc rút, làm tròn lên (tối thiểu 1, tối đa số giờ giữ). Mảnh nạp và rút trong cùng giờ bỏ, mảnh dưới `NHO` lần
tường lúc rút cũng bỏ, trừ mảnh nạp ở giờ đầu vì nó định tick tường. Đầu ra: manh_tuong.csv, mỗi dòng một mảnh; `tuoi_rut` = 0
là mảnh còn đứng tới lúc rút, `ti_le` tính trên tổng các mảnh đó; `s_rut` = L nạn nhân / L tường và `L_tuong` lúc rút; `tre_xa` =
số giờ từ mốc rút tới khi giá rời tick; `phan_tuong` là phần của tường trong thanh khoản ở tick ngay trước t_0 và `phan_ke` là
phần của tường lúc rút thuộc các ví Lu gán là kẻ tấn công.

Lu có hai mốc chốt nạn nhân: lúc giá rời tick (`victims_oot`, dùng cho manh_tuong.csv vì lô đứng lúc đó đã hứng lệnh bán) và lúc
giá thủng (`victims_tb`, mặc định của bài). manh_tuong_tb.csv theo mốc sau: lô rút giữa hai mốc tính là tường. Ở 8 vụ dùng được, hai file
chỉ khác nhau ở vụ 16, 21, 22; nhiều nhất là vụ 16, nơi lô chiếm 61% phần nạn nhân rút 39 giây sau khi giá rời tick."""
from collections import defaultdict
from itertools import accumulate
from pathlib import Path
import importlib.util
import math
import sys

import pandas as pd

DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parents[2]))
from scenarios.tai_vu_that import doc_bang_vu

from metrics import ngoai_repo  # noqa: E402
VI_THE = ngoai_repo.RAW_SUBGRAPH / "tho_vi_the"
NHO = 0.002
NGUONG = 0.2


def _nap(ten: str, f: Path):
    spec = importlib.util.spec_from_file_location(ten, f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def buoc_nhay(d: pd.DataFrame) -> pd.DataFrame:
    """Đổi L sau mỗi lần của từng vị thế thành số tăng giảm `d` (số nguyên), bỏ lần không đổi L."""
    d = d.sort_values(["block"], kind="stable")
    truoc: dict = defaultdict(int)
    nhay = []
    for i, L in zip(d.id, d.L):
        nhay.append(int(L) - truoc[i])
        truoc[i] = int(L)
    d = d.assign(d=pd.Series(nhay, index=d.index, dtype=object))
    return d[d.d != 0]


def doc_vi_the(pool: str) -> pd.DataFrame:
    return buoc_nhay(pd.read_csv(VI_THE / f"{pool[:10]}.csv.gz", dtype={"id": str, "L": str}))


def vi_the_ke(d: pd.DataFrame, mb: pd.DataFrame, ke: list) -> set:
    """Mã các vị thế mà ví kẻ tấn công từng là chủ, từng nạp hoặc rút."""
    ke = {v.lower() for v in ke}
    return set(d.id[d.owner.isin(ke) | d.tx.map(mb.groupby("tx").origin.first()).isin(ke)])


def cat_manh(ev: pd.DataFrame) -> list[tuple]:
    """(mã vị thế, giây nạp, giây rút hoặc None nếu còn, L) của mọi lô; rút một phần thì trừ lô trẻ nhất của vị thế đó trước."""
    lo, ra = defaultdict(list), []
    for ts, i, d in zip(ev.ts, ev.id, ev.d):
        if d > 0:
            lo[i].append([ts, d])
            continue
        d = -d
        while d > 0 and lo[i]:
            b = min(lo[i][-1][1], d)
            ra.append((i, lo[i][-1][0], ts, b))
            lo[i][-1][1] -= b
            d -= b
            if lo[i][-1][1] == 0:
                lo[i].pop()
    return ra + [(i, t, None, x) for i, ds in lo.items() for t, x in ds]


def gom(manh: list[tuple[int, int, float]], giu: int, nho: float = NHO) -> list[tuple[int, int, float]]:
    """Cộng các mảnh (tuổi nạp, tuổi rút, L) cùng giờ, bỏ mảnh nhỏ, chia cho tổng các mảnh còn đứng tới lúc rút."""
    tong: dict = defaultdict(float)
    for a, b, x in manh:
        if a > b:
            tong[a, b] += x
    con = sum(x for (_, b), x in tong.items() if b == 0)
    giu_lai = {k: x for k, x in tong.items() if x >= nho * con or k[0] == giu}
    con = sum(x for (_, b), x in giu_lai.items() if b == 0)
    return [(a, b, giu_lai[a, b] / con) for a, b in sorted(giu_lai, reverse=True)]


def moc_rut(ts: list, L: list, t_0: float, t_oot: float, nguong: float = NGUONG) -> float:
    """Lần cuối L (giá trị sau mỗi sự kiện) xuống dưới nguong·L(t_0) trong khoảng tới t_oot; chưa xuống thì là t_oot."""
    moc = nguong * next((x for t, x in zip(reversed(ts), reversed(L)) if t < t_0), 0)
    ra, tren = t_oot, True
    for t, x in zip(ts, L):
        if t < t_0 or t > t_oot:
            continue
        if tren and x < moc:
            ra = t
        elif not tren and x >= moc:
            ra = t_oot
        tren = x >= moc
    return ra


def do_vu(ev: pd.DataFrame, ke: set, t_m: float, t_0: float, t_oot: float, block_b: int | None = None) -> dict | None:
    """Mốc rút, độ dày tường và nạn nhân ngay trước đó, các mảnh tường. ev: (ts, id, d) ở đúng tick tường, theo thời gian;
    ke: mã vị thế của kẻ tấn công; block_b: có thì lô rút sau t_oot mà trước block này là tường (ev cần cột block)."""
    den = ev.ts <= t_oot
    if block_b is not None:
        den |= ev.block < block_b
    manh = [x for x in cat_manh(ev[den]) if x[1] <= t_oot]
    ket = [x for x in manh if x[2] is None and x[0] not in ke]
    tuong = [x for x in manh if x[2] is not None or x[0] in ke]
    doi: dict = defaultdict(int)
    for _, a, b, x in tuong:
        doi[a] += x
        if b is not None:
            doi[b] -= x
    ts = sorted(doi)
    L = list(accumulate(doi[t] for t in ts))
    dung = lambda ds, t: sum(x for _, a, b, x in ds if a < t and (b is None or b >= t))
    L_0 = dung(tuong, t_0)
    if L_0 == 0:
        return None
    t_rut = moc_rut(ts, L, t_0, t_oot)
    dau = t_rut - 3600
    cuoi = [(next((x for t, x in zip(reversed(ts), reversed(L)) if t <= dau), 0), dau)]
    t_do = max(cuoi + [(x, t) for t, x in zip(ts, L) if dau < t < t_rut], key=lambda x: x[0])[1]
    tuong = [(i, a, None if b is not None and b > t_do else b, x) for i, a, b, x in tuong if a <= t_do]
    L_nn = sum(x for _, a, _, x in ket if a <= t_do)
    L_t = sum(x for _, _, b, x in tuong if b is None)
    giu = round((t_rut - t_m) / 3600)
    tuoi = lambda t: 0 if t is None else min(max(math.ceil((t_rut - t) / 3600), 1), giu)
    return dict(t_rut=int(t_rut), t_do=int(t_do), gio_giu=giu, tre_xa=round((t_oot - t_rut) / 3600), s_rut=L_nn / L_t, L_tuong=float(L_t),
                phan_tuong=L_0 / (L_0 + dung(ket, t_0)), phan_ke=sum(x for i, _, b, x in tuong if b is None and i in ke) / L_t,
                manh=gom([(tuoi(a), tuoi(b), x) for _, a, b, x in tuong], giu))


def lech_lon_nhat(a: dict, b: dict) -> float:
    """Độ lệch lớn nhất giữa hai lần đo `do_vu` của một vụ: tương đối với s_rut và L_tuong, tuyệt đối với tỉ lệ từng mảnh; giờ giữ hoặc giờ
    trễ khác nhau thì là vô cực."""
    if (a["gio_giu"], a["tre_xa"]) != (b["gio_giu"], b["tre_xa"]):
        return math.inf
    x, y = ({(i, j): p for i, j, p in r["manh"]} for r in (a, b))
    return max(*(abs(b[k] / a[k] - 1) for k in ("s_rut", "L_tuong")),
               *(abs(x.get(k, 0.0) - y.get(k, 0.0)) for k in x.keys() | y.keys()))


def main() -> None:
    rp = _nap("rut_phan_phoi", DAY.parent / "wall_an_theo" / "rut_phan_phoi.py")
    t_b = doc_bang_vu(DAY.parents[2] / "du_lieu_bai_goc" / "manual-validation-events-table.md").set_index("vu_id").t_b
    for ten, moc in (("manh_tuong.csv", None), ("manh_tuong_tb.csv", t_b)):
        print(ten)
        do_file(rp, DAY / ten, moc)


def do_file(rp, f: Path, t_b: pd.Series | None) -> None:
    ds = []
    for V in rp.doc_vu():
        if not (VI_THE / f"{V['pool'][:10]}.csv.gz").exists():
            continue
        d = doc_vi_the(V["pool"])
        d = d[(d.tickLower == V["tl"]) & (d.tickUpper == V["tl"] + 1)]
        r = do_vu(d, vi_the_ke(d, rp.mb_be(V["pool"]), V["attackers"]), V["t_m"], V["t_0"], V["t_oot"],
                  None if t_b is None else int(t_b[f"{V['pool'][:6]}_{V['tl']}"]))
        if r is None:
            continue
        for a, b, x in r.pop("manh"):
            ds.append(dict(vu=V["vu"], vu_id=f"{V['pool'][:6]}_{V['tl']}", **r, tuoi_nap=a, tuoi_rut=b, ti_le=x))
    d = pd.DataFrame(ds)
    d.to_csv(f, index=False)
    for v, g in d.groupby("vu"):
        giu = int(g.gio_giu.iloc[0])
        L = [g.ti_le[(g.tuoi_nap >= h) & (g.tuoi_rut < h)].sum() for h in range(giu, 0, -1)]
        print(f"vụ {v}: giữ {giu} giờ, trễ {g.tre_xa.iloc[0]}, {len(g)} mảnh ({(g.tuoi_rut > 0).sum()} mảnh rút trước), phần tường "
              f"{g.phan_tuong.iloc[0]:.3f} (của kẻ {g.phan_ke.iloc[0]:.2f}), s {g.s_rut.iloc[0]:.6f}, trên 168 giờ "
              f"{g.ti_le[(g.tuoi_rut == 0) & (g.tuoi_nap > 168)].sum():.2f}, L trung bình / lúc rút {sum(L) / len(L):.2f}, đỉnh {max(L):.2f}")


if __name__ == "__main__":
    main()

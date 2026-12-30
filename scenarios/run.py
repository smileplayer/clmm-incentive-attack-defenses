from __future__ import annotations

import json
import math
import numbers
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

from agents.arb import Arbitrageur
from agents.base import tick_chua_gia
from agents.attacker import Attacker
from agents.ban_thi_truong import BanThiTruong
from agents.san_ngoai import SanNgoai, can_bang
from agents.farmer import Farmer, thuong_log, thuong_tuyen_tinh
from agents.lp_bot import tao_bot
from agents.do_rong import (
    DO_SAP_PRIOR, LUOI_W, VI_TRI, LPLanhManh, chon_khoang_rui_ro, l_tren_von, tao_phi, w_sao_hinh_hoc,
)
from agents.wall_an_theo import TIEN_TO as TIEN_TO_THEO, tao_ds as tao_wall_an_theo
from agents.khoi_luong_nen import KhoiLuongNen
from agents.nghe import phan_vi, so_nan_nhan as _so_nan_nhan, von_nghe
from agents.tu_quay import TuQuay
from agents.victim import VictimThichNghi, VictimToanTri, l_v_sao, mau_u_vao, rut_phan_ung
from defenses.co_hep import CoHep, DemHoi
from defenses.thuong import LichTraThuong, Q_hieu_luc, ten_bien_phap
from defenses.phat_rut_som import cua_so_phat
from defenses.pwr import PWR
from defenses.pwrd import PWRD
from defenses.tran_dong import TranDong, c_V_hieu_luc
from engine import MAX_TICK, MIN_TICK, EventLog, Pool, sqrt_price_at_tick, tao_pool, tick_at_sqrt_price

THU_MUC_CONFIG = Path(__file__).parent / "configs"


class MangMeta:
    __slots__ = ("_a",)

    def __init__(self, x):
        a = np.array(x, dtype=float)
        a.flags.writeable = False
        self._a = a

    def __getitem__(self, i):
        return self._a[i]

    def __len__(self) -> int:
        return len(self._a)

    def __iter__(self):
        return iter(self._a)

    def __array__(self, dtype=None, copy=None):
        return self._a if dtype is None else self._a.astype(dtype)

    def __eq__(self, khac) -> bool:
        return isinstance(khac, MangMeta) and np.array_equal(self._a, khac._a, equal_nan=True)

    __hash__ = None

    def __deepcopy__(self, memo) -> "MangMeta":
        return self

    def __getstate__(self):
        return self._a

    def __setstate__(self, a) -> None:
        self._a = a

    def tolist(self) -> list[float]:
        return self._a.tolist()

    def __repr__(self) -> str:
        return f"MangMeta({self._a!r})"


class DanhSachMeta(list):
    """Danh sách trong meta không bị pandas chép sâu ở mỗi lần cắt cột."""

    def __deepcopy__(self, memo) -> "DanhSachMeta":
        return self


class TuDienMeta(dict):
    """Meta của một lượt chạy; chỉ đọc sau khi chạy xong, nên các bản cắt của bảng dùng chung thay vì chép sâu."""

    def __deepcopy__(self, memo) -> "TuDienMeta":
        return self


class ThiTruongKichBan:

    def __init__(self, P0: float, vol: float, rng: np.random.Generator):
        self.duong = [P0]
        self.vol = vol
        self.rng = rng
        self.soc: list[float] = [0.0]

    def _soc(self, t: int) -> float:
        while len(self.soc) <= t:
            self.soc.append(float(self.rng.standard_normal()))
        return self.soc[t]

    def external_price(self, t: int) -> float:
        while len(self.duong) <= t:
            k = len(self.duong)
            self.duong.append(self.duong[-1] * math.exp(self.vol * self._soc(k)))
        return self.duong[t]

    def neo(self, t: int, gia: float) -> None:
        self.external_price(t)
        del self.duong[t:]
        self.duong.append(gia)


class _ThiTruongSan:

    def __init__(self, san: SanNgoai, goc: "ThiTruongKichBan"):
        self.san, self.goc = san, goc

    @property
    def soc(self) -> list[float]:
        return self.goc.soc

    def external_price(self, t: int) -> float:
        return self.san.gia


def nap_config(ten: str | Path) -> dict:
    p = Path(ten)
    if not p.exists():
        p = THU_MUC_CONFIG / (p.name if p.suffix else p.name + ".json")
    return json.loads(p.read_text(encoding="utf-8"))


def dai_nen(P0: float, band: float, n: int) -> list[tuple[int, int]]:
    ds = []
    for k in range(1, n + 1):
        r = band * k / n
        lo = tick_at_sqrt_price(math.sqrt(P0 * (1 - r)))
        hi = tick_at_sqrt_price(math.sqrt(P0 * (1 + r))) + 1
        ds.append((lo, hi))
    return ds


def _tao_thuong(cfg: dict, Q: float, tran: list[float] | None = None):
    s = cfg["sigma"]
    if cfg["subsidy_form"] == "linear":
        if tran is not None:
            return (lambda v: s * min(v, tran[0])), Q
        return thuong_tuyen_tinh(s, Q), Q
    if cfg["subsidy_form"] == "log":
        if tran is not None:
            return (lambda v: s * tran[0] * math.log2(1 + v / tran[0])), None
        return thuong_log(s, Q), None
    raise ValueError(f"subsidy_form lạ: {cfg['subsidy_form']}")


def gio_vao_nan_nhan(cfg: dict, seed: int) -> list[int]:
    """Giờ vào của từng nạn nhân. Mặc định t_m + victim_delay·(k + 1). Với `victim_vao_that`: t_m + round(u·(t_0 − t_m)),
    u lấy mẫu từ phân phối thật (`mau_u_vao`), xếp tăng; dòng ngẫu nhiên riêng theo (seed, scenario_id) nên mọi biện pháp
    và lượt không kẻ tấn công của cùng ô có cùng giờ vào."""
    n = _so_nan_nhan(cfg)
    if not cfg.get("victim_vao_that"):
        return [int(cfg["t_m"] + cfg["victim_delay"] * (k + 1)) for k in range(n)]
    if cfg.get("t_0") is None:
        raise ValueError("victim_vao_that cần t_0 (giờ rút tường)")
    rng = np.random.default_rng([int(seed), zlib.crc32(str(cfg.get("scenario_id")).encode("utf-8")), 9091])
    u = np.sort(mau_u_vao(rng, n))
    return [int(cfg["t_m"] + round(float(x) * (cfg["t_0"] - cfg["t_m"]))) for x in u]


def tran_L_nan_nhan(cfg: dict, V: float, L_A: float) -> float | None:
    """Trần L mỗi ví khi `victim_tran_lemma4`: L* Lemma 4 của một nạn nhân toàn tri (phí, V kỳ vọng khi không phòng thủ, L_A,
    c_V gốc; không theo biện pháp) chia số nạn nhân; tổng các ví không vượt mức một nạn nhân đơn. Tắt cờ thì None."""
    if not cfg.get("victim_tran_lemma4"):
        return None
    return l_v_sao(cfg["fee"], V, L_A, cfg["c_V"]) / _so_nan_nhan(cfg)


def gioi_han_gia(cfg: dict) -> float | None:
    """g của khóa `gioi_han_gia`: lệnh nền và farmer không đẩy giá ra ngoài giá ngoài × (1 ± g). None (mặc định): không
    giới hạn. Cần khi bật het_thanh_khoan="toi_gioi_han", vì lệnh không giới hạn sẽ đẩy giá bể cạn tới biên tick."""
    g = cfg.get("gioi_han_gia")
    if g is not None and not 0 < g < 1:
        raise ValueError(f"gioi_han_gia phải nằm trong (0, 1): {g!r}")
    return g


def dong_sau_sap(cfg: dict) -> list[tuple[float, float]]:
    """Khóa `dong_sau_sap`: giao dịch thật trong một giờ sau cú sập, [[giá / giá trước sập, khối lượng / (L_A·√P0)], ...]
    theo thứ tự thời gian (metrics/dong_sau_sap.py). Trống (mặc định): giờ đó chỉ có lệnh nền ngẫu nhiên như trước."""
    d = cfg.get("dong_sau_sap") or []
    try:
        ra = [(float(r), float(y)) for r, y in d]
    except (TypeError, ValueError):
        ra = [(math.nan, math.nan)]
    if not all(0 < r < math.inf and 0 <= y < math.inf for r, y in ra):
        raise ValueError("dong_sau_sap phải là các cặp [giá > 0, khối lượng ≥ 0]")
    return ra


BUOC_GIA_KHU_HOI, NUA_DAI_TAM = 0.005, 500


def phat_lai_dong_sau_sap(pool, dong: list[tuple[float, float]], P0: float, L_A: float) -> dict:
    """Mỗi ô: một lệnh đưa giá bể tới giá thật của ô, rồi một cặp mua-bán khứ hồi cho đủ khối lượng thật quanh giá đó.
    Ngoài đời LP mới vào sau cú sập nên bể đủ sâu cho khối lượng ấy; ở đây một vị thế tạm (± 500 tick) cấp phần độ sâu
    còn thiếu để cặp lệnh đẩy giá không quá 0,5%, rồi rút ngay trong ô."""
    chu, kq = "bg:sau_sap", dict(y_do=0.0, y_chay=0.0)
    for r, y in dong:
        z, can = math.sqrt(P0 * r), y * L_A * math.sqrt(P0)
        kq["y_do"] += can
        if abs(pool.sqrt_price / z - 1) > 1e-9:
            xuong = pool.sqrt_price > z
            k = pool.swap(chu, zero_for_one=xuong, sqrt_price_limit=z)
            can -= (da := k.amount_out if xuong else k.amount_in)
            kq["y_chay"] += da
        if can <= 0:
            continue
        thieu = can / 2 / (z * BUOC_GIA_KHU_HOI / 2) - pool.liquidity
        pid = None
        if thieu > 0:
            pid, _, _ = pool.mint("bg:lp_sau_sap", pool.tick - NUA_DAI_TAM, pool.tick + NUA_DAI_TAM, thieu)
        m = pool.swap(chu, zero_for_one=False, amount_in=can / 2, sqrt_price_limit=z * 1.02)
        kq["y_chay"] += m.amount_in
        if m.amount_out > 0:
            kq["y_chay"] += pool.swap(chu, zero_for_one=True, amount_in=m.amount_out, sqrt_price_limit=z / 1.02).amount_out
        if pid is not None:
            pool.burn(pid)
            pool.collect(pid)
    return kq


def he_so_c_V_thich_nghi(cfg: dict) -> float:
    """Hệ số nhân chi phí vốn của riêng nạn nhân thích nghi: họ ước V từ phí cả bể (farmer, arb, nền) còn c_V tính theo
    khối lượng farmer. Mặc định 1; giá trị hiệu chỉnh lấy từ `hieu_chinh_V.ti_so_V_gop`."""
    h = cfg.get("he_so_c_V_thich_nghi", 1.0)
    if isinstance(h, bool) or not isinstance(h, numbers.Real) or not math.isfinite(h) or h <= 0:
        raise ValueError(f"he_so_c_V_thich_nghi phải là số hữu hạn > 0: {h!r}")
    return float(h)


def arb_truoc_nn(cfg: dict) -> bool:
    """Khóa `arb_truoc_nn` (vắng mặt hoặc False = như cũ, log trùng từng bit). True: khi kẻ tấn công chưa rút, nếu giá bể đã
    ra khỏi tick của giá ngoài thì arbitrageur kéo về ngay trước vòng nạn nhân, nên nạn nhân nạp đúng tick tường và tường
    được dựng ở tick của giá ngoài. Giá còn trong tick thì không can thiệp: lượt nạp thật ở tick tường của 8 vụ có trung
    bình 66% là stable, giá không nằm giữa tick. Chưa hỗ trợ cùng `san_ngoai`. Phải là bool."""
    b = cfg.get("arb_truoc_nn", False)
    if not isinstance(b, bool):
        raise ValueError(f"arb_truoc_nn phải là bool: {b!r}")
    return b


def gia_ngoai_luc_xa(cfg: dict) -> bool:
    """Khóa `gia_ngoai_luc_xa` (vắng mặt hoặc False = như cũ, log trùng từng bit). True: trước lượt của kẻ tấn công trong mỗi
    giờ, trừ giờ dựng tường và cho tới bước xả đầu tiên, arbitrageur kéo giá bể về giá ngoài. Farmer trong mô phỏng chỉ mua, còn ví cày thật mua rồi
    bán lại ngay, nên không có bước này thì lệnh xả bắt đầu ở chỗ giá đã bị khối lượng cày của giờ đó đẩy lên trong tick.
    Chưa hỗ trợ cùng `san_ngoai`. Phải là bool."""
    b = cfg.get("gia_ngoai_luc_xa", False)
    if not isinstance(b, bool):
        raise ValueError(f"gia_ngoai_luc_xa phải là bool: {b!r}")
    if b and cfg.get("san_ngoai") is not None:
        raise ValueError("gia_ngoai_luc_xa chưa hỗ trợ sàn ngoài (san_ngoai)")
    return b


def victim_chi_nap(cfg: dict) -> bool:
    """Khóa `victim_chi_nap` (vắng mặt hoặc False = như cũ, log trùng từng bit). True: cho tới hết giờ tường rút, nạn nhân chỉ
    nạp thêm, không rút bớt. LP bị kẹt trên chuỗi nạp rồi để yên, nên khóa này là cận trên của tính ì: phòng thủ và cảnh báo
    chỉ còn tác động lên quyết định nạp. Phải là bool."""
    b = cfg.get("victim_chi_nap", False)
    if not isinstance(b, bool):
        raise ValueError(f"victim_chi_nap phải là bool: {b!r}")
    return b


def victim_cung(cfg: dict) -> tuple[float, float, float] | None:
    """Khóa `victim_cung` = {"eps", "S0", "q"} (vắng mặt hoặc None = Lemma 4 như cũ): nạn nhân nạp theo đường cung `agents.victim.l_cung`.
    Chỉ dùng khi c_V tính theo L (không có c_V_von)."""
    x = cfg.get("victim_cung")
    if x is None:
        return None
    if not isinstance(x, dict) or set(x) != {"eps", "S0", "q"} or not all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0 for v in x.values()):
        raise ValueError(f"victim_cung phải gồm đúng eps, S0, q là số hữu hạn > 0: {x!r}")
    if cfg.get("c_V_von") is not None:
        raise ValueError("victim_cung chưa hỗ trợ c_V_von")
    return float(x["eps"]), float(x["S0"]), float(x["q"])


def farm_do_sau(cfg: dict) -> tuple[float, float] | None:
    """Khóa `farm_do_sau` = {"beta", "L_ref"} (vắng mặt hoặc None = như cũ): trần mỗi lượt của farmer nhân min(1, L/L_ref)^beta, L là
    thanh khoản đang hoạt động ngay trước lượt đó. Chưa hỗ trợ nạn nhân toàn tri, vì họ dùng khối lượng kỳ vọng cố định."""
    x = cfg.get("farm_do_sau")
    if x is None:
        return None
    if not isinstance(x, dict) or set(x) != {"beta", "L_ref"} or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in x.values()) \
            or x["beta"] < 0 or x["L_ref"] <= 0:
        raise ValueError(f"farm_do_sau phải gồm đúng beta ≥ 0 và L_ref > 0: {x!r}")
    if cfg.get("victim_mix") is not None or cfg.get("victim_type") != "adaptive":
        raise ValueError("farm_do_sau chỉ dùng với nạn nhân thích nghi (adaptive)")
    return float(x["beta"]), float(x["L_ref"])


def farmer_hai_chieu(cfg: dict) -> bool:
    """Khóa `farmer_hai_chieu` (vắng mặt hoặc False = như cũ, log trùng từng bit). True: farmer tính cả phí của lượt bán lại số
    token vừa mua, vì ví cày thật mua rồi bán trong cùng bể. Chưa hỗ trợ kẻ tấn công cày thưởng: sổ lãi lỗ của họ
    (`metrics.pnl.farm_pnl`) chỉ có phí lượt mua. Phải là bool."""
    b = cfg.get("farmer_hai_chieu", False)
    if not isinstance(b, bool):
        raise ValueError(f"farmer_hai_chieu phải là bool: {b!r}")
    if b and cfg.get("attacker_farm_share", 0.0):
        raise ValueError("farmer_hai_chieu chưa dùng được cùng attacker_farm_share")
    return b


def farmer_khu_hoi(cfg: dict) -> bool:
    """Khóa `farmer_khu_hoi` (vắng mặt hoặc False = như cũ, log trùng từng bit). True: farmer bán lại ngay trong bể số token vừa mua,
    nên chỉ tốn hai lần phí, không chịu trượt giá và không ăn chênh giá ngoài (đầu kia của giả định về chi phí farmer; ví cày thật ở
    các bể đang có tường tốn đúng hai lần phí). Cần `farmer_hai_chieu`; chưa hỗ trợ `san_ngoai`. Phải là bool."""
    b = cfg.get("farmer_khu_hoi", False)
    if not isinstance(b, bool):
        raise ValueError(f"farmer_khu_hoi phải là bool: {b!r}")
    if b and not farmer_hai_chieu(cfg):
        raise ValueError("farmer_khu_hoi cần farmer_hai_chieu")
    if b and cfg.get("san_ngoai") is not None:
        raise ValueError("farmer_khu_hoi chưa hỗ trợ sàn ngoài (san_ngoai)")
    return b


def arb_theo_phi(cfg: dict) -> bool:
    """Khóa `arb_theo_phi` (vắng mặt hoặc False = như cũ, log trùng từng bit). True: arbitrageur chỉ giao dịch phần có lời sau phí, nên
    giá bể được lệch giá ngoài tới một lần phí. Áp cho mọi lần arbitrageur can thiệp, kể cả trước khi nạn nhân nạp và trước lệnh xả.
    Phải là bool."""
    b = cfg.get("arb_theo_phi", False)
    if not isinstance(b, bool):
        raise ValueError(f"arb_theo_phi phải là bool: {b!r}")
    return b


def att_tu_quay(cfg: dict) -> float:
    """Khóa `att_tu_quay` (vắng mặt hoặc 0 = như cũ, log trùng từng bit). Số b > 0: từ lúc dựng tường tới lúc rút, kẻ tấn công tự mua bán trong
    tick tường b·n_farmers·Q mỗi cửa sổ thưởng; b = 1 bằng khối lượng tối đa mà thưởng tạo ra. Nạn nhân nắm đủ thông tin không tính khối lượng
    này vào V. Chưa hỗ trợ `san_ngoai`."""
    b = cfg.get("att_tu_quay", 0.0)
    if isinstance(b, bool) or not isinstance(b, (int, float)) or not math.isfinite(b) or b < 0:
        raise ValueError(f"att_tu_quay phải là số hữu hạn ≥ 0: {b!r}")
    if b and cfg.get("san_ngoai") is not None:
        raise ValueError("att_tu_quay chưa hỗ trợ sàn ngoài (san_ngoai)")
    return float(b)


def tu_quay_tu_gio(cfg: dict) -> float:
    """Khóa `tu_quay_gio_cuoi` (giờ, số nguyên dương; vắng mặt = quay từ lúc dựng tường): chỉ quay trong chừng ấy giờ cuối trước giờ rút đã
    định `t_0`. Trả về giờ bắt đầu quay. Cần `att_tu_quay` > 0."""
    h = cfg.get("tu_quay_gio_cuoi")
    if h is None:
        return -math.inf
    if isinstance(h, bool) or not isinstance(h, int) or h <= 0:
        raise ValueError(f"tu_quay_gio_cuoi phải là số nguyên dương: {h!r}")
    if not att_tu_quay(cfg) or cfg.get("t_0") is None:
        raise ValueError("tu_quay_gio_cuoi cần att_tu_quay > 0 và t_0")
    return cfg["t_0"] - h


def ra_khoi_tick(pool: Pool, gia_ngoai: float) -> bool:
    return tick_chua_gia(pool) != tick_at_sqrt_price(math.sqrt(gia_ngoai))


def tao_dong_ngau_nhien(cfg: dict, seed: int) -> dict[str, np.random.Generator]:
    ma = cfg.get("scenario_id")
    goc = np.random.SeedSequence(seed if ma is None else [seed, zlib.crc32(str(ma).encode("utf-8"))])
    nen, gia = (np.random.default_rng(s) for s in goc.spawn(2))
    return {"nen": nen, "gia": gia}


def khoi_luong_nen(cfg: dict) -> float:
    """Khóa `V_nen`: khối lượng mua (đơn vị token1) mỗi cửa sổ trợ cấp của người giao dịch không nhạy thưởng, mặc định 0."""
    V = cfg.get("V_nen", 0.0)
    if not math.isfinite(V) or V < 0:
        raise ValueError(f"V_nen phải là số hữu hạn ≥ 0: {V!r}")
    if V > 0 and (cfg.get("victim_tran_lemma4") or cfg.get("c_V_von") is not None or cfg.get("san_ngoai") is not None):
        raise ValueError("V_nen chưa dùng được cùng victim_tran_lemma4, c_V_von hoặc san_ngoai")
    return float(V)


def dung_nen(pool: Pool, cfg: dict, z0: float) -> tuple[dict[int, list[tuple]], dict[int, list[int]]]:
    """Mint thanh khoản nền lúc pool.t. Vị thế của bg_vi_the là [tick dưới, tick trên, L], thêm được giờ rút (None: không rút) và giờ nạp.
    Giờ nạp > 0 thì chưa mint; giờ nạp ≤ 0 là tuổi thật của lô. Trả về (giờ nạp → các vị thế sẽ mint, giờ rút → mã các vị thế đã mint).
    bg_tuoi_dau (giờ): coi nền đã đứng từ trước (bể đang hoạt động, PLD thấy nền là thanh khoản cũ); chỉ lùi t_mint của lot, log
    giữ t = pool.t. Mặc định 0 như bản hội nghị."""
    nap, rut, vao_that = {}, {}, {}
    if cfg.get("bg_vi_the"):
        for k, (lo, hi, L_k, *gio) in enumerate(cfg["bg_vi_the"]):
            if L_k <= 0:
                continue
            ra, vao = (*gio, None, None)[:2]
            if vao is not None and vao > 0:
                nap.setdefault(int(vao), []).append((f"bg:{k + 1}", int(lo), int(hi), float(L_k), ra))
                continue
            pid = pool.mint(f"bg:{k + 1}", int(lo), int(hi), float(L_k))[0]
            if vao is not None:
                vao_that[pid] = int(vao)
            if ra is not None:
                rut.setdefault(int(ra), []).append(pid)
    elif cfg.get("bg_band") is not None:
        n_bg = cfg.get("bg_n", 5)
        for k, (lo, hi) in enumerate(dai_nen(z0 ** 2, cfg["bg_band"], n_bg)):
            pool.mint(f"bg:{k + 1}", lo, hi, cfg["L_bg"] / n_bg)
        if cfg.get("bg_tail", 0) > 0:
            pool.mint(f"bg:{n_bg + 1}", MIN_TICK, MAX_TICK, cfg["bg_tail"] * cfg["L_bg"])
    else:
        pool.mint("bg:1", -cfg["bg_range"], cfg["bg_range"], cfg["L_bg"])
    tuoi = int(cfg.get("bg_tuoi_dau", 0) or 0)
    for st in pool._positions.values():
        if st.pos.owner.startswith("bg:"):
            st.t_mint = vao_that.get(st.pos.id, pool.t - tuoi)
    pool._t_dau = None
    return nap, rut


def gio_chuan_bi(att: Attacker) -> int | None:
    """Giờ mint tường cuối trừ giờ mint đầu tiên của kẻ tấn công (tường, đệm hoặc bụi). None nếu chưa dựng tường."""
    if not att._t_mint:
        return None
    return max(att._t_mint.values()) - min(getattr(att, "_t_pid", att._t_mint).values())


def run(config: dict, seed: int, ghi: dict | None = None) -> EventLog:
    cfg = config
    defense = cfg.get("defense")
    ten_bien_phap(defense)
    loai_victim = cfg.get("victim_type", "omniscient")
    if loai_victim not in ("omniscient", "adaptive"):
        raise ValueError(f"victim_type lạ: {loai_victim}")
    he_so_tn = he_so_c_V_thich_nghi(cfg)
    arb_truoc, hai_chieu, keo_luc_xa = arb_truoc_nn(cfg), farmer_hai_chieu(cfg), gia_ngoai_luc_xa(cfg)
    if arb_truoc and cfg.get("san_ngoai") is not None:
        raise ValueError("arb_truoc_nn chưa hỗ trợ sàn ngoài (san_ngoai)")
    dong = tao_dong_ngau_nhien(cfg, seed)
    rng_nen = dong["nen"]
    W, T, fee = cfg["subsidy_window"], cfg["steps"], cfg["fee"]

    z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25
    phi = tao_phi(cfg.get("phi"))
    pool = tao_pool(cfg, fee, z0, fee_weight=phi, phat_rut_som=cua_so_phat(defense))
    tt = ThiTruongKichBan(z0 ** 2, cfg["vol_pre"], dong["gia"])
    cfg_san = cfg.get("san_ngoai")
    san = None if cfg_san is None else SanNgoai(float(cfg_san["do_sau"]), z0 ** 2)
    if san is not None and int(cfg.get("buoc_con", 1)) > 1:
        raise ValueError("buoc_con > 1 chưa hỗ trợ sàn ngoài (san_ngoai)")
    if san is not None:
        if cfg.get("arb_budget") is not None:
            raise ValueError("san_ngoai chưa hỗ trợ arb_budget")
        vol_san = {"pre": cfg["vol_pre"], "prep": cfg_san.get("vol_prep", cfg["vol_pre"]),
                   "post": cfg["vol_post"]}
        pha_san = "pre"
        tt = _ThiTruongSan(san, tt)

    pool.t = 0
    nen_nap, nen_rut = dung_nen(pool, cfg, z0)

    Q_eff = Q_hieu_luc(cfg["Q"], defense)
    lich_tra = LichTraThuong.tu_defense(defense)
    tran_dong = TranDong.tu_defense(defense, Q_eff)
    Q_nay = [Q_eff]
    thuong, Q_tran = _tao_thuong(cfg, Q_eff, Q_nay if tran_dong is not None else None)
    he_so = lich_tra.he_so_cam_nhan
    thuong_farmer = (lambda v: he_so * thuong(v)) if he_so != 1.0 else thuong
    n_con = int(cfg.get("buoc_con", 1))
    if n_con < 1:
        raise ValueError("buoc_con phải ≥ 1")
    v_buoc = Q_eff / W / n_con
    pwr = PWR.tu_defense(defense)
    if pwr is not None:
        pwr.nen_tre_hep = float(cfg.get("bg_tre_hep", 0.0))
    rua = bool(cfg.get("ton_kho_rua"))
    pwrd = PWRD.tu_defense(defense, ton_kho=lambda o: att.ti_phan_ban * att.kho if (o == att.owner and not rua) else 0.0)
    if pwrd is not None:
        pool.sau_mint = lambda pid, o, lo, hi: pwrd.sau_mint(pool, pid, o, lo, hi)
    co_hep = CoHep.tu_defense(defense)
    dem_hoi = DemHoi(thay_san=c_V_hieu_luc(1.0, defense) != 1.0) if cfg.get("dem_hoi") else None
    farmers = [Farmer(f"farmer:{k}", thuong_farmer, Q_tran, window=W, v_tran=v_buoc, pwr=pwr, hai_chieu=hai_chieu, khu_hoi=farmer_khu_hoi(cfg))
               for k in range(cfg["n_farmers"])]
    khong_att = bool(cfg.get("khong_ke_tan_cong", False))
    s_att = 0.0 if khong_att else cfg.get("attacker_farm_share", 0.0)
    if not 0.0 <= s_att < 1.0:
        raise ValueError("attacker_farm_share phải trong [0, 1)")
    m_att = s_att / (1 - s_att) * cfg["n_farmers"]
    V_nen = khoi_luong_nen(cfg)
    V_ky_vong = (cfg["n_farmers"] + m_att) * Q_eff + V_nen

    luoi_w = tuple(cfg.get("luoi_w", LUOI_W))
    vi_tri_v = cfg.get("vi_tri_victim", "tren")
    w_victim = cfg.get("w_victim", 1)
    if w_victim == "tu_chon":
        w_victim = w_sao_hinh_hoc(phi, z0, luoi_w, tick=tick_at_sqrt_price(z0), vi_tri=vi_tri_v)
    c_von = cfg.get("c_V_von")
    w_A = int(cfg.get("w_attacker", 1))
    vi_tri_A = cfg.get("vi_tri_tuong", "tren")
    L_A_eff = cfg["L_A"]
    if cfg.get("tuong_von_co_dinh") and w_A != 1:
        t0 = tick_at_sqrt_price(z0)
        L_A_eff = cfg["L_A"] * l_tren_von(w_A, z0, t0, vi_tri_A) / l_tren_von(1, z0, t0, vi_tri_A)
    kl_nen = KhoiLuongNen(V_nen / W / n_con, L_min=L_A_eff / 5) if V_nen > 0 else None
    quay = TuQuay(att_tu_quay(cfg) * cfg["n_farmers"] * cfg["Q"] / W / n_con) if att_tu_quay(cfg) else None
    t_quay = tu_quay_tu_gio(cfg)
    rui_ro = cfg.get("victim_rui_ro")
    if rui_ro is not None and cfg.get("w_victim") == "tu_chon" and c_von is not None:
        lam = float(rui_ro["lam"])
        chon = chon_khoang_rui_ro(cfg["fee"], V_ky_vong, L_A_eff * (1.0 if phi is None else phi(w_A)), c_von, lam,
                                  phi, z0, tick_at_sqrt_price(z0), luoi_w, (vi_tri_v,) if lam == 0 else tuple(rui_ro.get("vi_tri", VI_TRI)),
                                  tuple(rui_ro.get("prior", DO_SAP_PRIOR)))
        w_victim, vi_tri_v, c_von = chon["w"], chon["vi_tri"], chon["c_eff"]
    if c_von is not None:
        c_von = c_V_hieu_luc(c_von, defense)

    regla = cfg.get("adaptive_rule", "cua_so24")
    mix = cfg.get("victim_mix")
    if mix is not None:
        if not set(mix) <= {"omniscient", "adaptive"}:
            raise ValueError(f"victim_mix lạ: {mix}")
        loai_k = [lo for lo in ("omniscient", "adaptive") for _ in range(int(mix.get(lo, 0)))]
    else:
        loai_k = [loai_victim] * cfg["n_victims"]

    chung_phat: dict = {}
    d_phat = cua_so_phat(defense)
    if cfg.get("victim_bao_phat") and d_phat:
        tau = float(cfg.get("victim_giu_du_kien", W))
        chung_phat["he_so_phi"] = min(1.0, tau / d_phat)

    gio_vao = gio_vao_nan_nhan(cfg, seed)
    bot = tao_bot(cfg.get("lp_bot"))
    L_tran = tran_L_nan_nhan(cfg, (cfg["n_farmers"] + m_att) * cfg["Q"], L_A_eff + (0.0 if bot is None else bot.L))

    vi = phan_vi(cfg, seed) if cfg.get("nghe_canh_bao") is not None or cfg.get("victim_ti_trong") is not None else None

    def tao_victim(k: int):
        nghe = vi is None or vi[k][1]
        cong_bo = None
        if nghe and pwrd is not None:
            cong_bo = pwrd.he_so_cong_bo
        elif nghe and co_hep is not None:
            cong_bo = lambda pool, lo, hi: co_hep.he_so_cong_bo(pool, lo, hi, f"victim:{k}")
        chung = dict(c_V=c_V_hieu_luc(cfg["c_V"], defense if nghe else None), w=w_victim, t_vao=gio_vao[k], L_tran=L_tran,
                     c_von=c_von, vi_tri=vi_tri_v, cong_bo=cong_bo, **chung_phat)
        if chung_phat and loai_k[k] != "adaptive":
            chung["nguong"] = 0.05
        if loai_k[k] == "adaptive":
            chung["c_V"] *= he_so_tn
            if c_von is not None:
                chung["c_von"] *= he_so_tn
            return VictimThichNghi(f"victim:{k}", window=W, H=cfg.get("victim_H", 24),
                                 cach_uoc=cfg.get("victim_uoc", "tat_ca"), luat=regla, **chung)
        if pwr is not None or he_so < 1.0 or hai_chieu:
            sigma_bien = cfg["sigma"] * (1.0 if cfg["subsidy_form"] == "linear" else 1 / math.log(2))
            chung.update(pwr=pwr, sigma_bien=sigma_bien, chiet_khau_thuong=he_so, farmer_hai_chieu=hai_chieu)
        if V_nen > 0:
            chung["c_V"] *= 1 + V_nen / (cfg["n_farmers"] * cfg["Q"])
        return VictimToanTri(f"victim:{k}", V=V_ky_vong, V_nen=V_nen, **chung)

    victims = [tao_victim(k) for k in range(len(loai_k))]
    if dem_hoi is not None:
        for k, v in enumerate(victims):
            v.dem = dem_hoi if vi is None or vi[k][1] else None
    chi_nap, cung = victim_chi_nap(cfg), victim_cung(cfg)
    for v in victims:
        v.chi_nap, v.cung = chi_nap, cung
    if cfg.get("victim_nhom"):
        if cfg.get("victim_tran_lemma4") or c_von is not None:
            raise ValueError("victim_nhom chưa dùng được cùng victim_tran_lemma4 hoặc c_von")
        for v in victims:
            v.nhom = victims
    for v, (a, _) in zip(victims, vi or ()):
        v.ti_trong = a
    phan_ung = rut_phan_ung(cfg.get("victim_phan_ung"), np.random.default_rng(
        [int(seed), zlib.crc32(str(cfg.get("scenario_id")).encode("utf-8")), 7717]), len(victims))
    lp_lm = []
    for k, d in enumerate(cfg.get("lp_lanh_manh") or []):
        w_lp = d.get("w", "tu_chon")
        if w_lp == "tu_chon":
            w_lp = w_sao_hinh_hoc(phi, z0, luoi_w, tick=tick_at_sqrt_price(z0), vi_tri=d.get("vi_tri", "giua"))
        lp_lm.append(LPLanhManh(f"lp:{k}", d.get("von", 1000.0), int(w_lp), d.get("t_vao", 0),
                                d.get("t_ra", cfg["t_m"] - 1), d.get("vi_tri", "giua"), d.get("lenh_mau", 1000.0)))
    an_theo = tao_wall_an_theo(cfg.get("wall_an_theo"))
    if bot is not None and (an_theo or san is not None):
        raise ValueError("lp_bot chưa dùng được cùng wall_an_theo hoặc san_ngoai")
    lich = [(int(t), float(r)) for t, r in cfg.get("wall_schedule", [[cfg["t_m"], 1.0]])]
    ne = cfg.get("ne")
    if ne:
        from agents.evasion import C_K, AttackerNe
    lop_att = (lambda *a, **k: AttackerNe(*a, ne=ne, kappa_h=cfg.get("kappa_h", 1e-4), c_K=cfg.get("c_K", C_K), **k)) if ne else Attacker
    att = lop_att("attacker:0", L_A=L_A_eff, t_m=cfg["t_m"], kho_token0=cfg["attacker_inventory"],
                   c_A=cfg["c_A"], w=w_A, vi_tri=vi_tri_A, dung_tuong=lich, t_0=cfg.get("t_0"),
                   nguong_victim=cfg.get("withdraw_victim_ratio"), so_buoc_xa=cfg["dump_steps"],
                   so_lat_rut=int(cfg.get("so_lat_rut", 1)), kappa_gio=cfg.get("kappa"),
                   moi_gio=({} if cfg.get("attacker_moi_gio") else None), tre_xa=cfg.get("tre_xa") or 0,
                   kho_ti_le=cfg.get("kho_xa_ti_le"), ti_phan_ban=cfg.get("ti_phan_ban_att"),
                   quay_vong=[(int(a), int(b), float(r)) for a, b, r in cfg.get("tuong_quay_vong") or []])
    ban_tt = BanThiTruong(att) if att.ti_phan_ban < 1.0 else None
    arb = Arbitrageur(von=cfg.get("arb_budget"), theo_phi=arb_theo_phi(cfg))
    gio_dung = {td for td, _ in att.lich}
    if m_att > 0:
        thuong_att = lambda v: m_att * thuong(v / m_att)
        thuong_att_cam = (lambda v: he_so * thuong_att(v)) if he_so != 1.0 else thuong_att
        farm_att = Farmer(att.owner, thuong_att_cam, None if Q_tran is None else m_att * Q_tran, window=W,
                          v_tran=m_att * v_buoc, pwr=pwr)
        san_tro_cap = farmers + [farm_att]
    else:
        thuong_att, san_tro_cap = None, farmers

    if pwr is None and cfg.get("pwr_bong"):
        for a in san_tro_cap:
            a.pwr_bong = PWR()
            a.pwr_bong.nen_tre_hep = float(cfg.get("bg_tre_hep", 0.0))
    if an_theo or bot is not None:
        for a in san_tro_cap:
            a.tien_to_theo = TIEN_TO_THEO if bot is None else "lpbot:"
    def ap_tran(Q_t: float) -> None:
        Q_nay[0] = Q_t
        for a in san_tro_cap:
            so_tk = m_att if a.owner == att.owner else 1.0
            if Q_tran is not None:
                a.Q = so_tk * Q_t
            a.v_tran = so_tk * Q_t / W / n_con
        for v in victims:
            if isinstance(v, VictimToanTri) and not isinstance(v, VictimThichNghi):
                v.V = (cfg["n_farmers"] + m_att) * Q_t + V_nen

    g_gia = gioi_han_gia(cfg)
    dong_sau, dong_kq = dong_sau_sap(cfg), None
    att.tach_xa_10 = bool(dong_sau)
    if dong_sau and san is not None:
        raise ValueError("dong_sau_sap chưa dùng được cùng sàn ngoài")
    for a in san_tro_cap:
        a.gioi_han_gia = g_gia
    pe_farmer: list[float] = []
    Q_buoc: list[float] = []
    doc_log = 0
    L_ref_nen = [None]
    theo_sau, la_farmer = farm_do_sau(cfg), set(map(id, farmers))

    def farm(a, t: int) -> None:
        if theo_sau is not None and id(a) in la_farmer:
            a.v_tran = v_buoc * min(1.0, pool.liquidity / theo_sau[1]) ** theo_sau[0]
        a.act(t, pool, tt)

    phi_tuong: list[float | None] = [None, None]
    for t in range(T):
        pool.t = t
        if pwrd is not None:
            pwrd.xet_cho(pool)
        if tran_dong is not None:
            Q_t = tran_dong.Q_hien_tai(t)
            if Q_t != Q_nay[0]:
                ap_tran(Q_t)
        if t % W == 0:
            gia_dau_cua_so = pool.sqrt_price ** 2
        he_nen = cfg.get("bg_sau_sap", 1.0) if (att.t_rut is not None and t >= att.t_rut) else 1.0
        if cfg.get("bg_do_sau_beta") is not None:
            if L_ref_nen[0] is None:
                L_ref_nen[0] = pool.liquidity
            if L_ref_nen[0] > 0:
                he_nen *= min(1.0, pool.liquidity / L_ref_nen[0]) ** cfg["bg_do_sau_beta"]
        n_lenh = rng_nen.poisson(cfg["bg_rate"] * he_nen)
        s_nen = cfg.get("bg_sigma", 0.5)
        co = cfg["bg_size"] * math.exp((0.25 - s_nen ** 2) / 2) * rng_nen.lognormal(0.0, s_nen, n_lenh)
        chieu = rng_nen.random(n_lenh)
        if ghi is not None:
            ghi.setdefault("nen", []).append((t, co, chieu))
        phat_lai = bool(dong_sau) and att.t_rut is not None and t == att.t_rut + att.tre_xa + 1
        if phat_lai:
            dong_kq = phat_lai_dong_sau_sap(pool, dong_sau, (sqrt_price_at_tick(att.tick_gia) * 1.0001 ** 0.25) ** 2, L_A_eff)
            tt.neo(t, pool.sqrt_price ** 2)
        for v, u in (() if phat_lai else zip(co, chieu)):
            if pool.liquidity <= 0:
                continue
            lim = None
            if g_gia is not None:
                lim = math.sqrt(tt.external_price(t) * (1 + g_gia if u < 0.5 else 1 - g_gia))
                if (pool.sqrt_price >= lim) if u < 0.5 else (pool.sqrt_price <= lim):
                    continue
            if u < 0.5:
                pool.swap("bg:0", zero_for_one=False, amount_in=v, sqrt_price_limit=lim)
            else:
                pool.swap("bg:0", zero_for_one=True, amount_in=v / pool.sqrt_price ** 2, sqrt_price_limit=lim)
        if san is not None and t > 0:
            san.soc(vol_san[pha_san], tt.goc._soc(t))
        pe_farmer.append(tt.external_price(t))
        Q_buoc.append(Q_nay[0])
        if bot is not None:
            if (att.t_rut is None or t <= att.t_rut + att.tre_xa) and ra_khoi_tick(pool, tt.external_price(t)):
                arb.act(t, pool, tt)
            bot.dat(pool)
        dau_farm = len(pool.log.rows)
        for _ in range(n_con - 1):
            if kl_nen is not None:
                kl_nen.act(t, pool, tt)
            if quay is not None and t >= t_quay and att.tick_lower is not None and att.t_rut is None:
                quay.act(pool, att.tick_lower)
            for a in san_tro_cap:
                farm(a, t)
            if not att.dang_xa(t):
                arb.act(t, pool, tt)
        if kl_nen is not None:
            kl_nen.act(t, pool, tt)
        if quay is not None and t >= t_quay and att.tick_lower is not None and att.t_rut is None:
            quay.act(pool, att.tick_lower)
        for a in san_tro_cap:
            farm(a, t)
        if san is not None:
            san.ban0 += (x0 := -sum(r["amount0"] for r in pool.log.rows[dau_farm:]
                                     if r["kind"] == "swap" and r["amount0"] < 0))
            san.ban_token0(x0)
        if arb_truoc and (att.t_rut is None or t <= att.t_rut + att.tre_xa) and ra_khoi_tick(pool, tt.external_price(t)):
            arb.act(t, pool, tt)
            if bot is not None:
                bot.dat(pool)
        for a in victims:
            a.act(t, pool, tt)
        for a in lp_lm:
            a.act(t, pool, tt)
        for a in an_theo:
            a.act(t, pool, tt)
        da_co_tuong = att.tick_lower is not None
        if san is not None and not att.dang_xa(t):
            can_bang(pool, san)
        if bot is not None:
            bot.rut(pool)
        for chu, lo, hi, L_k, ra in nen_nap.get(t, ()):
            pid = pool.mint(chu, lo, hi, L_k)[0]
            if ra is not None:
                nen_rut.setdefault(int(ra), []).append(pid)
        for pid in nen_rut.get(t, ()):
            pool.burn(pid)
        if not khong_att:
            if keo_luc_xa and (att.t_rut is None or t <= att.t_rut + att.tre_xa) and t not in gio_dung:
                arb.act(t, pool, tt)
            att.act(t, pool, tt)
            if ban_tt is not None:
                ban_tt.act(t, pool, tt)
        if chi_nap and att.t_rut == t:
            for v in victims:
                v.chi_nap = False
        if phan_ung is not None and att.t_rut == t:
            for v, (thay, d_pu) in zip(victims, phan_ung):
                v.trong_khoang = bool(cfg["victim_phan_ung"].get("trong_khoang"))
                if cfg["victim_phan_ung"].get("dong_bang"):
                    v.t_dong_bang = t + 1
                if thay:
                    v.t_phan_ung = t + 1 + d_pu
        if not da_co_tuong and att.tick_lower is not None and cfg.get("c_A_ty_le") is not None:
            att.c_A = cfg["c_A_ty_le"] * (sqrt_price_at_tick(att.tick_gia) * 1.0001 ** 0.25) ** 2
        if san is not None:
            if not da_co_tuong and att.tick_lower is not None:
                pha_san = "prep"
            if att.dang_xa(t):
                pha_san = "post"
            else:
                can_bang(pool, san)
        else:
            if not da_co_tuong and att.tick_lower is not None:
                tt.neo(t, (sqrt_price_at_tick(att.tick_gia) * 1.0001 ** 0.25) ** 2)
                tt.vol = cfg.get("vol_prep", 0.0)
            if att.dang_xa(t):
                tt.neo(t, pool.sqrt_price ** 2)
                tt.vol = cfg["vol_post"]
            else:
                arb.act(t, pool, tt)
        if (t + 1) % W == 0:
            for a in san_tro_cap:
                if a.v_thuong > 0:
                    ham = thuong_att if a.owner == att.owner else thuong
                    lich_tra.chot(t, a.owner, ham(a.v_thuong), pool.sqrt_price ** 2,
                                  gia_tham_chieu=gia_dau_cua_so)
        chu_lp = {p.owner for p in pool.positions()}
        rows = pool.log.rows
        chu_lp.update(r["owner"] for r in rows[doc_log:] if r["kind"] in ("mint", "burn"))
        doc_log = len(rows)
        lich_tra.thu_hoi(pool.sqrt_price ** 2, chu_lp, t)
        for owner, gia_tri in lich_tra.den_han(t, pool.sqrt_price ** 2):
            pool.log.append(t, "subsidy", owner, amount1=gia_tri, sqrt_price_after=pool.sqrt_price,
                            tick_after=pool.tick, liquidity_active_after=pool.liquidity)
        if t == T - 1:
            for pid in sorted({int(i) for i in pool.log.to_frame()["position_id"].dropna()}):
                if any(x > 0 for x in pool.fees_owed(pid)):
                    pool.collect(pid)
        if tran_dong is not None:
            tick = tick_chua_gia(pool)
            L_mau = pool.liquidity if tick == pool.tick else pool.liquidity_at(tick)
            tran_dong.quan_sat(t, L_mau + (0.0 if bot is None else bot.L_nay))
        if att.tick_lower is not None and att.t_rut is None:
            phi_c = sum(pool.phi_tick.get(j, 0.0) for j in range(*att.khoang_tuong()))
            if phi_tuong[0] is None:
                phi_tuong[0] = phi_c
            phi_tuong[1] = phi_c
        pool.log.append(t, "step", "platform", external_price=tt.external_price(t),
                        sqrt_price_after=pool.sqrt_price, tick_after=pool.tick,
                        liquidity_active_after=pool.liquidity)

    if ghi is not None and san is None:
        tt.external_price(T - 1)
        ghi["soc"] = list(tt.soc)
    P_cuoi = pool.sqrt_price ** 2
    chua_chot = {} if T % W == 0 else {
        a.owner: (thuong_att if a.owner == att.owner else thuong)(a.v_thuong) for a in san_tro_cap if a.v_thuong > 0}
    pool.log.meta = dict(cfg, chi_tu_quay=0.0 if quay is None else quay.chi_phi, vol_tu_quay=0.0 if quay is None else quay.khoi_luong, c_A=att.c_A, seed=seed, V_ky_vong=V_ky_vong, victim_t_vao=list(gio_vao), victim_L_tran=L_tran, Q_eff=Q_eff, subsidy_pending=lich_tra.con_treo(P_cuoi),
                         subsidy_pending_attacker=lich_tra.con_treo(P_cuoi, att.owner),
                         subsidy_chua_chot=sum(chua_chot.values()), subsidy_chua_chot_attacker=chua_chot.get(att.owner, 0.0),
                         subsidy_clawed=lich_tra.da_thu_hoi, attacker_farm_accounts=m_att, t_rut=att.t_rut,
                         wall_tick=att.tick_gia, wall_range=att.khoang_tuong(), L_A_eff=L_A_eff, attacker_inventory_left=att.kho, P0=z0 ** 2, arb_da_chi=arb.da_chi,
                         **({} if san is None else dict(san_ban0=san.ban0, san_arb0=san.arb0, san_gia_cuoi=san.gia)),
                         **({} if dong_kq is None else dict(dong_sau_sap_kq=dong_kq)),
                         dyncap_t_bao_dau=None if tran_dong is None else tran_dong.t_bao_dau,
                         dyncap_so_buoc=0 if tran_dong is None else tran_dong.so_buoc_bat,
                         pe_farmer=MangMeta(pe_farmer), Q_buoc=MangMeta(Q_buoc),
                         attacker_giu_them=att.giu_them, attacker_von_tuong=att.von_tuong,
                         attacker_n_chinh=att.n_chinh, attacker_mu_cuoi=att.mu_cuoi,
                         attacker_chi_phi_ne=att.chi_phi_ne() if ne else 0.0,
                         attacker_von_dem=att.von_dem if ne else 0.0,
                         attacker_von_them=att.von_them() if ne else 0.0,
                         attacker_chi_phi_von_them=att.chi_phi_von_them() if ne else 0.0,
                         attacker_chuan_bi=gio_chuan_bi(att),
                         attacker_L_nen_tuong=getattr(att, "L_nen_tuong", None) if ne else None,
                         **({} if att.kho_ti_le is None else dict(attacker_inventory=att.kho_dau,
                                                                  attacker_inventory_cfg=cfg["attacker_inventory"],
                                                                  attacker_x_nap_tuong=att.x_nap_tuong)),
                         pwr_ghi=None if pwr is None else {a.owner: DanhSachMeta(a.lich_su_ghi) for a in san_tro_cap},
                         pld_bao_dong=None if pwrd is None else DanhSachMeta(pwrd.bao_dong),
                         pwr_giu_lai=None if (pwr is None and not cfg.get("pwr_bong")) else {
                             "tuong": sum(a.giu_lai_tuong for a in san_tro_cap),
                             "tong": sum(a.giu_lai_tong for a in san_tro_cap), "bong": pwr is None},
                         phi_tuong=None if phi_tuong[0] is None else phi_tuong[1] - phi_tuong[0],
                         w_victim_chon=w_victim, victim_vi_tri_chon=vi_tri_v, victim_c_eff=c_von, lp_lanh_manh_kq=[a.tom_tat(W) for a in lp_lm],
                         fee_balances=pool.fee_balances())
    if dem_hoi is not None:
        pool.log.meta.update(dem_hoi.kq())
    if vi is not None:
        pool.log.meta["von_nghe"] = von_nghe(cfg, seed)
    if phan_ung is not None:
        pool.log.meta["victim_phan_ung_kq"] = [dict(owner=v.owner, thay=thay, d=d_pu, t_phan_ung=v.t_phan_ung)
                                               for v, (thay, d_pu) in zip(victims, phan_ung)]
    if an_theo:
        pool.log.meta.update(
            wall_an_theo_kq=[a.tom_tat(pool) for a in an_theo],
            pwr_giu_theo=None if (pwr is None and not cfg.get("pwr_bong")) else sum(a.giu_lai_theo for a in san_tro_cap),
            pld_bao_dong_theo=None if pwrd is None else sum(1 for _, _, o, _ in pwrd.bao_dong
                                                             if o.startswith(TIEN_TO_THEO)))
    if bot is not None:
        pool.log.meta.update(
            lp_bot_kq=bot.tom_tat(),
            pwr_giu_bot=None if (pwr is None and not cfg.get("pwr_bong")) else sum(a.giu_lai_theo for a in san_tro_cap),
            pld_bao_dong_bot=None if pwrd is None else sum(1 for _, _, o, _ in pwrd.bao_dong if o == bot.owner))
    return pool.log


def run_frame(config: dict, seed: int, ghi: dict | None = None) -> pd.DataFrame:
    log = run(config, seed, ghi)
    df = log.to_frame()
    df.attrs["meta"] = TuDienMeta({k: DanhSachMeta(x) if type(x) is list else x for k, x in log.meta.items()})
    return df


if __name__ == "__main__":
    cfg = nap_config(sys.argv[1] if len(sys.argv) > 1 else "co_so")
    s = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    df = run_frame(cfg, s)
    if len(sys.argv) > 3:
        df.to_csv(sys.argv[3], index=False)
    print(df.groupby(["kind", "role"]).size().to_string())
    print({k: df.attrs["meta"][k] for k in ("t_m", "t_rut", "wall_tick", "attacker_inventory_left")})

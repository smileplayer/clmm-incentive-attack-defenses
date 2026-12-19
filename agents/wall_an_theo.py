"""Wall provider ăn theo: LP không phải kẻ tấn công, vào đúng khoảng tick của tường để ăn phí khối lượng farm,
rút sau một thời gian giữ cố định hoặc khi thấy tường giảm.

Chỉ dùng thông tin quan sát được trên chuỗi: thanh khoản ở tick chứa giá theo từng bước, và vị thế hẹp (≤ W_HEP tick)
của từng chủ phủ tick đó. Không biết t_0, t_oot, t_b.

Quy tắc:
  phát hiện  : L ở tick chứa giá ≥ m_phat_hien × trung vị L của N_nen bước trước, và có vị thế hẹp MỚI (chưa thấy ở
               bước trước) với L ≥ (m_phat_hien − 1) × trung vị đó; tường = chủ có tổng L hẹp mới lớn nhất, khoảng tick =
               vị thế lớn nhất của chủ đó; từ đó theo dõi đúng chủ này. m_phat_hien = 2 là lựa chọn mô hình (không có
               dữ liệu): vụ 0x430d_58118 có nền ở tick giá ≈ 0,57 L_A, ngưỡng 3 làm phát hiện trễ 29 giờ.
  vào        : tre_vao bước sau khi phát hiện, nếu tường còn; L = ty_le_L × L tường quan sát lúc vào.
  rút        : khi đã giữ ≥ giu bước ("giu"), hoặc L tường < nguong_rut × đỉnh tường đã thấy ("tuong_giam").
Tác nhân hành động trước kẻ tấn công trong một bước (run.py), nên thấy tường giảm muộn một bước: simulator rút tường
và xả cùng bước t_0, nên LP chỉ dựa vào tín hiệu tường giảm sẽ bị xuyên.

Mặc định (MAC_DINH) = trung vị thực nghiệm, ket_qua/that/wall_an_theo/phan_vi.csv và theo_vu.csv:
  n        7      ví ăn theo/vụ (vào trước t_oot), 23 vụ có attacker
  ty_le_L  0,0575 L đỉnh của ví / L attacker (tổng các ví attacker) lúc ví vào, 356 lượt
  tre_vao  23     giờ từ mint đầu của attacker tới mint đầu của ví, 414 lượt
  giu      28     giờ từ mint đầu tới lần về 0 cuối trước t_oot, 434 lượt
  nguong_rut 0,95 cùng mức t_0 của Lu (L tổng < 95% đỉnh); 68% lượt (269/398) rút khi L attacker < 95% đỉnh tới lúc đó
"""
from __future__ import annotations

import statistics
from typing import Any

from agents.base import Market, tick_chua_gia

MAC_DINH = {"n": 7, "ty_le_L": 0.0575, "tre_vao": 23, "giu": 28, "nguong_rut": 0.95, "m_phat_hien": 2.0,
            "N_nen": 24}
W_HEP = 10
TIEN_TO = "theo:"


def _L_tai_tick(pool: Any, tick: int) -> float:
    return pool.liquidity if tick == pool.tick else pool.liquidity_at(tick)


class WallAnTheo:

    def __init__(self, owner: str, ty_le_L: float = MAC_DINH["ty_le_L"], tre_vao: int = MAC_DINH["tre_vao"],
                 giu: int = MAC_DINH["giu"], nguong_rut: float = MAC_DINH["nguong_rut"],
                 m_phat_hien: float = MAC_DINH["m_phat_hien"], N_nen: int = MAC_DINH["N_nen"]):
        if ty_le_L <= 0 or tre_vao < 0 or giu < 1 or not 0 < nguong_rut <= 1 or m_phat_hien <= 1:
            raise ValueError("tham số wall ăn theo không hợp lệ")
        self.owner = owner
        self.ty_le_L, self.tre_vao, self.giu = float(ty_le_L), int(tre_vao), int(giu)
        self.nguong_rut, self.m_phat_hien, self.N_nen = float(nguong_rut), float(m_phat_hien), int(N_nen)
        self.lich_su: list[float] = []
        self.t_phat_hien: int | None = None
        self.tick_tuong: int | None = None
        self.chu_tuong: str | None = None
        self._da_thay: set[int] = set()
        self.lo: int | None = None
        self.hi: int | None = None
        self.dinh_tuong = 0.0
        self.pid: int | None = None
        self.t_vao: int | None = None
        self.t_ra: int | None = None
        self.ly_do_rut: str | None = None
        self.bi_xuyen = False
        self.L = 0.0
        self.vao0 = self.vao1 = 0.0
        self.ra0 = self.ra1 = 0.0
        self.phi = self.phi1_raw = self.phi0_raw = self.phat = self.il = 0.0
        self.P_ra: float | None = None

    def tuong_quan_sat(self, pool: Any, tick: int, chu: str | None = None,
                       chi_moi: set[int] | None = None) -> tuple[float, tuple[int, int] | None, str | None]:
        """(L, khoảng tick vị thế lớn nhất, chủ) của chủ tường: chủ cho trước, hoặc chủ có tổng L hẹp phủ tick lớn
        nhất; bỏ chính mình."""
        theo_chu: dict[str, float] = {}
        lon: dict[str, tuple[float, int, int]] = {}
        for p in pool.positions():
            if p.owner == self.owner or not (p.tick_lower <= tick < p.tick_upper):
                continue
            if p.tick_upper - p.tick_lower > W_HEP or (chi_moi is not None and p.id in chi_moi):
                continue
            theo_chu[p.owner] = theo_chu.get(p.owner, 0.0) + p.liquidity
            if p.liquidity > lon.get(p.owner, (0.0, 0, 0))[0]:
                lon[p.owner] = (p.liquidity, p.tick_lower, p.tick_upper)
        if chu is not None:
            return theo_chu.get(chu, 0.0), (lon[chu][1:] if chu in lon else None), chu
        if not theo_chu:
            return 0.0, None, None
        chu = max(theo_chu, key=theo_chu.get)
        return theo_chu[chu], lon[chu][1:], chu

    def act(self, t: int, pool: Any, market: Market) -> None:
        if self.t_ra is not None:
            return
        if self.t_phat_hien is None:
            tick = tick_chua_gia(pool)
            L_nay = _L_tai_tick(pool, tick)
            if self.lich_su:
                nen = statistics.median(self.lich_su[-self.N_nen:])
                L_moi, khoang, chu = self.tuong_quan_sat(pool, tick, chi_moi=self._da_thay)
                if khoang is not None and L_nay >= self.m_phat_hien * nen and L_moi >= (self.m_phat_hien - 1) * nen:
                    self.t_phat_hien, self.tick_tuong, self.chu_tuong = t, tick, chu
                    self.lo, self.hi = khoang
                    self.dinh_tuong = self.tuong_quan_sat(pool, tick, chu)[0]
            if self.t_phat_hien is None:
                self.lich_su.append(L_nay)
                self._da_thay = {p.id for p in pool.positions()}
                return
        L_t, _, _ = self.tuong_quan_sat(pool, self.tick_tuong, self.chu_tuong)
        if self.pid is None:
            if t < self.t_phat_hien + self.tre_vao:
                self.dinh_tuong = max(self.dinh_tuong, L_t)
                return
            if L_t < self.nguong_rut * self.dinh_tuong or L_t <= 0:
                self.t_ra, self.ly_do_rut = t, "khong_vao"
                return
            self.dinh_tuong = max(self.dinh_tuong, L_t)
            self.L = self.ty_le_L * L_t
            self.pid, self.vao0, self.vao1 = pool.mint(self.owner, self.lo, self.hi, self.L)
            self.t_vao = t
            return
        if not self.lo <= tick_chua_gia(pool) < self.hi:
            self.bi_xuyen = True
        if t - self.t_vao >= self.giu:
            self._rut(t, pool, "giu")
        elif L_t < self.nguong_rut * self.dinh_tuong:
            self._rut(t, pool, "tuong_giam")
        else:
            self.dinh_tuong = max(self.dinh_tuong, L_t)

    def _rut(self, t: int, pool: Any, ly_do: str) -> None:
        P = pool.sqrt_price ** 2
        f_truoc = pool.fees_owed(self.pid)
        self.ra0, self.ra1 = pool.burn(self.pid)
        self.phi0_raw, self.phi1_raw = pool.collect(self.pid)
        self.P_ra = P
        self.phi = self.phi1_raw + self.phi0_raw * P
        self.phat = max(0.0, (f_truoc[1] + f_truoc[0] * P) - self.phi)
        self.il = (self.ra0 - self.vao0) * P + (self.ra1 - self.vao1)
        self.t_ra, self.ly_do_rut = t, ly_do
        self.pid = None

    def tom_tat(self, pool: Any) -> dict:
        if self.pid is not None:
            P = pool.sqrt_price ** 2
            a0, a1 = pool.position_amounts(self.pid)
            f0, f1 = pool.fees_owed(self.pid)
            phi, il = f1 + f0 * P, (a0 - self.vao0) * P + (a1 - self.vao1)
            if not self.lo <= tick_chua_gia(pool) < self.hi:
                self.bi_xuyen = True
        else:
            phi, il = self.phi, self.il
        von = self.vao1 + self.vao0 * (self.P_ra if self.P_ra else pool.sqrt_price ** 2)
        return dict(owner=self.owner, t_phat_hien=self.t_phat_hien, t_vao=self.t_vao, t_ra=self.t_ra,
                    ly_do_rut=self.ly_do_rut, bi_xuyen=self.bi_xuyen, L=self.L, khoang=(self.lo, self.hi),
                    von_vao=von, phi=phi, phi1_raw=self.phi1_raw, phi0_raw=self.phi0_raw, phat=self.phat, il=il,
                    lai=phi + il)


def tao_ds(cfg_theo: dict | None) -> list[WallAnTheo]:
    """Danh sách tác nhân từ khóa config `wall_an_theo`; None hoặc n = 0 → rỗng (tắt). Tham số vô hướng dùng chung,
    hoặc danh sách độ dài n (mỗi ví một giá trị, ví dụ phân vị)."""
    if not cfg_theo:
        return []
    c = {**MAC_DINH, **cfg_theo}
    n = int(c.pop("n"))
    ds = []
    for k in range(n):
        tham = {key: (v[k] if isinstance(v, (list, tuple)) else v) for key, v in c.items()}
        ds.append(WallAnTheo(f"{TIEN_TO}{k}", **tham))
    return ds

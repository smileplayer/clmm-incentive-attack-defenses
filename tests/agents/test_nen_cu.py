"""Thanh khoản nền có sẵn lúc t = 0 coi là đã đứng bg_tuoi_dau giờ (Đức chốt 07/12: bể đang hoạt động, nền cũ hơn
H_D = 720 h). Chỉ đổi tuổi lot (t_mint), không đổi log; PWR không đổi vì nền rộng; PLD thấy nền là thanh khoản cũ."""
import pandas as pd

from defenses.pld import PLD
from engine import Pool, sqrt_price_at_tick
from scenarios.batch import cau_hinh_bien_the
from scenarios.quet_gd2 import danh_sach_viec
from scenarios.run import dung_nen, run_frame

Z0 = sqrt_price_at_tick(0) * 1.0001 ** 0.25


def cfg(**them) -> dict:
    return dict(cau_hinh_bien_the({"id": "NC", "k": 0.8}, "f001"), victim_type="adaptive", **them)


def test_dung_nen_mac_dinh_tuoi_0():
    pool = Pool(0.0001, Z0)
    pool.t = 0
    dung_nen(pool, cfg(), Z0)
    assert pool._positions and all(st.t_mint == 0 for st in pool._positions.values())


def test_dung_nen_cu_lui_t_mint_khong_doi_log():
    pool = Pool(0.0001, Z0)
    pool.t = 0
    dung_nen(pool, cfg(bg_tuoi_dau=720), Z0)
    assert all(st.t_mint == -720 for st in pool._positions.values())
    assert all(r["t"] == 0 for r in pool.log.rows)
    pool.t = 48
    pid, _, _ = pool.mint("attacker:0", pool.tick, pool.tick + 1, 1e8)
    assert PLD().r(pool, pool.tick) < float("inf")
    assert PLD().tuoi_be(pool) == 48 + 720


def test_pwr_khong_doi_khi_nen_cu():
    a = run_frame(cfg(defense={"name": "pwr", "H": 168, "w_min": 10}), seed=0)
    b = run_frame(cfg(defense={"name": "pwr", "H": 168, "w_min": 10}, bg_tuoi_dau=720), seed=0)
    pd.testing.assert_frame_equal(a, b)


def test_luoi_tdsc_dat_nen_cu():
    assert all(v[6]["cfg"]["bg_tuoi_dau"] == 720 for v in danh_sach_viec("tdsc", seeds=1, nhanh=True))

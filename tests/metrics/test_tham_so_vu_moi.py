"""Tùy chọn bộ vụ thay thế cho tham_so_vu (11/12/2026): bảng vụ + thư mục gốc riêng (12 vụ mới từ subgraph),
mặc định giữ nguyên 29 vụ. Viết trước khi cài."""
import json

import pandas as pd
import pytest

from metrics.tham_so_vu import LU_BREACH

COT = ["block", "tx_index", "log_index", "tx_hash", "kind", "owner", "tick_lower", "tick_upper", "liquidity",
       "amount0", "amount1", "sqrt_price_x96", "tick", "liquidity_active"]
Q96 = 2 ** 96
T_M, T_B = 1_000_000, 1_002_400


def _thu_muc(goc, ten="0xabcdef12_1000000"):
    th = goc / ten
    th.mkdir(parents=True)
    ev = [dict(block=900_000, tx_index=0, log_index=1, tx_hash="0x1", kind="mint", owner="0xo", tick_lower=-1000,
               tick_upper=1000, liquidity="50", amount0="1", amount1="1"),
          dict(block=T_M, tx_index=0, log_index=1, tx_hash="0x2", kind="mint", owner="0xo", tick_lower=0, tick_upper=1,
               liquidity="100", amount0="1", amount1="0")]
    pd.DataFrame(ev, columns=COT).to_csv(th / "su_kien.csv", index=False)
    sw = [dict(block=b, tx_index=0, log_index=5, tx_hash=f"0x{b}", kind="swap", owner="0xs",
               amount0="1000", amount1="-1000", sqrt_price_x96=str(Q96 if b <= T_B else int(Q96 * 0.9995)),
               tick=0 if b <= T_B else -5, liquidity_active="150") for b in range(T_M - 20_000, T_B + 500, 50)]
    pd.DataFrame(sw, columns=COT).to_csv(th / "swap_day_du.csv", index=False)
    return ten


def _bang(f, ten, huong):
    pd.DataFrame([dict(vu_id="0xabcd_0", pool="0xabcdef1200000000000000000000000000000000", tick_lower=0,
                       tick_upper=1, t_m=T_M, t_b=T_B, thu_muc=ten, LA_goc="100", n_nan_nhan_goc=2,
                       huong=huong)]).to_csv(f, index=False)


def test_bang_vu_doc_bang_csv_khi_truyen_nguon(tmp_path):
    from metrics.tham_so_vu import bang_vu
    f = tmp_path / "bang.csv"
    _bang(f, "x_1", 1)
    b = bang_vu(f)
    assert len(b) == 1 and b["vu_id"].iloc[0] == "0xabcd_0" and int(b["t_b"].iloc[0]) == T_B
    assert {"pool", "tick_lower", "tick_upper", "t_m", "t_b", "thu_muc", "LA_goc", "n_nan_nhan_goc"} <= set(b.columns)


@pytest.mark.skipif(not LU_BREACH.exists(), reason="thiếu artifact Lu")
def test_chay_bo_vu_rieng_ghi_file_rieng_va_dung_huong_trong_bang(tmp_path):
    from metrics.tham_so_vu import chay
    ten = _thu_muc(tmp_path / "vu")
    f = tmp_path / "bang.csv"
    _bang(f, ten, 1)
    ra, ra_nen = tmp_path / "ts.csv", tmp_path / "ts_nen.json"
    b = chay(ra=ra, ra_nen=ra_nen, bang=f, goc_vu=tmp_path / "vu")
    assert ra.exists() and ra_nen.exists()
    r = pd.read_csv(ra).iloc[0]
    assert r["vu_id"] == "0xabcd_0" and int(r["huong"]) == 1 and r["thu_muc"] == ten and int(r["n_nan_nhan_goc"]) == 2
    assert r["L_A_nguon"] == "bai_goc" and r["L_A"] == pytest.approx(100.0)
    assert "0xabcd_0" in json.loads(ra_nen.read_text(encoding="utf-8"))
    assert len(b) == 1


@pytest.mark.skipif(not LU_BREACH.exists(), reason="thiếu artifact Lu")
def test_chay_bo_vu_rieng_khong_co_huong_thi_suy_tu_swap(tmp_path):
    from metrics.tham_so_vu import chay
    ten = _thu_muc(tmp_path / "vu")
    f = tmp_path / "bang.csv"
    _bang(f, ten, None)
    with pytest.warns(UserWarning, match="suy từ swap"):
        b = chay(ra=tmp_path / "a.csv", ra_nen=tmp_path / "a.json", bang=f, goc_vu=tmp_path / "vu")
    assert int(b["huong"].iloc[0]) == -1


def test_duong_dan_bo_vu_mac_dinh_khong_doi():
    from metrics import tham_so_vu as T
    assert T.duong_dan("cu") == dict(bang=None, goc_vu=None, ra=T.RA, ra_nen=T.RA_NEN)
    m = T.duong_dan("moi")
    assert m["ra"].name == "tham_so_vu_moi.csv" and m["ra_nen"].name == "tham_so_vu_moi_nen.json"
    assert m["goc_vu"].name == "vu_moi" and m["bang"].name == "bang_vu_moi.csv"
    assert m["ra"] != T.RA and m["ra_nen"] != T.RA_NEN

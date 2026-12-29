"""ngoai_mau_rq1.doc_that đổi block → giờ bằng moc.csv / mốc nâng cấp, không chia cố định 4.800 block/giờ (10/12/2026)."""
import json

import numpy as np
import pandas as pd
import pytest

from metrics.ngoai_mau_rq1 import doc_that
from metrics.thoi_gian_block import BLOCK_MAXWELL


def _dung(tmp_path, t_m, t_b, moc):
    dr = tmp_path / "vu" / "be_x"
    dr.mkdir(parents=True)
    (tmp_path / "phan_phoi").mkdir()
    pd.DataFrame([dict(vu_id="x_1", thu_muc="be_x", n_victim=1, t_m=t_m, t_b=t_b)]).to_csv(
        tmp_path / "phan_phoi" / "lich_tan_cong.csv", index=False)
    pd.DataFrame(dict(vi=["0xv"], nhom=["nan_nhan_ung_vien"])).to_csv(dr / "phan_vai_x_1.csv", index=False)
    pd.DataFrame(dict(tx_hash=["0x1"], block=[t_m + 2400], loai_npm=["tang"], **{"from": ["0xV"]})).to_csv(dr / "vi_lenh.csv", index=False)
    (dr / "tom_tat_vu_x_1.json").write_text(json.dumps(dict(token_bi_xa=0)))
    gb = 1.5 if t_b < BLOCK_MAXWELL else 0.75
    b = np.arange(t_b - int(14 * 3600 / gb), t_b, 600)
    h = np.floor((b - t_b) * gb / 3600)
    pd.DataFrame(dict(block=b, amount0=0, amount1=np.where(h >= -7, 2, 1))).to_csv(dr / "swap_day_du.csv", index=False)
    if moc is not None:
        moc.to_csv(dr / "moc.csv", index=False)
    return tmp_path


@pytest.mark.parametrize("dung_moc", [True, False])
def test_doc_that_truoc_maxwell_gio_dung(tmp_path, dung_moc):
    t_m = BLOCK_MAXWELL - 200_000
    t_b = t_m + 100_000
    moc = pd.DataFrame(dict(block=[t_m - 100_000, t_b + 50_000], ts=[0, 250_000 * 1.5])) if dung_moc else None
    r = doc_that(_dung(tmp_path, t_m, t_b, moc)).iloc[0]
    assert r.tre_nan_nhan_gio == pytest.approx(1.0)
    assert r.ty_so_truoc_sap == pytest.approx(2.0, rel=0.05)


def test_doc_that_lich_va_vu_o_hai_thu_muc(tmp_path):
    """lich_tan_cong.csv mới (04_clmm_simulator) + thư mục vụ chỉ đọc ở nơi khác (02_data/raw/rpc)."""
    t_m = BLOCK_MAXWELL + 1000
    goc = _dung(tmp_path / "vu_goc", t_m, t_m + 100_000, None)
    lich = tmp_path / "lich"
    (lich / "phan_phoi").mkdir(parents=True)
    (goc / "phan_phoi" / "lich_tan_cong.csv").rename(lich / "phan_phoi" / "lich_tan_cong.csv")
    r = doc_that(lich, vu_goc=goc / "vu").iloc[0]
    assert r.tre_nan_nhan_gio == pytest.approx(0.5)

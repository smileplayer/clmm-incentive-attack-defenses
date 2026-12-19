import pandas as pd
import pytest

from scenarios import lay_log_bsc as L
from scenarios.tai_vi_vu import (NPM_MAC_DINH, NPM_TOPIC, chon_swap_lon, chon_tx, chuan_hoa, cua_so_swap, do_nhay_cua_so_rut, gan_vai,
                                 giai_receipt, ke_hoach, l_rong_theo_vi, luong_xa, phan_vai, su_kien_tuong, t_rut_tuong, tai_swap,
                                 tai_vi_lenh, tai_vi_swap, token_xa, tom_tat_vu)

NPM = next(iter(NPM_MAC_DINH))
W = (100, 101)


def _w(v: int) -> str:
    return f"{v % (1 << 256):064x}"


def _su(rows):
    cot = ["block", "tx_index", "log_index", "tx_hash", "kind", "owner", "tick_lower", "tick_upper", "liquidity", "amount0", "amount1"]
    return pd.DataFrame(rows, columns=cot)


def _vu(**kw):
    d = dict(pool="0xabc", tick_lower=100, tick_upper=101, t_m=1000, t_b=5000, n_victim=1, wall_provider="", vu_id="x")
    d.update(kw)
    return pd.DataFrame([d])


SU = _su([
    (900, 0, 0, "0xa", "mint", NPM, 100, 101, 1000, 10, 20),
    (990, 0, 0, "0xb", "mint", NPM, 100, 101, 8000, 80, 160),
    (995, 0, 0, "0xc", "mint", NPM, 50, 150, 500, 5, 5),
    (996, 0, 0, "0xd", "mint", NPM, 300, 400, 99, 1, 1),
    (997, 0, 0, "0xe", "mint", NPM, 101, 102, 7, 1, 1),
    (3000, 0, 0, "0xf", "burn", NPM, 100, 101, 3000, 30, 60),
    (4000, 0, 0, "0x10", "burn", NPM, 100, 101, 5000, 50, 100),
    (4000, 0, 1, "0x10", "collect", NPM, 100, 101, 0, 50, 100),
    (9000, 0, 0, "0x11", "mint", NPM, 100, 101, 1, 1, 1),
])


def test_chon_tx_theo_tuong_va_thoi_gian():
    t = chon_tx(SU, _vu(), ngay_block=50)
    assert list(t.tx_hash) == ["0xb", "0xc", "0xe", "0xf", "0x10"] or set(t.tx_hash) == {"0xb", "0xc", "0xe", "0xf", "0x10"}
    assert t.tx_hash.is_unique
    assert len(chon_tx(SU, _vu(), 50, tat_ca=True)) == SU.tx_hash.nunique()
    assert "0xc" not in set(chon_tx(SU, _vu(), 50, rong_max=10).tx_hash)


def test_t_rut_va_cua_so():
    v = next(_vu().itertuples())
    assert t_rut_tuong(SU, v) == 4000
    assert t_rut_tuong(SU.iloc[:3], v) == 5000
    assert cua_so_swap(SU, _vu(), 100, 200) == [(3900, 5200)]
    gop = pd.concat([_vu(), _vu(t_m=1500, t_b=5300)])
    assert len(cua_so_swap(SU, gop, 100, 200)) == 1


def test_ke_hoach_dem_luot_goi(tmp_path):
    SU.to_csv(tmp_path / "su_kien.csv", index=False)
    pd.DataFrame({"block": [0, 5000, 10000], "ts": [0, 3750, 7500]}).to_csv(tmp_path / "moc.csv", index=False)
    k = ke_hoach(tmp_path, truoc_gio=0.1, sau_gio=0.1, swap_lon=7, buoc=300, bang=_vu(pool=tmp_path.name))
    assert (k["n_vu"], k["tx_lenh"], k["block_swap"], k["getlogs_swap"], k["receipt_swap"]) == (1, 7, 1961, 7, 7)
    assert k["tong"] == 7 + 7 + 7
    (tmp_path / "vi_lenh.csv").write_text("tx_hash,from\n0xb,0x1\n0xc,0x2\n")
    assert ke_hoach(tmp_path, swap_lon=7, bang=_vu(pool=tmp_path.name))["tx_lenh_con"] == 5
    assert ke_hoach(tmp_path, nhanh=True, bang=_vu(pool=tmp_path.name))["block_swap"] == 2000


def _receipt():
    nguoi = "0x" + "0" * 24 + "ab" * 20
    return {"from": "0xAAAA", "to": "0xBBBB", "logs": [
        {"address": NPM.upper().replace("0X", "0x"), "topics": [NPM_TOPIC["tang"], "0x" + _w(77)], "data": "0x" + _w(123) + _w(1) + _w(2)},
        {"address": NPM, "topics": [NPM_TOPIC["thu"], "0x" + _w(77)], "data": "0x" + nguoi[2:].rjust(64, "0") + _w(1) + _w(2)},
        {"address": "0xdead", "topics": [NPM_TOPIC["giam"], "0x" + _w(5)], "data": "0x" + _w(9) + _w(0) + _w(0)},
        {"address": NPM, "topics": ["0x" + "11" * 32], "data": "0x"},
    ]}


def test_giai_receipt():
    r = giai_receipt(_receipt(), "0xt", 42)
    assert [(x["loai_npm"], x["token_id"], x["liquidity"]) for x in r] == [("tang", 77, 123), ("thu", 77, 0)]
    assert r[0]["from"] == "0xaaaa" and r[0]["to"] == "0xbbbb" and r[0]["block"] == 42
    assert giai_receipt({"from": "0x1", "to": None, "logs": []}, "0xt")[0]["token_id"] == ""
    assert giai_receipt(None, "0xt")[0]["from"] == ""


class _RPCGia(L.RPC):

    def __init__(self):
        super().__init__("gia", 0.0)
        self.goi_ds = []

    def goi(self, method, params):
        self.goi_ds.append(method)
        if method == "eth_getTransactionReceipt":
            return {"from": "0xv" + params[0][-1], "to": "0xnpm", "logs": []}
        a, z = int(params[0]["fromBlock"], 16), int(params[0]["toBlock"], 16)
        chu = "0x" + "0" * 24 + "ab" * 20
        return [{"topics": [L.TOPIC["swap_uniswap"], chu, chu], "blockNumber": hex(b), "transactionIndex": "0x0",
                 "logIndex": "0x0", "transactionHash": f"0x{b:x}",
                 "data": "0x" + _w(-5 * b) + _w(b) + _w(2 ** 96) + _w(9) + _w(0)} for b in range(a, z + 1)]


def test_tai_dan_va_chay_tiep(tmp_path):
    rpc = _RPCGia()
    txs = pd.DataFrame({"tx_hash": ["0x1", "0x2", "0x3"], "block": [1, 2, 3]})
    assert tai_vi_lenh(rpc, txs, tmp_path, gioi_han=2) == 2
    assert tai_vi_lenh(rpc, txs, tmp_path) == 1
    assert len(pd.read_csv(tmp_path / "vi_lenh.csv")) == 3
    assert tai_swap(rpc, "0xpool", [(10, 14), (20, 21)], tmp_path, buoc=3) == 7
    n_goi = len(rpc.goi_ds)
    assert tai_swap(rpc, "0xpool", [(10, 14), (20, 21)], tmp_path, buoc=3) == 0
    assert len(rpc.goi_ds) == n_goi
    sw = pd.read_csv(tmp_path / "swap_day_du.csv")
    lon = chon_swap_lon(sw, 2, token=1)
    assert list(lon.tx_hash) == ["0x15", "0x14"] and list(lon.block) == [21, 20]
    assert tai_vi_swap(rpc, lon, tmp_path) == 2 and tai_vi_swap(rpc, lon, tmp_path) == 0


def test_gan_vai():
    vl = pd.DataFrame({"tx_hash": ["0xb", "0xc", "0xe", "0xf", "0x10"], "from": ["0xka", "0xnn", "0xnn", "0xka", "0xka"]})
    b = gan_vai(SU, vl, 100, 101, 5000)
    assert b.loc["0xka", "vai"] == "ke_tan_cong" and b.loc["0xnn", "vai"] == "nan_nhan"
    assert b.loc["0xka", "L_nap"] == 8000 and b.loc["0xka", "L_rut"] == 8000
    assert (b.loc["0xka", "block_nap_dau"], b.loc["0xka", "block_rut_cuoi"]) == (990, 4000)
    assert (b.loc["0xka", "token0_nap"], b.loc["0xka", "token0_rut"], b.loc["0xka", "token1_rut"]) == (80, 80, 160)
    assert b.loc["0xnn", "L_nap"] == 507 and b.loc["0xnn", "L_rong_tb"] == 500
    assert b.loc["?", "vai"] == "khac" and "0x11" not in set(SU.tx_hash[SU.block <= 5000])
    su2 = pd.concat([SU, _su([(4500, 0, 0, "0x20", "burn", NPM, 50, 150, 500, 5, 5)])], ignore_index=True)
    vl2 = pd.concat([vl, pd.DataFrame({"tx_hash": ["0x20"], "from": ["0xnn"]})])
    assert gan_vai(su2, vl2, 100, 101, 5000).loc["0xnn", "vai"] == "khac"
    assert gan_vai(SU.iloc[0:0], vl, 100, 101, 5000).empty


def test_luong_xa():
    swap = pd.DataFrame({"tx_hash": ["0x1", "0x2", "0x3", "0x4"], "amount0": [100, 50, -30, 400], "amount1": [-10, -5, 3, -40]})
    vs = pd.DataFrame({"tx_hash": ["0x1", "0x2", "0x3"], "from": ["0xKA", "0xka", "0xnn"]})
    r = luong_xa(swap, vs, {"0xka"})
    assert (r["token_xa_ban"], r["token_xa_mua"], r["token_dg_nhan"], r["n_swap"]) == (150, 0, 15, 2)
    assert abs(r["phu"] - 150 / 580) < 1e-12
    assert luong_xa(swap, vs.iloc[0:0], {"0xka"})["token_xa_ban"] == 0
    r1 = luong_xa(swap, vs, {"0xka"}, token_xa=1)
    assert (r1["token_xa_ban"], r1["token_xa_mua"], r1["token_dg_nhan"]) == (0, 15, 0)


def _sw(rows):
    return pd.DataFrame([dict(block=b, tx_index=0, log_index=i, tx_hash=f"0xs{i}", amount0=a0, amount1=a1, tick=t,
                              sqrt_price_x96=int((1.0001 ** t) ** 0.5 * 2 ** 96), liquidity_active=10 ** 28)
                         for i, (b, a0, a1, t) in enumerate(rows)])


def test_token_xa_hai_chieu():
    t1 = _sw([(100, 5, -50, 100), (1000, -10 ** 6, 10 ** 9, 100), (1002, 100, -9000, 5000), (1100, 1, -1, 5000)])
    assert token_xa(t1, 1000, 50) == 1
    t0 = _sw([(100, 5, -50, 100), (1000, 10 ** 9, -10 ** 6, 100), (1002, -100, 9000, -5000)])
    assert token_xa(t0, 1000, 50) == 0
    t = _sw([(10, 1, -1, 10000), (1000, 100, -10, 10000), (1001, -1, 150, 10000)])
    assert token_xa(t, 1000, 5) == 0


def test_token_xa_mau_thuan_va_khong_xac_dinh():
    mt = _sw([(100, 5, -50, 100), (1000, -10 ** 6, 10 ** 9, 100), (1002, 100, -9000, -5000)])
    with pytest.raises(ValueError, match="mâu thuẫn"):
        token_xa(mt, 1000, 50)
    with pytest.raises(ValueError, match="không có swap"):
        token_xa(mt, 10 ** 6, 50)
    with pytest.raises(ValueError, match="ròng đi vào"):
        token_xa(_sw([(100, -5, -5, 100), (1000, -5, -5, 100)]), 1000, 50)


def _mint(b, tx, liq, tl=100, tu=101, kind="mint"):
    return (b, 0, 0, tx, kind, NPM, tl, tu, liq, 1, 1)


def _lenh(tx, vi, tid, loai, liq, block=0):
    return dict(tx_hash=tx, **{"from": vi}, to=NPM, token_id=tid, block=block, loai_npm=loai, liquidity=liq)


BIG = 10 ** 27 + 7


def test_su_kien_tuong_khong_dem_trung_nap_rut_nap():
    su = chuan_hoa(_su([_mint(10, "0xa1", BIG), _mint(20, "0xa2", 5, kind="burn"), _mint(30, "0xa3", 3 * BIG),
                        _mint(40, "0xa4", BIG + 5, kind="burn"), _mint(50, "0xa5", 2 * BIG)]).astype({"liquidity": object}))
    vl = pd.DataFrame([_lenh("0xa1", "0xaa", 1, "tang", BIG), _lenh("0xa2", "0xaa", 1, "giam", 5), _lenh("0xa3", "0xaa", 1, "tang", 3 * BIG),
                       _lenh("0xa4", "0xaa", 1, "giam", BIG + 5), _lenh("0xa5", "0xaa", 2, "tang", 2 * BIG)])
    ev = su_kien_tuong(su, vl, 100, 101)
    assert list(ev.khoa) == ["nft1", "nft1", "nft1", "nft1", "nft2"] and set(ev.chu) == {"0xaa"}
    assert l_rong_theo_vi(ev, 45) == {"0xaa": BIG - 5 + 3 * BIG - (BIG + 5)}
    assert l_rong_theo_vi(ev, 100) == {"0xaa": BIG - 5 + 3 * BIG - (BIG + 5) + 2 * BIG}
    assert l_rong_theo_vi(ev[ev.block <= 20], 10) == {"0xaa": BIG} and l_rong_theo_vi(ev, 5) == {}


def test_phan_vai_nhieu_co_va_ban_khong_co_lp():
    tb = 10_000
    su = chuan_hoa(_su([
        _mint(100, "0xm1", 400),
        _mint(100, "0xm2", 600),
        _mint(100, "0xm3", 200),
        _mint(9500, "0xb1", 300, kind="burn"),
        _mint(9800, "0xb3", 200, kind="burn"),
        _mint(12000, "0xb2", 600, kind="burn"),
    ]).astype({"liquidity": object}))
    vl = pd.DataFrame([_lenh("0xm1", "0xaw", 1, "tang", 400), _lenh("0xm2", "0xbw", 2, "tang", 600), _lenh("0xm3", "0xcw", 3, "tang", 200),
                       _lenh("0xb1", "0xaw", 1, "giam", 300), _lenh("0xb3", "0xcw", 3, "giam", 200), _lenh("0xb2", "0xbw", 2, "giam", 600)])
    sw = chuan_hoa(_sw([(100, 1, -1, 50), (9990, 0, 0, 50), (10000, -200, 9000, 50), (10001, -20, 1000, 50), (10002, -1, 10, 50),
                        (10003, -5, 100, 50), (10100, -1, -1, 900)]).assign(tx_hash=["0xs0", "0xs1", "0xd1", "0xa1s", "0xe1", "0xx1", "0xs6"]))
    vs = pd.DataFrame({"tx_hash": ["0xd1", "0xa1s", "0xe1"], "from": ["0xdw", "0xaw", "0xew"]})
    bang, ctx = phan_vai(su, vl, sw, vs, 100, 101, 1000, tb, 1, cua_so_rut=1200, cua_so_sap=300, nguong_ban=0.01)
    assert bang.loc["0xaw", "ban_lon"] and bang.loc["0xaw", "rut_truoc_sap"] and bang.loc["0xaw", "nhom"] == "tan_cong"
    assert bang.loc["0xaw", "L_rut"] == 300 and bang.loc["0xaw", "L_tb"] == 100 and bang.loc["0xaw", "con_lai_luc_sap"]
    assert bang.loc["0xcw", "rut_truoc_sap"] and not bang.loc["0xcw", "ban_lon"] and bang.loc["0xcw", "L_rut"] == 200
    assert bang.loc["0xbw", "nhom"] == "nan_nhan_ung_vien" and bang.loc["0xbw", "con_lai_luc_sap"] and not bang.loc["0xbw", "rut_truoc_sap"]
    assert bang.loc["0xbw", "block_rut_sau"] == 12000 and bang.loc["0xbw", "L_tb"] == 600
    assert "0xdw" in bang.index and bang.loc["0xdw", "ban_lon"] and bang.loc["0xdw", "L_tb"] == 0 and not bang.loc["0xdw", "rut_truoc_sap"]
    assert bang.loc["0xdw", "ban_token_xa"] == 9000 and abs(bang.loc["0xdw", "ty_trong_ban"] - 9000 / 10110) < 1e-12
    assert "0xew" in bang.index and not bang.loc["0xew", "ban_lon"] and bang.loc["0xew", "nhom"] == "khac"
    assert abs(ctx["ban_chung"]["do_phu"] - 10010 / 10110) < 1e-12
    tt = tom_tat_vu(bang, ctx, sw)
    assert tt["so_vi_rut_truoc_sap"] == 2 and tt["L_rut_truoc_sap"] == 500 and tt["so_vi_ban_lon"] == 2
    assert tt["L_tai_tuong_truoc_sap"] == 1200 and abs(tt["ty_trong_vi_lon_nhat_tai_tuong"] - 0.5) < 1e-12
    assert tt["so_vi_con_lai_luc_sap"] == 2 and tt["L_con_lai_luc_sap"] == 700 and tt["tick_tai_t_b"] == 50
    dn = do_nhay_cua_so_rut(ctx["ev"], sw, tb, (100, 1200))
    assert list(dn.so_vi) == [0, 2]


def test_su_kien_tuong_che_do_tuong():
    su = chuan_hoa(_su([_mint(10, "0xr", 5, tl=50, tu=150), _mint(10, "0xd", 7)]).astype({"liquidity": object}))
    vl = pd.DataFrame([_lenh("0xr", "0xrw", 1, "tang", 5), _lenh("0xd", "0xddw", 2, "tang", 7)])
    assert set(su_kien_tuong(su, vl, 100, 101, "chua").chu) == {"0xrw", "0xddw"}
    assert set(su_kien_tuong(su, vl, 100, 101, "dung").chu) == {"0xddw"}


def test_chia_phan_khong_giao_nhau_va_du():
    import pandas as pd
    from scenarios.tai_vi_vu import chia_phan
    d = pd.DataFrame({"tx_hash": [f"0x{i}" for i in range(10)]})
    ph = [set(chia_phan(d, (i, 3)).tx_hash) for i in (1, 2, 3)]
    assert set().union(*ph) == set(d.tx_hash) and sum(len(x) for x in ph) == 10
    assert chia_phan(d, None) is d


def test_doc_vi_lenh_gop_cac_phan(tmp_path):
    from scenarios.tai_vi_vu import COT_LENH, _da_co_lenh, _doc_vi_lenh, _ghi_dong
    mot = dict(tx_hash="0xa", token_id="1", block="5", loai_npm="tang", liquidity="9", to="0xn")
    mot["from"] = "0xw"
    hai = dict(mot, tx_hash="0xb")
    _ghi_dong(tmp_path / "vi_lenh_p1.csv", [mot], COT_LENH)
    _ghi_dong(tmp_path / "vi_lenh_p2.csv", [hai], COT_LENH)
    assert _da_co_lenh(tmp_path) == {"0xa", "0xb"}
    assert set(_doc_vi_lenh(tmp_path).tx_hash) == {"0xa", "0xb"}
    assert _doc_vi_lenh(tmp_path / "khong_co").empty


def test_cua_so_block_theo_thoi_gian():
    from metrics.thoi_gian_block import BLOCK_MAXWELL
    from scenarios.tai_vi_vu import CUA_SO_RUT_DO_NHAY_GIAY, cua_so_block
    assert cua_so_block(BLOCK_MAXWELL + 50_000, 900) == 1200
    assert cua_so_block(BLOCK_MAXWELL - 50_000, 900) == 600
    moc = pd.DataFrame(dict(block=[0, 100_000], ts=[0, 150_000]))
    assert cua_so_block(50_000, 900, moc) == 600
    assert CUA_SO_RUT_DO_NHAY_GIAY == (75, 900, 3600)


def test_tom_tat_vu_gio_tu_t_m_theo_timestamp():
    from scenarios.tai_vi_vu import tom_tat_vu
    ev = pd.DataFrame(columns=["block", "kind", "chu", "L"])
    bang = pd.DataFrame(dict(rut_truoc_sap=[True], ban_lon=[False], con_lai_luc_sap=[False], L_rut=[5], block_rut_dau=[9500], block_rut_cuoi=[9600],
                             ty_trong_ban=[0.0], ban_token_xa=[0], L_tb=[0]), index=["0xa"])
    sw = pd.DataFrame(dict(block=[9000, 10_000], tx_index=[0, 0], log_index=[0, 0], liquidity_active=[1, 1], tick=[0, 5]))
    ctx = dict(ev=ev, t_m=1000, t_b=10_000, cua_so_rut=600, cua_so_sap=150, token_xa=0, che_do="chua",
               ban_chung=dict(tong_ban=0, token_dg_ra=0, do_phu=0.0), moc=pd.DataFrame(dict(block=[0, 20_000], ts=[0, 30_000])))
    tt = tom_tat_vu(bang, ctx, sw)
    assert tt["gio_tu_t_m_den_lan_rut_dau"] == pytest.approx(8500 * 1.5 / 3600)

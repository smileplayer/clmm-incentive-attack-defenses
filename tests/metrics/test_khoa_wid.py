"""Hàng phí theo độ rộng của Bảng 2 ở cỡ tường kẻ tấn công tự chọn: mỗi ô (α, w0) một hàng, mốc là lượt không phòng thủ của chính lưới đó."""
import pandas as pd
import pytest

from metrics.e2_tdsc import khoa_wid

O = ("wid_a1.0_w10", "wid_a3.0_w200")


def bang(delta: dict, co: int, m=(0.1, 1.0)) -> pd.DataFrame:
    """delta: (biện pháp, m) → Δ."""
    return pd.DataFrame([dict(scenario_id=s, seed=sd, bp=b, victim_type=v, ke_tan_cong=co, dc_excess=delta[b, x], dc_farm_pnl=0.0, dc_farm_treo=0.0, m_LA=x,
                              breached=1.0, victim_loss_full=delta[b, x], subsidy_total=10.0, vol_farmer=100.0 if b == "khong" else 80.0, vol_tong=1.0, do_sap=-0.5, dc_paper=1.0)
                         for b in ("khong", *O) for x in m for s in ("a", "b") for sd in range(4) for v in ("adaptive", "omniscient")])


def test_moi_o_lay_co_tuong_loi_nhat_cua_chinh_no(tmp_path):
    d = {("khong", 0.1): 50.0, ("khong", 1.0): 100.0, (O[0], 0.1): 40.0, (O[0], 1.0): 20.0, (O[1], 0.1): 0.0, (O[1], 1.0): 120.0}
    chon, vao = tmp_path / "chon.csv", tmp_path / "vao.csv"
    bang(d, 1).drop(columns="ke_tan_cong").to_csv(chon, index=False)
    bang(d, 0, m=(1.0,)).drop(columns="m_LA").to_csv(vao, index=False)
    k = khoa_wid([chon], vao, B=20)
    assert list(k) == list(O)
    assert k[O[0]]["cutAdaptWid"] == pytest.approx(0.6) and k[O[1]]["cutAdaptWid"] == pytest.approx(-0.2)
    assert k[O[0]]["cutOmniWid"] == pytest.approx(0.6) and k[O[0]]["volLossNoWid"] == pytest.approx(0.2)
    assert {"ciLoWid", "ciHiWid", "lossCutWid", "rewSavedWid", "crashWid"} <= set(k[O[0]])

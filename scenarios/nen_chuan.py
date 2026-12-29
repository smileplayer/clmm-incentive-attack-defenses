"""Bộ cờ nền của bài. Lệnh không nêu cờ nền nào thì dùng cả bộ; nêu bất kỳ cờ nền nào thì chạy đúng như viết, nên lệnh cũ viết đủ
cờ (hoặc chỉ vài cờ) giữ nguyên ý nghĩa. `--nen cu` là mặc định trước 26/12/2026; `--nen chuan` là cả bộ, trừ cờ được nêu."""
import argparse

NEN_BSC = dict(c_V_gop=True, arb_truoc=True, farmer_hai_chieu=True, gia_ngoai_luc_xa=True, bien_the="f001_sau045_that_s5")
NEN_VU = dict(min_=True, tham_so="swap", c_V_gop=True, theo_lu=True, dong_sau=True, pwr=True, tuong_that=True, moc_ben=True,
              nen_truoc=True, farmer_hai_chieu=True, thuong_5_phi=True, gia_ngoai_luc_xa=True)
NEN_TN = dict(kieu="that_v2_2chieu_gx")


def them_co_nen(ap: argparse.ArgumentParser, bo: dict) -> None:
    ap.add_argument("--nen", choices=("chuan", "cu"), default=None,
                    help=f"nền chuẩn của bài: {viet(ap, bo)}. Không nêu cờ nào trong số đó thì dùng cả bộ, có nêu thì chạy đúng như viết; "
                         "cu: mặc định trước 26/12/2026; chuan: cả bộ, trừ cờ được nêu".replace("%", "%%"))


def viet(ap: argparse.ArgumentParser, bo: dict) -> str:
    ten = {x.dest: x.option_strings[0] for x in ap._actions if x.option_strings}
    return " ".join(ten[k] if v is True else f"{ten[k]} {v}" for k, v in bo.items())


def dat_nen(ap: argparse.ArgumentParser, a: argparse.Namespace, bo: dict, co_nen: bool = True) -> bool:
    """Điền bộ cờ nền vào a, trả về True nếu đang dùng nền chuẩn. Cờ nền phải có mặc định None hoặc False thì mới biết lệnh có nêu
    hay không. co_nen=False: chế độ không có nền chuẩn."""
    neu = {k for k in bo if getattr(a, k) not in (None, False)}
    if a.nen == "chuan" and not co_nen:
        ap.error("--nen chuan không dùng được với chế độ này")
    if not co_nen or a.nen == "cu" or (a.nen is None and neu):
        return False
    dat = {k: v for k, v in bo.items() if k not in neu}
    for k, v in dat.items():
        setattr(a, k, v)
    print(f"nền chuẩn: {viet(ap, dat)}   (mặc định trước đây: --nen cu)")
    return True

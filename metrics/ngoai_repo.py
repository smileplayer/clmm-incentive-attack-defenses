"""Vị trí dữ liệu nằm ngoài repo này (bài gốc, log thô, phần đo thực nghiệm, bài báo).

Repo phải chạy được một mình (Modal, máy của thành viên khác), nên không giả định có thư mục dự án bao quanh.
Thứ tự tìm: biến môi trường CLMM_DU_AN, rồi thư mục cha gần nhất có 01_literature/lu_original. Không thấy thì mọi đường dẫn
dưới đây trỏ vào một thư mục không tồn tại, để .exists() trả về False và lệnh mở file báo lỗi nêu rõ tên này."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _du_an() -> Path:
    if os.environ.get("CLMM_DU_AN"):
        return Path(os.environ["CLMM_DU_AN"])
    return next((p for p in REPO.parents if (p / "01_literature" / "lu_original").is_dir()), REPO / "KHONG_THAY_DU_AN_dat_bien_CLMM_DU_AN")


DU_AN = _du_an()
LU_ORIGINAL = DU_AN / "01_literature" / "lu_original"
LU = LU_ORIGINAL / "submission"
RAW_SUBGRAPH = DU_AN / "02_data" / "raw" / "subgraph"
RAW_RPC = DU_AN / "02_data" / "raw" / "rpc"
SWAP_29 = DU_AN / "02_data" / "processed" / "swap_29_vu"
BANG_HOI_NGHI = DU_AN / "02_data" / "processed" / "bang_hoi_nghi"   # bảng lưới của simulator hội nghị, để so
SUBGRAPH = DU_AN / "03_empirical" / "subgraph_analysis"
JOURNAL = DU_AN / "07_paper" / "journal"

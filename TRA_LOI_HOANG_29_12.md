# Trả lời báo cáo E3 và E6 của Hoàng (29/12/2026)

**Tóm lại:** E3 chạy được ngay sau khi lấy code mới của nhánh `journal`, không phải chờ tài liệu nào. Đức gửi riêng các file của bản thảo (hướng dẫn thí nghiệm, danh sách khóa, phần thiết kế hook, chứng minh Lemma 8), vì repo này công khai. Các file đó chưa từng có trên GitHub nên Hoàng tìm không thấy là đúng.

Mục 3 và 9 của `HOP_NHOM_can_chot_23_12.md`: ghi nhận Hoàng đồng ý, coi như đã chốt.

## 1. Bốn câu hỏi ở mục 1 của báo cáo

| Câu | Trả lời |
|---|---|
| 1. Hướng dẫn và Lemma 8 | Gửi riêng, kèm một trang ghi chú cho E6. Tiêu chí đạt là một bất đẳng thức một chiều, không phải cận sai số, nên ngưỡng 10⁻¹⁵ không dùng để nghiệm thu |
| 2. Bảng 3, mẫu số, chi phí vốn | Xem mục 2 dưới đây |
| 3. Hàng `tat_thuong` | Làm theo đúng đề xuất của Hoàng. `--ne` nay nhận thẳng `tat_thuong`, 600 lượt |
| 4. Máy đo, số lần lặp, hook | Xem mục 4 |

## 2. Mẫu số và chi phí ở Bảng 3

- **Các hàng né có cấu trúc:** phần thu lại = trung bình Δ khi có phòng thủ và có né, chia trung bình Δ của lượt `khong` + `khong_ne`. Hai bên ghép cùng kịch bản, loại nạn nhân, cỡ tường và seed. Lấy tỉ số của hai trung bình, không lấy trung bình của từng tỉ số.
- **Hộp đen:** `--tom_tat` chia cho Δ khi **không phòng thủ mà kẻ tấn công cũng được tìm kiếm** (dòng `khong`, `kieu = tim`). Chốt tạm dùng mẫu số này cho cả bảng, vì hai bên cùng được tối ưu. Nó khác mẫu số của các hàng né có cấu trúc, nên phải ghi ở chú thích bảng. File `kiem` có đủ cột để tính thêm cách chia cho tấn công theo kịch bản gốc (`kieu = goc`), không phải chạy lại.
- **Không trừ chi phí vốn vào Δ.** Δ trong bảng là số gộp: `dc_excess + dc_farm_pnl`. Lệnh ở `NHAC_NHOM_23_12.md` không có `--tru_chi_phi` nên chưa trừ gì. Chi phí để ở cột riêng (`chi_phi_ne`, `chi_phi_c_K`). Nếu muốn báo thêm Δ ròng thì trừ đúng một lần từ `loi_tang_them`; đừng trừ từ các cột `obj_*` của lần chạy có `--tru_chi_phi`, vì các cột đó đã trừ rồi.
- **Hàng đệm:** dùng kiểu `bac4_rua_dem` (đệm 1,1 lần mức cần). `bac4_rua_dem3` (gấp ba) chỉ để thử độ nhạy.
- **Khoảng tin cậy:** `--tom_tat` chưa in. Lấy mẫu lại theo kịch bản rồi theo seed, B = 2.000, seed 2026.

## 3. Chạy E3

Số lượt Hoàng tính là đúng: 30 × 39 × 2 × 10 = 23.400, chọn cỡ tường ở seed 0–4, đo ở seed 5–14. Thêm 600 lượt `tat_thuong` là 24.000.

Chạy theo thứ tự này, mỗi lệnh bỏ qua phần đã có:

```powershell
$env:PYTHONIOENCODING="utf-8"; python -m scenarios.quet_gd2 --ne --bp khong,tat_thuong,pwr,pwr24,pwr72,pwr_w3 --seeds 10 --c_V_gop --arb_truoc --farmer_hai_chieu --gia_ngoai_luc_xa --bien_the f001_sau045_that_s5 --co_tuong ket_qua/gd2/tomtat_F_f001_sau045_that_s5_v5_cVgop_at_2chieu_gx.csv
```

```powershell
$env:PYTHONIOENCODING="utf-8"; python -m scenarios.quet_gd2 --ne --seeds 10 --c_V_gop --arb_truoc --farmer_hai_chieu --gia_ngoai_luc_xa --bien_the f001_sau045_that_s5 --co_tuong ket_qua/gd2/tomtat_F_f001_sau045_that_s5_v5_cVgop_at_2chieu_gx.csv
```

- **Thời gian:** khoảng 2 giây một lượt trên máy Đức, tức cả lưới khoảng 12 giờ CPU (ước từ 2 trên 30 kịch bản). Muốn chia n cửa sổ thì thêm `--chia i/n`, xong chạy lại lệnh với `--gop`. Mỗi cửa sổ tốn gần 1 GB RAM.
- **Hộp đen:** hai lệnh ở `NHAC_NHOM_23_12.md` dùng được, ước 8 giờ CPU cho 240 giờ và 24 giờ CPU cho 2.160 giờ. Ước này thô, nên chạy thử vài kịch bản trước.
- **Các biện pháp cũ trong hộp đen** (cap50 và khoảng tỉ lệ thắng ở các biện pháp khác) chưa nằm trong lệnh đó. Chạy sau cùng ở không gian `ngan`, với `--bien_phap khong,cap50,cap05,delay168,warn40,dyncap,phat168`.
- **Seed kiểm của hộp đen** là 10–19 (cố định trong code), không phải 100–109 như hướng dẫn ghi. Giữ 10–19 và sửa câu trong hướng dẫn. Seed huấn luyện là 0–2 nên hai phần không trùng nhau.
- **Chưa có code:** script đọc lưới né ra các khóa của Bảng 3, tỉ lệ lượt mà đệm có lời, và phép kiểm "tường né không bị báo động thì đệm phải đủ lớn".

Số vụ 22 (1.018 giờ, 83% tường già hơn 168 giờ) là số đo trên chuỗi của Đức, ghi tách khỏi kết quả E3 như Hoàng đề xuất.

## 4. E6

- **Phần giữ lại được:** w chia cho tick spacing, hẹp là w < 10, trẻ là dưới 168 giờ, rút từ lô mới nhất trước. Những điểm này khớp thiết kế.
- **Phần thiếu:** bản thử duyệt mọi lô nên gas tăng theo số lô. Thiết kế trong bài giới hạn số lô mỗi tick và gộp phần dư, nên gas bị chặn. Đây là phần cần làm tiếp; chi tiết ở ghi chú gửi riêng.
- **Hook thật hay mô hình:** hook gắn vào CL pool manager của PancakeSwap Infinity, chạy trên fork cục bộ bằng `anvil`. Không gửi giao dịch nào lên mạng thật, kể cả testnet.
- **Gas:** lấy cùng một swap có hook trừ không có hook, 10 lần, báo trung vị. Đo riêng nạp, rút, swap trong một tick và mỗi tick cắt thêm. Gas không phụ thuộc máy nên Hoàng đo ở máy mình được.
- **Số thời gian** (`offSec`, `pldMsBlock`): đo trên một máy chung, đề xuất máy Đức (i7-11850H, 32 GB, Python 3.12), 10 lần, trung vị. Hoàng gửi script, Đức chạy và trả log.
- **`simHours`:** Đức tổng hợp. Một phần lưới đã chạy trên máy thuê nên câu "chạy trên laptop" trong bài phải sửa.
- **Dữ liệu vào** cho phần ngoài chuỗi và tỉ lệ tràn vòng lưu lô: log E4 của Hưng.

## 5. Bước tiếp theo

1. Hoàng lấy code mới của `journal`, chạy lệnh thứ nhất ở mục 3 với `--nhanh --out thu.csv` để thử, rồi chạy thật.
2. Trong lúc lưới chạy, Hoàng thêm phần giới hạn số lô vào hook theo ghi chú gửi riêng.
3. Xong nhóm PWR thì gửi file `tomtat_ne_*.csv` cho Đức kiểm trước khi chạy PWR+D và hộp đen.

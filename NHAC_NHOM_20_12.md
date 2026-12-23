# Nhắc nhóm, tối 20/12/2026 (sửa 22/12)

Dành cho người đã nhận `HOP_NHOM_can_chot_21_12.md`. Sau khi gửi file đó, lưới ở mục 2 được chạy lại và phần của Hoàng có thêm lưu ý. Chỗ nào khác nhau thì dùng số ở đây.

## Cả nhóm: bảng ở mục 2 đổi số

Bản cũ có lỗi: khi tường mỏng, nhiều nạn nhân nạp lệch khỏi tick tường nên thiệt hại của họ bị tính bằng 0. Đã sửa và chạy lại đủ 10 seed.

Mức cắt khi kẻ tấn công tự chọn cỡ tường (nạn nhân chạy theo phí, nền f001, 30 kịch bản):

| Biện pháp | Δ | Thiệt hại nạn nhân [95%] | Thiệt hại, bản cũ |
|---|---|---|---|
| PWR+D | 93% | **92%** [89; 95] | 96% |
| warn40 | 84% | **82%** [75; 88] | 90% |
| PWR | 66% | **63%** [52; 72] | 66% |
| cap05 | 64% | **57%** [45; 68] | 59% |
| dyncap | 52% | **44%** [33; 54] | 51% |
| cap50 | 33% | **29%** [18; 41] | 27% |
| delay168 | 17% | **17%** [6; 30] | 15% |

- Thứ hạng không đổi, nên các đề xuất trong file họp giữ nguyên.
- So từng cặp trên cùng kịch bản, PWR hơn cap05 6 điểm [3; 9].
- Nạn nhân toàn tri: PWR và PWR+D cắt 100% thiệt hại, cap05 98%, warn40 72%, dyncap 72%, cap50 42%, delay168 29% (sửa 22/12, bản trước ghi 0%: nạn nhân toàn tri không nhận ra farmer đã nghỉ khi thưởng trả trễ thấp hơn phí).

Bảng đầy đủ: `ket_qua/gd2/doc_F_at.txt`.

## Cả nhóm: đính chính số 8 vụ thật (sửa 23/12)

File họp ghi: ở 4 vụ tường đứng quá 168 giờ, PWR với H = 168 cắt 46% thiệt hại, với H = 336 cắt 97%. Hai số này sai, đừng dùng. Bảng 8 vụ đang được đo lại, lý do ở `NHAC_NHOM_23_12.md`. Bảng 30 kịch bản ở trên không bị ảnh hưởng.

## Hoàng: trước khi chạy E3

**Code cho E3 đã đủ (22/12), chưa chạy lưới.** Bốn chỗ thiếu trước đây nay đã viết:

1. **Hộp đen.** `tim_kiem_tan_cong` có `--khong_gian ngan` (bài: 240 giờ) và `dai` (2.160 giờ), nhận `pwr`, `pwrd`, và tự báo lỗi khi gõ sai tên. Hai không gian này bắt buộc có `--bien_the`. Với `dai`, file kiểm có thêm dòng `tim_ngan30`: cấu hình tốt nhất có thời gian chuẩn bị dưới 30 ngày (khóa `bb*Sub`).
2. **Cờ PWR+D.** Mỗi cờ sống ít nhất 24 giờ (`san_co` = 24; `san_co` = 0 là luật cũ) và giữ tới khi tường rút. Trước đây cờ bật tắt liên tục khi tường tránh được báo động. Số `pwrd` ở bảng chính không đổi (180 lượt, 1 seed).
3. **Bảng 3.** `quet_gd2 --ne` chạy 39 cặp (kiểu né, biện pháp), có H = 24, 72 và `w_min` = 3, có bản tắt nhánh dominance (`pwrd_nodom`). `--co_tuong FILE` lấy cỡ tường kẻ tấn công tự chọn khi chưa có phòng thủ trên seed 0–4, rồi đo từ seed 5.
4. **Chi phí vốn 1%.** Cột mới `chi_phi_c_K`. Chi phí né đầy đủ = `chi_phi_ne` + `chi_phi_c_K`.

Ngoài ra, bốn mục trong file họp làm đổi số của E3:

| Mục | E3 phụ thuộc ở chỗ nào |
|---|---|
| 1. Chi phí vốn | có nhân `he_so_c_V_thich_nghi` hay không |
| 2. Cỡ tường | Δ không phòng thủ, là mẫu số của phần lợi thu lại, lấy ở tường cỡ nào |
| 3. Thời hạn cờ PWR+D | các khóa `*RecD` |
| 4. Nền giao dịch | E3 phải cùng nền với bảng chính |

Với mục 2, đề xuất thêm: né có cấu trúc dùng cỡ tường mà kẻ tấn công chọn khi chưa có phòng thủ (`--co_tuong`), còn hộp đen thì tìm luôn cả cỡ tường.

**Ba điều cần Hoàng quyết trước khi chạy:**

- **Cỡ đệm.** Bài đặt đệm bằng cận của Prop. visible (c) cộng 10%. Cận này chỉ tính tường, chưa tính phần nạn nhân góp vào, nên lệnh nạp của nạn nhân tự bật nhánh dominance. Thử 8 kịch bản (nền thật, 1 seed, nạn nhân chạy theo phí), phần lợi gộp thu lại dưới PWR+D:

  | Cỡ đệm so với bài | Lợi thu lại | Tổng chi phí né / tổng lợi thu lại | Kịch bản còn lãi |
  |---|---|---|---|
  | 1 lần | 6% | 14 lần | 0/8 |
  | 2 lần | 62% | 2,2 lần | 0/8 |
  | 3 lần | 89% | 2,3 lần | 1/8 |

  Đề xuất: báo cả đệm 1 lần và 3 lần (`bac4_rua_dem`, `bac4_rua_dem3`), kèm số đã trừ chi phí. Nếu chỉ báo 6% thì phản biện có thể nói kẻ tấn công trong bài quá yếu. Số nháp hiện trong bài: `padStairRecD` 62, `padStairPays` 78; số thật của `padStairPays` có thể thấp hơn nhiều.
- **Mốc so sánh của hộp đen.** `bbWin*` so với kẻ tấn công kịch bản, đang dùng tường cỡ gốc. Chỉ đổi cỡ tường đã thắng mốc này ở 96% lượt khi không phòng thủ, nên `bbWin*` gần như chỉ đo việc chỉnh cỡ. Đề xuất chạy với `--co_tuong FILE` để mốc cũng dùng cỡ tự chọn (file thêm đuôi `_tuchon`).
- **Nạn nhân toàn tri.** Họ nạp theo V = Q như bài, tức tin rằng farmer luôn giao dịch đủ. Dưới PWR, vị thế của chính họ còn trẻ và hẹp nên làm farmer nghỉ, vì vậy thiệt hại của họ ở các kiểu né bị tính cao. Đề xuất: Bảng 3 dùng nạn nhân chạy theo phí, số của nạn nhân toàn tri để ở supplement và ghi là cận trên.

**Chỗ câu chữ trong bài cần khớp với code:**

- Tường thường đứng 96–120 giờ trước khi rút, nên tự già hơn 24 và 72 giờ. Dưới PWR với H = 24 hoặc 72, kẻ tấn công không cần ủ vẫn giữ gần hết lợi. Bảng 3 cần thêm hàng "không né" cho hai mức này (lưới `--ne` đã có), nếu không hàng "ủ 24 giờ" dễ bị hiểu là nhờ ủ.
- Bậc thang 4 tuần không có đệm chỉ dựng được trung vị 52% cỡ tường đích (đủ cỡ ở 5/30 kịch bản), trong khi mẫu số dùng tường đủ cỡ.
- Hộp đen "240 giờ": lượt nào có ủ thì dài hơn, tối đa 240 cộng số giờ ủ (đến 336). "Number of lots" trong bài ứng với số lát rút (`so_lat_rut`).
- Giá ngoài đứng yên từ lần mint đầu của kẻ tấn công. Với chuẩn bị 30 ngày thì đây là giả định mạnh, nên ghi rõ.

**Lệnh và thời gian** (8 tiến trình, máy 16 nhân, nền thật): `--ne` với 5 seed khoảng 3 giờ. Hộp đen 100 cấu hình, 3 seed huấn luyện, 30 kịch bản, hai biện pháp, một loại nạn nhân: `ngan` khoảng 1,1 giờ, `dai` khoảng 5 giờ. Phải chạy thêm `khong` làm mẫu số.

**Dùng code từ commit ghi ở đầu `NHAC_NHOM_23_12.md` trở đi và bật bản sửa.** Không bật thì các kiểu né dựng tường từng bậc cho thiệt hại gần 0. Các script `quet_gd2`, `quet_rho`, `tim_kiem_tan_cong` có cờ `--c_V_gop --arb_truoc`. Nếu tự viết script thì đặt khóa như sau:

```python
from scenarios.quet_gd2 import danh_sach_viec, dong_ket_qua, ti_so_kich_ban

NEN = "f001"
vu, bp, victim, seed, fs, bang, ex = next(
    v for v in danh_sach_viec("tdsc", seeds=1, bien_the=NEN)
    if v[0]["id"] == "L27_12" and v[1] == "pwr" and v[2] == "adaptive" and v[6]["cot"]["ke_tan_cong"] == 1)
h = ti_so_kich_ban(vu, NEN, {**ex["cfg"], "arb_truoc_nn": True})
cfg = {**ex["cfg"], "arb_truoc_nn": True, "he_so_c_V_thich_nghi": h, "_ne": {"kieu": "rong", "w": 10}}
r = dong_ket_qua(vu, bp, victim, seed, fs, bang, NEN, cfg, {"ne": "rong10"})
print(r["dc_excess"] + r["dc_farm_pnl"], r["chi_phi_ne"], r["victim_loss_full"])
```

Với nạn nhân toàn tri thì `h = 1.0`. Các kiểu né nằm ở đầu file `agents/evasion.py`.

**Hai chỗ dễ nhầm:**
- `tim_kiem_tan_cong` với không gian cũ (`cu`, mặc định) mà quên `--bien_the` thì vẫn chạy, nhưng ở mức phí 0,25% thay vì 0,01%.
- Hộp đen tìm theo lợi gộp như bài. Muốn tìm theo lợi đã trừ chi phí né thì thêm `--tru_chi_phi` (file riêng, đuôi `_rong`).

**Kết quả chạy thử** (thay bảng ngày 20/12). 6 kịch bản, nền f001, 1 seed, nạn nhân chạy theo phí. Đủ lưới mới kết luận được:

| Kiểu né | PWR dùng để đo | Phần lợi giữ lại, chưa trừ chi phí né | Đã trừ tiền giữ tường |
|---|---|---|---|
| Tường 10 tick | H = 168, `w_min` = 10 | 100% | 100% (chưa trừ `c_K`) |
| Tường 3 tick | H = 168, `w_min` = 10 | 0% | 0% |
| Tường 3 tick | H = 168, `w_min` = 3 | 100% | 100% (chưa trừ `c_K`) |
| Ủ tường 72 giờ | H = 168, `w_min` = 10 | 95% | 43% |
| Ủ tường 168 giờ | H = 168, `w_min` = 10 | 142% | 21% |

Bảng cũ ghi tường ủ giữ lại 87–96% sau khi trừ chi phí. Số đó lấy trên 3 kịch bản, không lặp lại được ở 6 kịch bản này.

## Hưng

Các bể đối chứng để đo báo động nhầm chỉ cần kéo log Mint và Burn, cộng giá tại block Mint, không cần kéo Swap. Bộ phát hiện chỉ đánh giá lúc có lệnh Mint.

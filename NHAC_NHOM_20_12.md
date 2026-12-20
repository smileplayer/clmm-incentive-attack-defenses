# Nhắc nhóm, tối 20/12/2026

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
- Nạn nhân toàn tri: PWR và PWR+D cắt 100% thiệt hại, cap05 98%, warn40 72%, dyncap 72%, cap50 42%, delay168 0%.

Bảng đầy đủ: `ket_qua/gd2/doc_F_at.txt`.

## Hoàng: trước khi chạy E3

**Đợi họp xong rồi mới chạy lưới dài.** Bốn mục trong file họp làm đổi số của E3:

| Mục | E3 phụ thuộc ở chỗ nào |
|---|---|
| 1. Chi phí vốn | có nhân `he_so_c_V_thich_nghi` hay không |
| 2. Cỡ tường | Δ không phòng thủ, là mẫu số của phần lợi thu lại, lấy ở tường cỡ nào |
| 3. Thời hạn cờ PWR+D | các khóa `*RecD` |
| 4. Nền giao dịch | E3 phải cùng nền với bảng chính |

Với mục 2, đề xuất thêm: né có cấu trúc dùng cỡ tường mà kẻ tấn công chọn khi chưa có phòng thủ, còn hộp đen thì tìm luôn cả cỡ tường. Cách này chưa chạy thử.

**Dùng code từ commit `236fb4e` trở đi và bật bản sửa.** Không bật thì các kiểu né dựng tường từng bậc cho thiệt hại gần 0. Các script `quet_gd2`, `quet_rho`, `tim_kiem_tan_cong` có cờ `--c_V_gop --arb_truoc`. Nếu tự viết script thì đặt khóa như sau:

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
- `tim_kiem_tan_cong` chọn nền bằng biến môi trường, ví dụ `MP_BIEN_THE=f001`, không có cờ `--bien_the`. Quên đặt thì script vẫn chạy, nhưng ở mức phí 0,25% thay vì 0,01%.
- Bản bỏ nhánh dominance (`*NoDom`): đặt `D = math.inf` trong cấu hình `pwrd`.

**Kết quả chạy thử.** Mọi kiểu né ở bước 1 và 2 của E3 chạy không lỗi (1 seed, 3 kịch bản trên nền f001, 1 kịch bản trên nền thật). Vài số có vẻ khác số tạm trong bài, đủ lưới mới kết luận được:

| Kiểu né, dưới PWR | Phần lợi giữ lại khi chạy thử (nền f001) | Số tạm trong bài |
|---|---|---|
| Tường 10 tick | 100–103% | 49% |
| Để tường sẵn 72 hoặc 168 giờ | 87–96% | 82% và 77% |
| Tường 3 tick | 0% | 58% |

Phần lợi đã trừ chi phí giữ tường. Trên nền thật (1 kịch bản), tường để sẵn 72 hoặc 168 giờ giữ lại ít hơn, 65–67%. Với PWR+D, cả ba kiểu này không giữ lại được lợi.

## Hưng

Không có gì đổi so với file họp.

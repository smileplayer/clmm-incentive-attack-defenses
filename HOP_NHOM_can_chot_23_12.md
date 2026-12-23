# Những việc cần nhóm chốt, bản 23/12/2026

Đức soạn sau khi chạy lại mô phỏng với tác nhân và số đo sát 8 vụ thật hơn. File này chỉ có việc mới; các mục của bản 21/12 không nhắc lại. Cột "Đề xuất" là ý của Đức, chưa chốt. Số đầy đủ ở `NHAC_NHOM_23_12.md` trên nhánh `journal`.

| # | Cần chốt | Đề xuất | Ai bị ảnh hưởng |
|---|---|---|---|
| 1 | Câu "PWR hơn cap05" trong bài | Bỏ. Viết PWR một mình không hơn cap05, kết luận chính đặt ở PWR+D kèm điều kiện | Cả nhóm |
| 2 | Lưới tác nhân sát thật đặt ở đâu | Giữ bảng 30 kịch bản hiện có, thêm lưới này thành bảng thứ hai | Đức |
| 3 | Thêm hàng "tắt hẳn thưởng" vào bảng | Thêm | Đức, Hoàng |
| 4 | Luật bật cờ của PWR+D | Chưa chốt, chờ số báo động nhầm của Hưng (chờ 1 giờ không đủ) | Hưng, cả nhóm |
| 5 | Độ rộng w tính theo tick hay theo tick spacing | Theo tick spacing | Hưng (đang làm HU3) |
| 6 | Bảng 8 vụ thật (E7) gộp thế nào | 8 vụ, mỗi vụ một phiếu, không cộng theo USD | Đức |
| 7 | Câu "tường hút nạn nhân" | Giữ, thêm điều kiện | Cả nhóm |

**Gấp nhất là mục 5** (Hưng cần cho HU3, hạn 30/12) và **mục 1** (đổi kết luận của bài).

## 1. Câu "PWR hơn cap05"

Mức cắt Δ (phần lợi kẻ tấn công có thêm), nạn nhân chạy theo phí:

| | PWR+D | tắt hẳn thưởng | cap05 | PWR |
|---|---|---|---|---|
| Lưới tác nhân sát thật, 30 kịch bản | 87% | 65% | 63% | 46% |
| 8 vụ thật, trung bình mỗi vụ một phiếu | 100% | 93% | 92% | 64% |

Bảng đang có trong bài cho PWR hơn cap05 6 điểm. Ở lưới mới PWR kém 17 điểm, khoảng 95% là [−41; 0]. PWR đứng sau cap05 ở cả bốn lưới độ nhạy. Lý do: tường thật có khi đứng rất lâu, ở vụ 4 và 22 có 55% và 83% tường đã già hơn 168 giờ lúc rút, nên farmer vẫn được trả thưởng.

PWR+D dẫn đầu ở mọi lưới, nhưng dựa vào việc nạn nhân nghe cảnh báo. Với hệ số cảnh báo 1,5 thay vì 4 thì PWR+D còn 64%, ngang mức tắt hẳn thưởng. Ở 8 vụ thật, cờ bật 53–100% số giờ dù đã bỏ tường ra, nên câu về PWR+D còn phải chờ số báo động nhầm của Hưng (E4, E5).

## 2. Lưới tác nhân sát thật

Lưới mới có nạn nhân nhiều ví, tường vào ra như thật, bot tạo lập thị trường và độ trễ xả. Đề xuất đặt cạnh bảng hiện có và chỉ viết kết luận nào đúng ở cả hai bảng. Cách khác là thay hẳn bảng chính, khi đó E3 của Hoàng phải chạy lại trên nền mới.

## 3. Hàng "tắt hẳn thưởng"

Bỏ hẳn chương trình thưởng cắt 65% ở lưới sát thật. Trong 7 biện pháp chỉ có PWR+D và warn40 hơn mốc này. Không có hàng này thì người đọc không biết cắt 63% là nhiều hay ít.

## 4. Luật bật cờ của PWR+D

Trong mô phỏng có bot tạo lập thị trường, luật gốc báo động gần như liên tục vì bot nạp lại mỗi giờ nên lot luôn mới. Chỉ xét lot đứng từ 1 giờ trở lên thì hết báo nhầm do bot, mức cắt không đổi (87% ở cả hai bản).

**Nhưng ở bể thật thì chờ 1 giờ gần như không giúp.** Phần trăm số giờ cờ bật trong lúc tường đứng ở 8 vụ, sau khi đã bỏ tường và mọi vị thế một tick ra:

| Vụ | Luật gốc | Chờ 1 giờ | Chờ 6 giờ | Chờ 24 giờ |
|---|---|---|---|---|
| 4 | 53 | 39 | 38 | 32 |
| 7 | 100 | 99 | 98 | 92 |
| 8 | 96 | 94 | 77 | 65 |
| 16 | 100 | 95 | 91 | 62 |
| 20 | 63 | 44 | 19 | 0 |
| 21 | 94 | 94 | 92 | 62 |
| 22 | 100 | 100 | 99 | 96 |
| 23 | 100 | 100 | 100 | 88 |

Lý do: luật so thanh khoản trẻ với phần già hơn 168 giờ, mà các bể này gần như không có phần già, nên "gấp 3 lần" gần như lúc nào cũng đúng.

Đề xuất: chưa chốt luật nào. Chờ Hưng đo báo động nhầm ở pool không có vụ. Nếu ở đó cờ cũng bật phần lớn thời gian thì phải sửa nhánh tuổi của PLD, và câu "PWR+D cắt 87–100%" chỉ được viết kèm điều kiện mọi nạn nhân nghe một cảnh báo gần như luôn bật.

## 5. Độ rộng w

Bài định nghĩa vị thế hẹp là hẹp hơn w_min = 10 tick. Ở pool phí 0,05%, 0,25% và 1%, vị thế hẹp nhất có thể đã rộng 10, 50 và 200 tick, nên PWR không bao giờ trừ thưởng. Việc này chạm 28 trong 158 pool, và 3 trong 10 pool đối chứng (P3, P4, P5). Phần khối lượng trẻ-hẹp ở đó sẽ bằng 0 chỉ vì cách đo.

Đề xuất: w = (tick trên − tick dưới) / tick spacing. Mô phỏng và 18 pool có vụ đều có spacing 1 nên số không đổi. Bài phải sửa định nghĩa ở phần thiết kế PWR.

## 6. Bảng 8 vụ thật

- **Số vụ:** bài ghi 13 vụ có thiệt hại. Chỉ 8 vụ mô phỏng được; các vụ còn lại không còn tường lúc giá rời tick, hoặc không còn ai kẹt.
- **Cách gộp:** cộng theo USD thì vài vụ lớn quyết định cả con số. Đề xuất lấy trung bình mỗi vụ một phiếu và in kèm bảng từng vụ. Khi đó khóa `histCutLossUSD` trong bài phải bỏ hoặc đổi nghĩa.

## 7. Câu "tường hút nạn nhân"

Khi các nạn nhân cạnh tranh nhau, hoặc bể đã có bot dày bằng tường, tường bằng 1% cỡ gốc vẫn cho kẻ tấn công 97–100% Δ. Ở lưới chính con số này là 57%. Đề xuất thêm điều kiện: tường quan trọng khi bể còn mỏng và nạn nhân ít cạnh tranh, còn không thì riêng phần thưởng đã đủ kéo LP vào.

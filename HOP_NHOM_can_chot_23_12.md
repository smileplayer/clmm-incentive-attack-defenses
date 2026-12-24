# Những việc cần nhóm chốt, bản 24/12/2026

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
| 8 | Trần thưởng của PWR tính trên khối lượng nào | Sửa câu trong bài: tính trên khối lượng giao dịch | Cả nhóm |
| 9 | Farmer trả phí một lượt hay hai lượt | Hai lượt, đúng với ví cày thật | Đức, Hoàng |
| 10 | Cảnh báo chỉ cho LP sắp nạp hay cả LP đã nạp | Cả hai, sửa câu trong bài | Cả nhóm |

**Gấp nhất là mục 5** (Hưng cần cho HU3, hạn 30/12) và **mục 1** (đổi kết luận của bài).

## 1. Câu "PWR hơn cap05"

Mức cắt Δ (phần lợi kẻ tấn công có thêm), nạn nhân chạy theo phí:

| | PWR+D | tắt hẳn thưởng | cap05 | PWR |
|---|---|---|---|---|
| Lưới tác nhân sát thật, 30 kịch bản | 86% | 66% | 64% | 43% |
| 8 vụ thật, trung bình mỗi vụ một phiếu | 99% | 93% | 92% | 55% |
| Bảng của bài, chạy lại theo mục 9 | 89% | 60% | 58% | 59% |

Bảng đang có trong bài cho PWR hơn cap05 2 điểm về Δ và 6 điểm về thiệt hại nạn nhân. Chạy lại theo mục 9 thì PWR chỉ còn hơn 1 điểm về Δ [0,2; 2,0] và 5 điểm về thiệt hại, và cả hai chỉ ngang mức tắt hẳn thưởng. Ở lưới mới PWR kém 21 điểm, khoảng 95% là [−47; 0]. Mức kém dựa nhiều vào vụ 22: bỏ vụ này còn 9 điểm. PWR cũng đứng sau cap05 ở cả bốn lưới độ nhạy, kém 14–28 điểm. Với cách tính đề xuất ở mục 9, PWR còn kém 12 điểm [−38; 2], và bỏ vụ 22 thì hai biện pháp ngang nhau (cùng 55%). Vì vậy câu nên viết là "không hơn", chưa đủ để viết "kém". Lý do: tường thật có khi đứng rất lâu, ở vụ 4 và 22 có 55% và 83% tường đã già hơn 168 giờ lúc rút, nên farmer vẫn được trả thưởng.

PWR+D dẫn đầu ở mọi lưới, nhưng dựa vào việc nạn nhân nghe cảnh báo. Với hệ số cảnh báo 1,5 thay vì 4 thì PWR+D còn 61%, dưới mức tắt hẳn thưởng; theo mục 9 là 64%, ngang mức tắt thưởng (60%, khoảng 95% của phần chênh là [−17; 15]). Ở 8 vụ thật, cờ bật 53–100% số giờ dù đã bỏ tường ra, nên câu về PWR+D còn phải chờ số báo động nhầm của Hưng (E4, E5).

## 2. Lưới tác nhân sát thật

Lưới mới có nạn nhân nhiều ví, tường vào ra như thật, bot tạo lập thị trường và độ trễ xả. Đề xuất đặt cạnh bảng hiện có và chỉ viết kết luận nào đúng ở cả hai bảng. Đến giờ có hai kết luận như vậy: PWR+D hơn hẳn mức tắt thưởng nếu nạn nhân nghe cảnh báo với hệ số 4 (30 điểm ở bảng của bài, 28 điểm ở lưới mới, đều theo mục 9), và PWR hay cap05 không hơn được mức tắt thưởng về Δ. Cách khác là thay hẳn bảng chính, khi đó E3 của Hoàng phải chạy lại trên nền mới.

## 3. Hàng "tắt hẳn thưởng"

Bỏ hẳn chương trình thưởng cắt 66% ở lưới sát thật. Trong 7 biện pháp chỉ có PWR+D hơn rõ mốc này (+20 điểm [7; 30]); warn40 hơn 6 điểm nhưng khoảng 95% chứa 0. Theo cách tính ở mục 9 thì warn40 cũng hơn rõ: 15 điểm [8; 21] ở lưới sát thật, 22 điểm [18; 26] ở bảng của bài. Tức là chỉ các biện pháp cảnh báo nạn nhân vượt được mức bỏ thưởng; các biện pháp chỉ giảm thưởng thì không. Không có hàng này thì người đọc không biết cắt 64% là nhiều hay ít.

## 4. Luật bật cờ của PWR+D

Trong mô phỏng có bot tạo lập thị trường, luật gốc báo động gần như liên tục vì bot nạp lại mỗi giờ nên lot luôn mới. Chỉ xét lot đứng từ 1 giờ trở lên thì hết báo nhầm do bot, mức cắt không đổi (86% ở cả hai bản).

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

Bảng trên chỉ tính nhánh tuổi. Luật trong bài còn nhánh q (thanh khoản mới gấp 100 lần trung vị thanh khoản già quanh đó) và xét mọi lệnh nạp dù nhỏ. Tính đủ thì cờ bật 99–100% số giờ ở cả 8 vụ khi đã bỏ tường, nên sửa riêng nhánh tuổi là không đủ. Đức đã thử hai cách thay (so với trung vị 168 giờ của thanh khoản ở tick đang có giá), chưa cách nào tách được tường mà không trễ khoảng 30 giờ.

Đề xuất: chưa chốt luật nào. Chờ Hưng đo báo động nhầm ở pool không có vụ. Nếu ở đó cờ cũng bật phần lớn thời gian thì phải sửa nhánh tuổi của PLD, và câu "PWR+D cắt 86–99%" chỉ được viết kèm điều kiện mọi nạn nhân nghe một cảnh báo gần như luôn bật.

## 5. Độ rộng w

Bài định nghĩa vị thế hẹp là hẹp hơn w_min = 10 tick. Ở pool phí 0,05%, 0,25% và 1%, vị thế hẹp nhất có thể đã rộng 10, 50 và 200 tick, nên PWR không bao giờ trừ thưởng. Việc này chạm 28 trong 158 pool, và 3 trong 10 pool đối chứng (P3, P4, P5). Phần khối lượng trẻ-hẹp ở đó sẽ bằng 0 chỉ vì cách đo.

Đề xuất: w = (tick trên − tick dưới) / tick spacing. Mô phỏng và 18 pool có vụ đều có spacing 1 nên số không đổi. Bài phải sửa định nghĩa ở phần thiết kế PWR.

## 6. Bảng 8 vụ thật

- **Số vụ:** bài ghi 13 vụ có thiệt hại. Chỉ 8 vụ mô phỏng được; các vụ còn lại không còn tường lúc giá rời tick, hoặc không còn ai kẹt.
- **Cách gộp:** cộng theo USD thì vài vụ lớn quyết định cả con số. Đề xuất lấy trung bình mỗi vụ một phiếu và in kèm bảng từng vụ. Khi đó khóa `histCutLossUSD` trong bài phải bỏ hoặc đổi nghĩa.

## 7. Câu "tường hút nạn nhân"

Khi các nạn nhân cạnh tranh nhau, hoặc bể đã có bot dày bằng tường, tường bằng 1% cỡ gốc vẫn cho kẻ tấn công 96–100% Δ. Ở lưới chính con số này là 56%. Đề xuất thêm điều kiện: tường quan trọng khi bể còn mỏng và nạn nhân ít cạnh tranh, còn không thì riêng phần thưởng đã đủ kéo LP vào.

## 8. Trần thưởng của PWR

Bài viết trần Q áp lên phần khối lượng **được ghi thưởng**, sau khi PWR đã trừ. Code áp trần lên khối lượng **giao dịch**. Ví dụ Q = 100 và một nửa khối lượng do thanh khoản mới, hẹp khớp:

- Theo code, farmer giao dịch tối đa 100 và được ghi 50.
- Theo bài, farmer giao dịch 200 để được ghi đủ 100. PWR lúc này làm khối lượng giả tăng gấp đôi.

Thử trên 27 kịch bản (1 seed), PWR cắt 53% Δ theo code và 37% theo bài; PWR+D không đổi (88%). Định lý 3(c) nói farmer không giao dịch nhiều hơn khi có PWR: đúng với code, sai ở 9/135 ô nếu theo bài.

Đề xuất: sửa một câu trong phần thiết kế PWR thành trần tính trên khối lượng giao dịch. Định lý, chứng minh và số đã chạy giữ nguyên.

## 9. Phí của farmer

Mô phỏng cho farmer trả phí ở lượt mua. Ví cày thật mua rồi bán lại, và đo trên chuỗi thì tốn khoảng 0,02% mỗi vòng, đúng hai lần phí của pool 0,01%.

Lựa chọn này đổi hẳn trả trễ và PWR; cap05, tắt thưởng, warn40 và PWR+D lệch không quá 1 điểm:

| Mức cắt Δ | Một lượt, thưởng 4 lần phí | Hai lượt, thưởng 4 lần phí | Hai lượt, thưởng 5 lần phí | Như cột trước, thêm sửa giờ xả (đề xuất) |
|---|---|---|---|---|
| Trả trễ 168 giờ, 8 vụ thật | 0% | 93% | 37% | 42% |
| PWR, 8 vụ thật | 55% | 82% | 70% | 70% |
| Trả trễ 168 giờ, lưới 30 kịch bản | 18% (thưởng 2, 4, 8 lần) | chưa chạy | 18% | 16% |
| PWR, lưới 30 kịch bản | 43% (thưởng 2, 4, 8 lần) | chưa chạy | 50% | 46% |
| Trả trễ 168 giờ, bảng của bài | 18% (thưởng 2, 4, 8 lần) | chưa chạy | chưa chạy | 28% |
| PWR, bảng của bài | 69% (thưởng 2, 4, 8 lần) | chưa chạy | chưa chạy | 59% |

Lý do là tỉ số thưởng trên chi phí. Trả trễ chỉ làm farmer bỏ cuộc khi tỉ số dưới khoảng 2,3. Hai lượt với thưởng 4 lần phí cho tỉ số 2, với 5 lần cho 2,5, tức nằm ngay hai bên ngưỡng. Số ước từ dữ liệu thật là khoảng 5 lần phí, nhưng chỉ chắc được tỉ số nằm trong khoảng 1–4. Vì vậy con số nào của trả trễ cũng chưa đáng tin. PWR đổi ít hơn. Ở 8 vụ và ở lưới sát thật, PWR dưới cap05 ở mọi cột (cap05 cắt 92% và 58–64%); ở bảng của bài thì hai biện pháp chênh nhau 1–3 điểm.

Đề xuất:

- Lấy hai lượt, thưởng 5 lần phí làm bản chính; in bản một lượt làm độ nhạy.
- Bật luôn khóa kéo giá về giá ngoài trước lệnh xả (`gia_ngoai_luc_xa`). Đây là sửa lỗi, không phải lựa chọn: thiếu nó thì mức cắt lợi tấn công của cap05, tắt thưởng và PWR bị tính cao 5–7 điểm ở lưới sát thật, và của PWR, cap05 cao 9–10 điểm ở bảng của bài.
- Không xếp hạng trả trễ. Viết là tác dụng giảm dần theo tỉ số thưởng trên chi phí của farmer: ở bảng của bài, tỉ số 1,25 / 2,5 / 5 cho mức cắt 55% / 33% / 0%.

Nếu chốt vậy thì số trong bảng của bài phải thay (đã chạy sẵn 4 seed, bảng ở `NHAC_NHOM_23_12.md`; bản cuối nên chạy đủ 10 seed và thêm cỡ tường 0,01; 0,025) và E3 chạy trên nền mới, nên cần quyết trước khi Hoàng chạy E3. Lệnh cũ chỉ cần thêm `--farmer_hai_chieu --gia_ngoai_luc_xa --bien_the f001_sau045_that_s5`, file ra tự có tên riêng nên không đè số cũ. Biến thể này giữ nguyên nền của bảng trong bài, chỉ nhân mọi mức thưởng với 5/4 (2, 4, 8 lần phí thành 2,5, 5, 10 lần). **Bản file sáng 24/12 ghi `f001_s5` là sai**: biến thể đó bỏ mất phần nền theo độ sâu. Đã chạy thử cả 39 cặp cách né và biện pháp của E3, không cặp nào báo lỗi. Lưới tác nhân sát thật và 8 vụ thật đã có sẵn bản theo đúng đề xuất này.

## 10. Cảnh báo cho ai

Bài viết cảnh báo hiện cho LP **sắp nạp** vào tick bị gắn cờ. Trong code, LP **đã nạp** cũng thấy cờ và rút bớt. Cho LP cũ đứng yên thì PWR+D giảm từ 85% xuống 83% (10 kịch bản), nên khác biệt nhỏ.

Đề xuất: giữ code, sửa câu trong bài thành cảnh báo cho mọi LP có vị thế ở tick đó. Sửa luôn câu "shown for one day" ở phần đánh giá, vì trong code cờ giữ tới khi lô bị gắn cờ rút.

## Ghi vào phần hạn chế, không cần họp

- Δ và thiệt hại nạn nhân gần như là một phép đo (tương quan 0,98), nên không viết hai cột này như hai bằng chứng độc lập.
- Ở 6 trong 8 vụ, phần lớn bức tường thuộc về ví không nằm trong danh sách kẻ tấn công của Lu et al. Mô phỏng gộp cả tường cho một kẻ tấn công.
- Ở vụ 4, 7, 20, 21, 23, cap50, cap05 và tắt thưởng đều ra 100%, vì giảm nửa thưởng là nạn nhân đã không nạp. Năm vụ này không phân biệt được các mức trần.
- Giá sàn c_A = 0,5 dùng chung cho 30 kịch bản. Gán theo từng vụ thì mức cắt trong một vụ đổi không quá 3 điểm.

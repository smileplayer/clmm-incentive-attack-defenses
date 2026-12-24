# Những việc cần nhóm chốt, bản 25/12/2026: đã chốt tạm

Mọi mục dưới đây đã có quyết định tạm sau hai vòng soát (một lượt đọc như người phản biện, một lượt đối chiếu với dữ liệu thật, một lượt tính tiến độ). **Mục 3, 4, 5, 9 chạm phần việc của Hoàng và Hưng, nên chờ hai bạn xác nhận.** Các mục còn lại là câu chữ trong bài: ai không đồng ý thì nói trước khi Đức sửa file .tex. Chưa câu nào trong bài bị sửa. Số đầy đủ ở `NHAC_NHOM_23_12.md` trên nhánh `journal`.

| # | Việc | Chốt tạm | Chờ ai |
|---|---|---|---|
| 1 | Câu "PWR hơn cap05" | Bỏ. Viết: PWR một mình ngang mức bỏ hẳn thưởng | Cả nhóm |
| 2 | Lưới tác nhân sát thật | Thành bảng thứ hai, chỉ viết kết luận đúng ở cả hai bảng | Không |
| 3 | Mốc so sánh | Thêm hai hàng: "tắt thưởng" và "tắt thưởng + cảnh báo" | **Hoàng** |
| 4 | Luật bật cờ của PWR+D | Giữ luật gốc, khóa m = 3, D = 100, d = 30%; ghi trước ngưỡng đánh giá báo nhầm | **Hưng** |
| 5 | Độ rộng w | Tính theo tick spacing, ngưỡng 10, báo riêng từng mức phí | **Hưng** |
| 6 | Bảng 8 vụ thật (E7) | Mỗi vụ một phiếu, thêm cột tỉ trọng USD của Lu et al. | Không |
| 7 | Câu "tường hút nạn nhân" | Viết lại: thưởng kéo farmer, phí của farmer kéo LP, tường khuếch đại khi bể mỏng | Cả nhóm |
| 8 | Trần thưởng của PWR | Tính trên khối lượng giao dịch; code đã sửa, còn một câu trong bài | Cả nhóm |
| 9 | Phí của farmer | Hai lượt, thưởng 5 lần phí, kéo giá về giá ngoài trước lệnh xả | **Hoàng** |
| 10 | Cảnh báo cho ai | Mọi LP có vị thế ở tick bị gắn cờ, ít nhất 24 giờ và tới khi lô đó rút | Cả nhóm |
| 11 | Hệ số cảnh báo 4 | In cạnh hệ số 1,5 ở bảng chính và trong tóm tắt | Cả nhóm |
| 12 | Mệnh đề về cờ (`prop:visible`) | Ghi rõ điều kiện k ≥ 1 − 1/D và khoảng hở còn lại | Cả nhóm |
| 13 | Số phần trăm phụ thuộc Lemma 4 (mới 25/12) | Thêm cột ε = 1 vào bảng thứ hai; kết luận viết theo thứ hạng | Cả nhóm |
| 14 | Câu "PWR gần như không mất khối lượng ở bể thường" (mới 25/12) | Đổi thước đo, viết kèm điều kiện, chờ số E4 | **Hưng**, cả nhóm |

**Cần trả lời sớm nhất:** mục 9 (Hoàng, trước khi chạy E3) và mục 5 (Hưng, trước HU4). Mục 14 chờ khóa `ynCtrlWeekTen` của Hưng ở E4. Hưng đã lưu cả hai cách đo w ở HU3 nên không phải tải lại gì.

## 1. Câu "PWR hơn cap05"

Mức cắt Δ (phần lợi kẻ tấn công có thêm), nạn nhân chạy theo phí, theo cách tính ở mục 9:

| | PWR+D | tắt thưởng + cảnh báo | warn40 | tắt thưởng | cap05 | PWR |
|---|---|---|---|---|---|---|
| Bảng của bài, 30 kịch bản | 90% | 90% | 82% | 60% | 58% | 60% |
| Lưới tác nhân sát thật, 30 kịch bản | 88% | 91% | 76% | 60% | 58% | 46% |

Cảnh báo ở bảng này có hệ số 4 (LP coi chi phí vốn cao gấp 4 lần).

- **PWR một mình không hơn việc bỏ hẳn thưởng.** Ở bảng của bài hai cách ngang nhau. So với cap05, PWR hơn 1,5 điểm về Δ [0,9; 2,0] ở bảng của bài và kém 12 điểm [−38; 2] ở lưới sát thật. Câu nên viết là "không hơn", chưa đủ để viết "kém".
- **Mức thưởng càng cao thì PWR càng yếu** (mới 25/12, lưới sát thật, 4 seed). Thưởng bằng 3, 5, 8 lần phí thì PWR cắt 53, 46, 36%, còn cap05 đứng yên ở 58%. Ở mức 8 PWR kém cap05 22 điểm [−48; −1], khoảng tin cậy chỉ vừa đủ không chứa 0.
- **Câu "không hơn" đứng vững khi đổi từng giả định về tác nhân** (mới 25/12: giao dịch nền ×0,3, bot dày, nạn nhân cạnh tranh, tường dựng sớm). Riêng tường dựng sớm, PWR chỉ còn 30%, kém cap05 27 điểm [−53; −3], vì tường đứng đủ lâu thì được trả thưởng như LP bình thường. Bốn lưới còn lại (kể cả lưới gốc), bỏ vụ 22 thì PWR ngang cap05.
- **PWR+D cũng không cắt nhiều hơn "tắt thưởng + cảnh báo".** Phần chênh là −0,1 điểm [−0,2; 0,0] ở bảng của bài và −3,4 điểm [−10,2; 0,0] ở lưới sát thật. Vậy lợi thế của PWR+D, nếu có, là vẫn trả thưởng cho khối lượng do thanh khoản già hoặc rộng khớp. Bài không được viết là PWR+D bảo vệ tốt hơn.
- **Phần thưởng giữ lại được bao nhiêu thì chưa biết**, phải chờ E4 của Hưng (`rewLostBenign`). Điều kiện đã có sẵn trong `claims.yaml` là mất dưới 20%. Nếu E4 cho thấy PWR giữ lại phần lớn thưởng của farmer bình thường và cờ gần như luôn bật, thì PWR+D thực chất là "bỏ thưởng + cảnh báo". Khi đó kết luận chính đổi thành: chỉ biện pháp làm nạn nhân thấy chi phí cao hơn mới vượt được mức bỏ thưởng.

## 2. Lưới tác nhân sát thật

Lưới mới có nạn nhân nhiều ví, tường vào ra như thật, bot tạo lập thị trường và độ trễ xả. Giữ bảng 30 kịch bản làm bảng chính và đặt lưới này thành bảng thứ hai. Hai kết luận đúng ở cả hai bảng:

- Với hệ số cảnh báo 4, mọi biện pháp có cảnh báo hơn rõ mức tắt thưởng. **Điều kiện (mới 25/12):** bể phải có đủ giao dịch không vì thưởng. Khi lượng này còn 0,3 lần, tắt thưởng đã cắt 84%, warn40 kém nó 8 điểm [−13; −4] và PWR+D chỉ hơn 8 điểm [−3; 15].
- Biện pháp chỉ giảm thưởng (PWR, cap05, cap50, trần động) không hơn được mức tắt thưởng.

Thay hẳn bảng chính thì E3 phải ghép đường tường thật với các kiểu né, việc này chưa làm được trước hạn.

## 3. Hai hàng mốc

`tat_thuong` (bỏ hẳn thưởng) cho biết cắt 60% là nhiều hay ít. `tat_w40` (bỏ thưởng và luôn cảnh báo với hệ số 4) là mốc đúng cho PWR+D, vì PWR+D cũng gồm hai phần đó. Đức đã chạy cả hai cho bảng của bài và lưới sát thật. **Hoàng** chỉ cần thêm `tat_thuong` vào Bảng 3 của E3; `tat_w40` không cần chạy với các kiểu né, vì không còn thưởng thì kẻ tấn công không có gì để né.

## 4. Luật bật cờ của PWR+D

**Trong mô phỏng cờ bật cả khi không có kẻ tấn công.** Chạy lại 30 kịch bản của bài mà bỏ kẻ tấn công ra: LP bình thường đầu tiên nạp vào tick đã làm cờ bật ở cả 30/30 (1 seed). Lý do là nền trong tick rất mỏng, nên một LP nạp vào đã chiếm 95–99% tick, vượt xa mức gấp 3 lần. Vì vậy số của PWR+D trong bảng đo tác dụng của "PWR + một cảnh báo gần như luôn bật", không đo khả năng nhận ra tường. Điều này cũng giải thích vì sao PWR+D ngang với "tắt thưởng + cảnh báo" ở mục 1.

Ở bể thật cũng vậy. Bỏ tường và mọi vị thế một tick ra khỏi dữ liệu của 8 vụ, cờ vẫn bật 99–100% số giờ. Chỉ xét lô đứng từ 1, 6 hay 24 giờ trở lên cũng không cứu được:

| Vụ (chỉ nhánh tuổi) | Luật gốc | Chờ 1 giờ | Chờ 6 giờ | Chờ 24 giờ |
|---|---|---|---|---|
| 4 | 53 | 39 | 38 | 32 |
| 7 | 100 | 99 | 98 | 92 |
| 8 | 96 | 94 | 77 | 65 |
| 16 | 100 | 95 | 91 | 62 |
| 20 | 63 | 44 | 19 | 0 |
| 21 | 94 | 94 | 92 | 62 |
| 22 | 100 | 100 | 99 | 96 |
| 23 | 100 | 100 | 100 | 88 |

Chốt tạm ba điều:

- **Không đổi luật lúc này.** Hai luật thay thế Đức đã thử đều trễ khoảng 30 giờ mới tách được tường.
- **Khóa m = 3, D = 100, d = 30% từ bây giờ.** `experiment_guide.md` (E5, bước 5) đang dặn Hưng chọn ba số này trên dữ liệu tháng 1–6, tức sau khi E3 đã chạy xong bằng D = 100. Nếu chọn lại thì mọi lượt PWR+D phải chạy lại. E5 vẫn báo kết quả tháng 7–10, còn các giá trị khác của m, D, d thì ghi ở phần độ nhạy.
- **Ghi ngưỡng đánh giá trước khi thấy số của Hưng.** Đo phần trăm số giờ mà tick đang có giá bị gắn cờ, ở các pool không có vụ, lấy trung vị theo pool kèm khoảng 95% lấy mẫu lại theo pool:

| Kết quả | Bài gọi PLD là gì |
|---|---|
| Cận trên của khoảng 95% không quá 10% | bộ phát hiện |
| Trung vị trên 50% | cảnh báo thường trực, coi như warn40 |
| Ở giữa | thông báo rủi ro, in con số ngay cạnh kết luận |

Hai mốc 10% và 50% do Đức đặt, không có nguồn. Để hình dung: tường của cả 29 vụ đứng tổng cộng khoảng 4.200 giờ. Theo dõi 100 pool từ tháng 1 đến tháng 10 là khoảng 730.000 giờ, nên cờ nhầm 10% số giờ đã nhiều gấp hơn mười lần số giờ có tường. Dù kết quả ra sao, bài không được viết PLD phân biệt được tường với LP bình thường trong mô phỏng hay ở 8 pool có vụ.

**Hưng:** nhánh tuổi và nhánh q chỉ cần Mint/Burn đã tải, nên nhờ bạn đo trước 2–3 pool đối chứng khi xong HU3. Hai nhánh này cho cận dưới; nếu đã trên 50% thì nhóm biết sớm.

## 5. Độ rộng w

Bài định nghĩa vị thế hẹp là hẹp hơn 10 tick. Ở pool phí 0,05%, 0,25% và 1%, vị thế hẹp nhất có thể đã rộng 10, 50 và 200 tick, nên PWR không bao giờ trừ thưởng. Việc này chạm 28 trong 158 pool và 3 trong 10 pool đối chứng (P3, P4, P5).

Chốt tạm: w = (tick trên − tick dưới) / tick spacing, ngưỡng mặc định 10 cho mọi pool.

- Mô phỏng và 18 pool có vụ đều có spacing 1 nên không số nào đổi.
- Ở pool phí 1%, ngưỡng 10 rộng khoảng 22% giá, tức phủ cả vị thế không hề hẹp. Vì vậy phần thưởng bị giữ lại phải báo **riêng từng mức phí**, không gộp, và câu về LP bình thường chỉ dựa vào pool spacing 1.
- Luật so sánh là w < w_min, nên **w_min = 1 nghĩa là tắt PWR**. Đề nghị thay bộ {1, 3, 10} trong `experiment_guide.md` và phần phương pháp thành {2, 3, 10}.
- **Hưng:** nhờ thêm một cấu hình `rewLost*` là (168 giờ, 3), bên cạnh (168, 10) và (72, 3). Đây là đường lui nếu ngưỡng 10 làm LP bình thường mất quá nhiều thưởng.

## 6. Bảng 8 vụ thật

- **Số vụ:** bài ghi 13 vụ có thiệt hại, chỉ 8 vụ mô phỏng được. Các vụ còn lại không còn tường lúc giá rời tick, hoặc không còn ai kẹt.
- **Cách gộp:** trung bình mỗi vụ một phiếu. In kèm bảng từng vụ, có cột tỉ trọng USD theo số của Lu et al. Không cộng USD cả 8 vụ, vì vụ 4 chiếm 88% và kết quả của PWR ở vụ này lật từ 100% (nạn nhân chạy theo phí) xuống 0% (nạn nhân biết trước). Khóa `histCutLossUSD` trong bài phải bỏ hoặc đổi nghĩa.
- **Ghi rõ cạnh bảng:** chỉ vụ 8, 16, 22 phân biệt được các mức trần. Ở năm vụ kia cap50, cap05 và tắt thưởng đều ra 100%.

## 7. Câu "tường hút nạn nhân"

Tường bằng 1% cỡ gốc vẫn giữ 28% Δ ở bảng của bài và 51% ở lưới sát thật (so với cỡ tường lợi nhất). Khi nhiều nạn nhân cạnh tranh hoặc bể đã có bot dày bằng tường, con số này là 95–100%. Vậy phần thưởng mới là thứ kéo nạn nhân vào, còn tường làm mạnh thêm.

Câu mới nói theo thứ tự đó: thưởng kéo farmer, phí của farmer kéo LP, tường khuếch đại khi bể còn mỏng và ít LP cạnh tranh.

Thêm 25/12: vế "tường khuếch đại" chỉ đúng khi LP theo Lemma 4. Nếu LP nạp theo đường cung (mục 13) thì bỏ hẳn tường vẫn giữ 100% Δ. Vế này phải viết là "theo Lemma 4", không viết như một quan sát.

## 8. Trần thưởng của PWR

Bài viết trần Q áp lên phần khối lượng được ghi thưởng, sau khi PWR đã trừ. Ví dụ Q = 100 và một nửa khối lượng do thanh khoản mới, hẹp khớp: farmer sẽ giao dịch 200 để được ghi đủ 100, tức PWR làm khối lượng giả tăng gấp đôi. Khi đó Định lý 3(c) (farmer không giao dịch nhiều hơn khi có PWR) sai ở 9/135 ô đã thử.

**Đính chính:** bản trước của file này nói code đã áp trần lên khối lượng giao dịch. Không đúng. Code cũng trừ theo phần được ghi; kết quả đúng chỉ nhờ farmer chia khối lượng đều theo giờ. Nay code đã sửa thành đếm khối lượng giao dịch, có test, và 60 lượt PWR chạy lại trùng từng số với bảng cũ. Không phải chạy lại gì. Còn một câu trong phần thiết kế PWR cần sửa theo.

## 9. Phí của farmer

Ví cày thật mua rồi bán lại, tốn khoảng 0,02% mỗi vòng, đúng hai lần phí của pool 0,01%. Mức thưởng ước từ dữ liệu là khoảng 5 lần phí. Lựa chọn này đổi hẳn trả trễ và PWR; cap05, tắt thưởng, warn40 và PWR+D gần như không đổi:

| Mức cắt Δ | Một lượt, thưởng 4 lần phí | Hai lượt, 4 lần | Hai lượt, 5 lần | Hai lượt, 5 lần, sửa giờ xả (**chốt tạm**) |
|---|---|---|---|---|
| Trả trễ 168 giờ, 8 vụ thật | 0% | 93% | 37% | 42% |
| PWR, 8 vụ thật | 55% | 82% | 70% | 70% |
| Trả trễ 168 giờ, lưới sát thật | 18% | chưa chạy | 18% | 16% |
| PWR, lưới sát thật | 43% | chưa chạy | 50% | 46% |
| Trả trễ 168 giờ, bảng của bài | 18% | chưa chạy | chưa chạy | 28% |
| PWR, bảng của bài | 69% | chưa chạy | chưa chạy | 60% |

Hai lưới 30 kịch bản có ba mức thưởng: 2, 4, 8 lần phí ở cột đầu, 2,5, 5, 10 lần ở cột cuối.

- In bản một lượt làm độ nhạy.
- **Trả trễ in thành khoảng, không xếp hạng.** Nó chỉ có tác dụng qua mức chiết khấu 0,995 mỗi giờ, một số giả định. Bỏ chiết khấu thì cả 30 kịch bản trùng hệt không phòng thủ (cắt 0%); chiết khấu 0,999 cho 9%, 0,995 cho 29% (1 seed, tường 0,25 cỡ gốc).
- Mức 5 lần phí là ước lượng giữa khoảng 3–8. Đã chạy cả hai đầu (25/12): chỉ trả trễ và PWR đổi. Trả trễ 168 giờ cắt 60 / 16 / 0% ở mức 3 / 5 / 8, nên trong bài phải ghi kèm mức thưởng. PWR+D (90 / 88 / 87%), cảnh báo, cap05 và tắt thưởng đổi không quá 3 điểm.
- Với hai lượt phí, ngưỡng để farmer tham gia là 2f thay vì f. Ví dụ trong phần phân tích phải tính lại: thưởng 5 lần phí cho k_min = 1 − 2/5 = 0,6.

**Hoàng:** E3 chạy trên nền này. Mọi script của E3 (`quet_gd2 --ne`, `tim_kiem_tan_cong`, `quet_rho`) nay đều nhận hai cờ `--farmer_hai_chieu --gia_ngoai_luc_xa`; bản trước tối 24/12 thì hộp đen và quét ρ chưa nhận. Lệnh cụ thể ở `NHAC_NHOM_23_12.md`.

## 10. Cảnh báo cho ai

Giữ code: mọi LP có vị thế ở tick bị gắn cờ đều thấy, kể cả LP đã nạp. Cờ giữ ít nhất 24 giờ và tới khi lô bị gắn cờ rút. Nếu LP đã nạp không phản ứng, PWR+D giảm từ 85% xuống 83% (10 kịch bản, nền cũ). Sửa hai câu trong bài đang ghi "LPs who mint" và "shown for one day".

## 11. Hệ số cảnh báo

Hệ số 4 là giả định, không có số đo hành vi nào đứng sau. Kết quả của PWR+D phụ thuộc hẳn vào nó, nên in hai cột cạnh nhau:

| Mức cắt Δ | hệ số 4 | hệ số 1,5 |
|---|---|---|
| PWR+D, bảng của bài | 90% | 73% |
| tắt thưởng + cảnh báo, bảng của bài | 90% | 73% |
| warn, bảng của bài | 82% | 34% |
| PWR+D, lưới sát thật | 88% | 64% |
| tắt thưởng + cảnh báo, lưới sát thật | 91% | 74% |
| warn, lưới sát thật | 76% | 32% |

**Đổi hệ số thì đổi luôn kết luận về PWR+D:**

- Ở bảng của bài, hệ số 1,5 vẫn hơn mức tắt thưởng 13 điểm [10; 15].
- Ở lưới sát thật, hệ số 1,5 chỉ hơn mức tắt thưởng 4 điểm, khoảng tin cậy [−17; 16], tức **không phân biệt được**. Về thiệt hại nạn nhân, chênh −1 điểm [−23; 13].
- Chỉ cảnh báo mà không giảm thưởng (warn) với hệ số 1,5 thì cắt 32–34%, kém hẳn mức tắt thưởng 60%.

Vậy câu "PWR+D hơn mức bỏ thưởng" phải kèm điều kiện: LP coi cảnh báo như chi phí vốn cao gấp 4 lần. Nếu LP chỉ phản ứng ở mức 1,5 lần thì trên lưới sát thật không viết được câu này.

## 12. Mệnh đề về cờ

Mệnh đề bảo đảm cờ bật khi D ≤ 1/(1 − k), với k là tỉ trọng của tường trong tick. Với D = 100, điều kiện này cần k ≥ 0,99.

- **Trong mô phỏng thì đạt:** tường từ 0,25 cỡ gốc trở lên chiếm trên 99% tick ở cả 30 kịch bản.
- **Ở vụ thật thì phần lớn không đạt.** Trước khi dựng tường, tick ở vụ 4, 7, 8, 16, 20, 21 đã dày bằng 0,5–7 lần tường, tức tường chỉ chiếm khoảng 12–67%. Chỉ vụ 22 và 23 có nền gần 0.

Chốt tạm:

- Ghi điều kiện k ≥ 1 − 1/D ngay trong phần (b)–(d), và sửa câu trong tóm tắt và mở đầu cho khớp.
- Nói rõ khoảng hở. Nhánh tuổi cần tường gấp 3 lần phần già, tức k ≥ 0,75. Với thưởng 5 lần phí, tường có k từ 0,6 tới 0,75 vẫn kéo được farmer; khi đó chỉ còn nhánh tồn kho có thể báo, và nhánh này bị né bằng cách để token ở ví khác.
- **Không hạ D** để lấp khoảng hở. Hạ sau khi đã thấy số là chỉnh cho khớp, và cờ vốn đã bật quá nhiều (mục 4).

## 13. Số phần trăm phụ thuộc Lemma 4

Lemma 4 coi LP đủ vốn để chọn cỡ tối ưu, nên phản ứng rất mạnh khi phí giảm. Thử cho LP rút dần theo lợi suất (đường cung có độ co giãn ε) trên lưới sát thật:

| Mức cắt Δ | tắt thưởng + cảnh báo | PWR+D | warn40 | tắt thưởng | cap05 | PWR | cap50 |
|---|---|---|---|---|---|---|---|
| Lemma 4 | 91% | 88% | 76% | 60% | 58% | 46% | 31% |
| ε = 2 | 83% | 78% | 64% | 49% | 48% | 36% | 25% |
| ε = 1 | 72% | 66% | 52% | 40% | 38% | 29% | 18% |

Mọi dòng 4 seed, dòng Lemma 4 chính là số ở mục 1.

- Thứ hạng không đổi, nên các kết luận ở mục 1 và 2 giữ nguyên. Cho farmer theo độ sâu bể cũng không đổi: mỗi mức cắt lệch không quá 2 điểm.
- Con số tuyệt đối thì đổi nhiều: PWR+D từ 88% còn 66%. Hành vi LP thật ở vụ 7, 8, 16 cho ε khoảng 0,7–1,7 là nhiều nhất, tức gần hàng ε = 1 hơn hàng Lemma 4.
- Định lý 1 (ngưỡng ρ* mà dưới đó nạn nhân không nạp nữa) cũng dựa vào Lemma 4. Với đường cung thì không có ngưỡng nào, nạn nhân chỉ ít dần.

**Chốt tạm:** giữ Lemma 4 làm bản chính vì đó là mô hình của Lu et al., thêm cột ε = 1 vào bảng thứ hai, và trong tóm tắt không trích số phần trăm nào mà không ghi "theo mô hình LP của Lu et al.".

## 14. Khối lượng mất ở bể không bị tấn công

Câu "PWR mất 0,4% khối lượng, cap05 mất 75%" có ở tóm tắt, RQ1, RQ2 và kết luận của bản TDSC. Nó có hai chỗ hỏng.

**Thước đo lệch.** `volLossNo` đang đếm khối lượng của farmer (Đức chọn ngày 07/12). Nhưng farmer trong simulator mua cả khi chỉ có lời từ chênh giá, không cần thưởng: PWR giữ hết thưởng thì farmer vẫn mua 89% như cũ. cap05 và tắt thưởng hạ luôn trần mua nên bị tính mất cả phần này, dù arbitrageur làm thay và bể không mất gì. Thước đúng là phần khối lượng cả bể do thưởng tạo ra: (không phòng thủ − biện pháp) / (không phòng thủ − tắt thưởng).

| Bể thường, 30 kịch bản, 4 seed | cap50 | cap05 | delay168 | warn40 | dyncap | PWR | PWR+D |
|---|---|---|---|---|---|---|---|
| Thước cũ (khối lượng farmer) | 10% | 75% | 6% | 0,6% | 4% | 0,6% | 0,7% |
| Thước mới | 10% [6; 15] | 78% [74; 83] | 78% [75; 83] | 9% [7; 12] | 5% [3; 7] | 7% [5; 8] | 8% [6; 10] |

**Giả định che mất chi phí của PWR.** Simulator coi mọi thanh khoản nền đã đứng 720 giờ, nên PWR gần như không giữ thưởng của ai. Cho một phần nền là vị thế trẻ và hẹp thì:

| Phần nền trẻ và hẹp | 0 | 10% | 20% | 30% | 40% | 50% | 60% | 80% |
|---|---|---|---|---|---|---|---|---|
| PWR mất bao nhiêu khối lượng do thưởng tạo ra | 7% | 21% | 35% | 47% | 59% | 71% | 83% | 99% |

Tới khoảng 55% thì PWR tốn ngang cap05. Ở 8 bể thật, 48 giờ trước khi dựng tường, phần trẻ và hẹp là 100% ở vụ 4, 16, 20, 21; 81% ở vụ 7; 51% ở vụ 8; và 0% ở vụ 22, 23 (tick gần như trống). Đây là bể đang có chiến dịch thưởng nên chưa chắc đại diện cho bể thường.

**Chốt tạm:**

- Đổi định nghĩa `volLossNo` sang thước mới. Các điều kiện về `volLossNo` trong `claims.yaml` vẫn đạt với PWR 7% và cap05 78%.
- Không viết "PWR gần như không mất khối lượng". Viết kèm điều kiện: "7% nếu thanh khoản nền đều già; bằng X% ở mức trẻ-hẹp đo được trên bể đối chứng".
- X lấy từ bảng trên theo khóa `ynCtrlWeekTen` của Hưng (E4). Nếu khóa này trên 50% thì PWR không còn rẻ hơn cap05 về khối lượng, và luận điểm này phải bỏ.

Mức cắt Δ không bị ảnh hưởng: khi PWR giữ hết thưởng, tổng khối lượng cả bể đúng bằng khi tắt thưởng, tức arbitrageur bù đủ. Chạy lại: `python -m scenarios.quet_nen_tre`; số ở `ket_qua/gd2/nen_tre_be_thuong.txt`.

## Ghi vào phần hạn chế, không cần họp

- Δ và thiệt hại nạn nhân gần như là một phép đo (tương quan 0,98), nên không viết hai cột này như hai bằng chứng độc lập.
- Ở 6 trong 8 vụ, phần lớn bức tường thuộc về ví không nằm trong danh sách kẻ tấn công của Lu et al. Mô phỏng gộp cả tường cho một kẻ tấn công.
- Mô phỏng chỉ có một pool, nên farmer không thể bỏ sang pool khác khi PWR trừ thưởng.
- Giá sàn c_A = 0,5 dùng chung cho 30 kịch bản. Gán theo từng vụ thì mức cắt trong một vụ đổi không quá 3 điểm.

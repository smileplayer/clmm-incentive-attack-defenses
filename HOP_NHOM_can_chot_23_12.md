# Những việc cần nhóm chốt, bản 30/12/2026: đã chốt tạm

Mọi mục dưới đây đã có quyết định tạm sau hai vòng soát (một lượt đọc như người phản biện, một lượt đối chiếu với dữ liệu thật, một lượt tính tiến độ). **Mục 4 và 5 chạm phần việc của Hưng, nên chờ Hưng xác nhận; Hoàng đã đồng ý mục 3 và 9 ngày 29/12.** Các mục còn lại là câu chữ trong bài: ai không đồng ý thì nói trước khi Đức sửa file .tex. Chưa câu nào trong bài bị sửa. Số đầy đủ ở `NHAC_NHOM_23_12.md` trên nhánh `journal`.

| # | Việc | Chốt tạm | Chờ ai |
|---|---|---|---|
| 1 | Câu "PWR hơn cap05" | Bỏ. Viết: PWR một mình không hơn mức bỏ hẳn thưởng, và kém hẳn khi kẻ tấn công chờ cho tường già (mục 19) | Cả nhóm |
| 2 | Lưới tác nhân sát thật | Thành bảng thứ hai, chỉ viết kết luận đúng ở cả hai bảng | Không |
| 3 | Mốc so sánh | Thêm hai hàng: "tắt thưởng" và "tắt thưởng + cảnh báo" | Hoàng đã đồng ý (29/12) |
| 4 | Luật bật cờ của PWR+D | Giữ luật gốc, khóa m = 3, D = 100, d = 30%; ghi trước ngưỡng đánh giá báo nhầm | **Hưng** |
| 5 | Độ rộng w | Tính theo tick spacing, ngưỡng 10, báo riêng từng mức phí | **Hưng** |
| 6 | Bảng 8 vụ thật (E7) (thêm 30/12, đủ 10 seed) | Mỗi vụ một phiếu, thêm cột tỉ trọng USD của Lu et al.; in cả hai số lỗ đo (2,85 và 1,14 triệu USD), chỉ viết "cùng cỡ"; bỏ `histCutLossUSD` | Cả nhóm |
| 7 | Câu "tường hút nạn nhân" | Viết lại: thưởng kéo farmer, phí của farmer kéo LP; theo Lemma 4 thì tường khuếch đại khi bể mỏng | Cả nhóm |
| 8 | Trần thưởng của PWR | Tính trên khối lượng giao dịch; code đã sửa, còn một câu trong bài | Cả nhóm |
| 9 | Phí của farmer | Hai lượt, thưởng 5 lần phí, kéo giá về giá ngoài trước lệnh xả | Hoàng đã đồng ý (29/12) |
| 10 | Cảnh báo cho ai | Mọi LP có vị thế ở tick bị gắn cờ, ít nhất 24 giờ và tới khi lô đó rút | Cả nhóm |
| 11 | Hệ số cảnh báo 4 | In cạnh hệ số 1,5 ở bảng chính và trong tóm tắt | Cả nhóm |
| 12 | Mệnh đề về cờ (`prop:visible`) | Ghi rõ điều kiện k ≥ 1 − 1/D và khoảng hở còn lại | Cả nhóm |
| 13 | Số phần trăm phụ thuộc Lemma 4 (mới 25/12) | Thêm cột ε = 1 vào bảng thứ hai; kết luận viết theo thứ hạng | Cả nhóm |
| 14 | Câu "PWR gần như không mất khối lượng ở bể thường" (mới 25/12) | Bỏ câu này. Mô phỏng cho từ 7% tới 99% tùy giả định; chỉ E4 trả lời được | **Hưng**, cả nhóm |
| 15 | Bảng 2 của bài đo ở cỡ tường nào (25/12, thêm 30/12) | Kẻ tấn công tự chọn cỡ tường; bỏ câu "chỉ PWR đạt mức an toàn"; phí theo độ rộng báo khoảng của 15 ô; Fig. 3 dùng cỡ cố định, mỗi kịch bản một ngưỡng ρ\* riêng | Cả nhóm |
| 16 | Farmer và arbitrageur sát thật hơn (mới 25/12) | Giữ bảng chính, thêm bảng độ nhạy; bỏ câu "warn40 hơn bỏ thưởng" | Cả nhóm |
| 17 | Bao nhiêu giao dịch không vì thưởng (mới 25/12) | Kết luận chính viết theo tỉ lệ này; bỏ câu "cảnh báo luôn hơn bỏ thưởng" | Cả nhóm |
| 18 | Kẻ tấn công tự mua khối lượng (mới 25/12) | Thêm đoạn "kẻ tấn công thích nghi"; mọi câu về bỏ thưởng, trần, PWR phải kèm điều kiện | Cả nhóm |
| 19 | Kẻ tấn công nuôi tường cho già (mới 25/12, **bàn trước tiên**) | Số của PWR và PWR+D ở lưới sát thật lấy theo dòng "được chọn nuôi tường"; PWR một mình còn 2–36%, kém bỏ thưởng ở mọi trường hợp | Cả nhóm |
| 20 | Phí mà tường thu về (mới 25/12) | Giữ Δ, ghi rõ Δ không gồm phí; warn40 chỉ cắt 21–25% tổng lợi, PWR+D 24–27% khi kẻ tấn công nuôi tường | Cả nhóm |
| 21 | Tỉ lệ LP nghe cảnh báo (mới 29/12, đã chạy phần chính) | "Bỏ thưởng + cảnh báo" hơn bỏ thưởng kể cả khi chỉ một nửa vốn LP nghe; PWR+D thì không giữ được câu này. Thêm bảng hai chiều tỉ lệ nghe × giao dịch không vì thưởng; bảng chính ghi rõ là khi mọi LP đều nghe | Cả nhóm |
| 22 | Khối tường cũ (mới 30/12, đã chạy) | Báo cả hai kiểu nền theo tỉ số r, 30 kịch bản thay vì 6; ghi rõ là tình huống giả định vì 8 vụ thật không có. Viết lại câu "PWR+D cắt chủ yếu nhờ nhánh tồn kho" | Cả nhóm |

**Cần trả lời sớm nhất:** mục 5 (Hưng, trước HU4). Mục 14 chờ khóa `ynCtrlWeekTen` của Hưng ở E4. Hưng đã lưu cả hai cách đo w ở HU3 nên không phải tải lại gì.

**Chờ nhóm trước khi nạp số vào bài (30/12):** mục 6 (5 khóa), 14 (8 khóa), 15 (23 khóa), 22 (9 khóa). 73 khóa còn lại của E1, E2, E7 đã có số. Nạp thử vào một bản sao thì 7 trong 23 câu kết luận của bản nháp không còn đúng, 3 câu nữa tùy cách chốt ở bốn mục này.

## 1. Câu "PWR hơn cap05"

Mức cắt Δ (phần lợi kẻ tấn công có thêm), nạn nhân chạy theo phí, theo cách tính ở mục 9:

| | PWR+D | tắt thưởng + cảnh báo | warn40 | tắt thưởng | cap05 | PWR |
|---|---|---|---|---|---|---|
| Bảng của bài, 30 kịch bản | 90% | 90% | 82% | 60% | 58% | 60% |
| Lưới tác nhân sát thật, 30 kịch bản | 88% | 91% | 76% | 60% | 58% | 46% |

Cảnh báo ở bảng này có hệ số 4 (LP coi chi phí vốn cao gấp 4 lần).

- **PWR một mình không hơn việc bỏ hẳn thưởng.** Ở bảng của bài hai cách ngang nhau. So với cap05, PWR hơn 1,5 điểm về Δ [0,9; 2,0] ở bảng của bài và kém 12 điểm [−38; 2] ở lưới sát thật. Các số này cho tường giữ đúng lịch, nên chỉ đủ để viết "không hơn". Khi kẻ tấn công được chờ cho tường già thì ở lưới sát thật viết được "kém": PWR kém cap05 55 điểm [49; 61] theo Lemma 4 và 27 điểm [14; 37] với ε = 1 (mục 19).
- **Khi farmer khứ hồi và arbitrageur chỉ giao dịch phần có lời sau phí, PWR kém việc bỏ thưởng 11 điểm [7; 17] và kém cap05 8 điểm [4; 13]** ở bảng của bài (mới 25/12, mục 16).
- **Mức thưởng càng cao thì PWR càng yếu** (mới 25/12, lưới sát thật, 4 seed). Thưởng bằng 3, 5, 8 lần phí thì PWR cắt 53, 46, 36%, còn cap05 đứng yên ở 58%. Ở mức 8 PWR kém cap05 22 điểm [−48; −1], khoảng tin cậy chỉ vừa đủ không chứa 0.
- **Câu "không hơn" đứng vững khi đổi từng giả định về tác nhân** (mới 25/12: giao dịch nền ×0,3, bot dày, nạn nhân cạnh tranh, tường dựng sớm). Riêng tường dựng sớm, PWR chỉ còn 30%, kém cap05 27 điểm [−53; −3], vì tường đứng đủ lâu thì được trả thưởng như LP bình thường. Bốn lưới còn lại (kể cả lưới gốc), bỏ vụ 22 thì PWR ngang cap05.
- **PWR+D cũng không cắt nhiều hơn "tắt thưởng + cảnh báo".** Phần chênh là −0,1 điểm [−0,2; 0,0] ở bảng của bài và −3,4 điểm [−10,2; 0,0] ở lưới sát thật; khi kẻ tấn công nuôi tường thì PWR+D kém 13 điểm [6; 16]. Vậy lợi thế của PWR+D, nếu có, là vẫn trả thưởng cho khối lượng do thanh khoản già hoặc rộng khớp. Bài không được viết là PWR+D bảo vệ tốt hơn.
- **Phần thưởng giữ lại được bao nhiêu thì chưa biết**, phải chờ E4 của Hưng (`rewLostBenign`). Điều kiện đã có sẵn trong `claims.yaml` là mất dưới 20%. Nếu E4 cho thấy PWR giữ lại phần lớn thưởng của farmer bình thường và cờ gần như luôn bật, thì PWR+D thực chất là "bỏ thưởng + cảnh báo". Khi đó kết luận chính đổi thành câu ở mục 17: cảnh báo thêm được chủ yếu ở phần do giao dịch không vì thưởng để lại, và ở phần kẻ tấn công tự mua khối lượng (mục 18).

## 2. Lưới tác nhân sát thật

Lưới mới có nạn nhân nhiều ví, tường vào ra như thật, bot tạo lập thị trường và độ trễ xả. Giữ bảng 30 kịch bản làm bảng chính và đặt lưới này thành bảng thứ hai. Kết luận viết được:

- **"Tắt thưởng + cảnh báo" không kém "tắt thưởng" ở dòng nào, nhưng hơn bao nhiêu thì tùy lượng giao dịch không vì thưởng** (sửa 25/12, mục 17): từ 23–34 điểm theo tỉ lệ của kịch bản xuống 2–7 điểm khi gần như không có giao dịch loại này. PWR+D cũng vậy, từ 18–33 điểm xuống khoảng 0 khi tường giữ đúng lịch, và từ +18 xuống −20 tới −25 điểm khi kẻ tấn công nuôi tường (mục 19). Đây là khi mọi LP nghe cảnh báo; nghe ít hơn thì xem mục 21.
- **warn40 một mình thì không viết được là hơn tắt thưởng** (sửa 25/12). Phần hơn 15–21 điểm co còn 6–10 điểm ở mục 16, có chỗ khoảng tin cậy chứa 0. Nó cũng đổi dấu theo lượng giao dịch không vì thưởng: tắt thưởng cắt 43 / 63 / 81% khi trần thưởng Q là 12.000 / 24.000 / 48.000, còn warn40 đứng ở 75–77%. Ở 4 trên 8 bể thật, giao dịch không vì thưởng chiếm dưới 9% theo quy tắc đang dùng (mục 17), tức nghiêng về phía tắt thưởng hơn.
- Biện pháp chỉ giảm thưởng (PWR, cap05, cap50, trần động) không hơn được mức tắt thưởng.

Thay hẳn bảng chính thì E3 phải ghép đường tường thật với các kiểu né, việc này chưa làm được trước hạn.

## 3. Hai hàng mốc

`tat_thuong` (bỏ hẳn thưởng) cho biết cắt 60% là nhiều hay ít. `tat_w40` (bỏ thưởng và luôn cảnh báo với hệ số 4) là mốc đúng cho PWR+D, vì PWR+D cũng gồm hai phần đó. Đức đã chạy cả hai cho bảng của bài và lưới sát thật. **Hoàng** chỉ cần thêm `tat_thuong` vào Bảng 3 của E3; `tat_w40` không cần chạy với các kiểu né của E3, vì không còn thưởng thì tuổi và độ rộng của tường không đổi được gì. Cách né còn lại là tự mua khối lượng, đã đo riêng ở mục 18.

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

- **Không đổi luật lúc này.** Hai luật thay thế Đức đã thử báo trễ trung bình 9 và 30 giờ, và luật trễ 9 giờ giảm báo nhầm ít hơn.
- **Khóa m = 3, D = 100, d = 30% từ bây giờ.** `experiment_guide.md` (E5, bước 5) đang dặn Hưng chọn ba số này trên dữ liệu tháng 1–6, tức sau khi E3 đã chạy xong bằng D = 100. Nếu chọn lại thì mọi lượt PWR+D phải chạy lại. E5 vẫn báo kết quả tháng 7–10, còn các giá trị khác của m, D, d thì ghi ở phần độ nhạy.
- **Ghi ngưỡng đánh giá trước khi thấy số của Hưng.** Đo phần trăm số giờ mà tick đang có giá bị gắn cờ, ở các pool không có vụ, lấy trung vị theo pool kèm khoảng 95% lấy mẫu lại theo pool:

| Kết quả | Bài gọi PLD là gì |
|---|---|
| Cận trên của khoảng 95% không quá 10% | bộ phát hiện |
| Trung vị trên 50% | cảnh báo thường trực, coi như warn40 |
| Ở giữa | thông báo rủi ro, in con số ngay cạnh kết luận |

Hai mốc 10% và 50% do Đức đặt, không có nguồn. Để hình dung: tường của cả 29 vụ đứng tổng cộng khoảng 4.200 giờ, tính từ lần nạp đầu tới lúc giá sập (2.400 giờ nếu tính tới lúc bắt đầu rút). Theo dõi 100 pool từ tháng 1 đến tháng 10 là khoảng 730.000 giờ, nên cờ nhầm 10% số giờ đã nhiều gấp hơn mười lần số giờ có tường. Dù kết quả ra sao, bài không được viết PLD phân biệt được tường với LP bình thường trong mô phỏng hay ở 8 pool có vụ.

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

**Bảng hiệu chỉnh, đã chạy đủ 10 seed (mới 30/12).** Lỗ mô phỏng đổi ra USD, so với lỗ đo ở 8 vụ:

| | Nạn nhân chạy theo phí | Nạn nhân biết trước |
|---|---|---|
| Lỗ mô hình đoán (triệu USD) | 1,76 | 1,72 |
| Lỗ đo theo Lu et al. (triệu USD), tỉ số đoán/đo | 2,85, 0,62 | 2,85, 0,60 |
| Lỗ đo khi ghép lần rút đúng ví (triệu USD), tỉ số đoán/đo | 1,14, 1,54 | 1,14, 1,51 |
| Sai số trung vị mỗi vụ, theo Lu / ghép đúng ví | 53% / 35% | 53% / 43% |
| Tương quan hạng, theo Lu / ghép đúng ví | 0,86 / 0,93 | 0,86 / 0,93 |
| Cùng tương quan với mô hình bản hội nghị | 0,45 / 0,43 | 0,67 / 0,64 |
| PWR cắt lỗ, cộng USD cả 8 vụ | 93% | 25% |
| PWR cắt lỗ, mỗi vụ một phiếu | 67% | 55% |

- **Mô hình xếp hạng vụ nặng nhẹ khá đúng, còn số tiền chỉ đúng cỡ.** Tương quan hạng vẫn từ 0,79 trở lên khi bỏ bất kỳ vụ nào, nhưng chỉ có 8 vụ. Vụ 16 mô hình đoán gấp 6 lần số đo, vụ 7 đoán bằng 3%.
- **Con số 93% của PWR không dùng được một mình.** Vụ 4 chiếm 69% số tiền mô hình đoán, và ở vụ này PWR cắt 100% hay 0% tùy loại nạn nhân. Mỗi vụ một phiếu thì PWR 67% và 55%, kém bỏ hẳn thưởng (92% và 93%); warn40 95%, PWR+D 98% ở cả hai loại.
- **Thêm seed không làm kết quả chắc hơn.** Giữa 10 seed, mức cắt chỉ đổi 92,1–92,9%. Độ không chắc nằm ở chỗ chỉ có 8 vụ, nên không in khoảng theo seed như sai số của kết quả.

**Chốt tạm:** in cả hai số lỗ đo cạnh nhau và viết "cùng cỡ" (đoán bằng 0,6 lần số của Lu et al., 1,5 lần số ghép đúng ví). Nếu chỉ lấy số của Lu thì điều kiện "lệch dưới 50%" của câu `rq4-cal` đạt, lấy số ghép đúng ví thì trượt; chỉ in số đạt là chọn số có lợi. Mức cắt của PWR in theo mỗi vụ một phiếu, cả hai loại nạn nhân, bỏ `histCutLossUSD`.

## 7. Câu "tường hút nạn nhân"

Tường bằng 1% cỡ gốc vẫn giữ 28% Δ ở bảng của bài và 51% ở lưới sát thật so với cỡ tường lợi nhất; so với chính cỡ gốc thì là 72% và 58%. Khi nhiều nạn nhân cạnh tranh hoặc bể đã có bot dày bằng tường, con số này là 95–100%. Vậy phần thưởng mới là thứ kéo nạn nhân vào, còn tường làm mạnh thêm.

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

Bảng 30 kịch bản của bài có ba mức thưởng: 2, 4, 8 lần phí ở cột đầu, 2,5, 5, 10 lần ở cột cuối. Lưới sát thật chỉ có một mức, 5 lần phí.

- In bản một lượt làm độ nhạy.
- **Trả trễ in thành khoảng, không xếp hạng.** Nó chỉ có tác dụng qua mức chiết khấu 0,995 mỗi giờ, một số giả định. Bỏ chiết khấu thì cả 30 kịch bản trùng hệt không phòng thủ (cắt 0%); chiết khấu 0,999 cho 9%, 0,995 cho 29% (1 seed, tường 0,25 cỡ gốc).
- Mức 5 lần phí là ước lượng giữa khoảng 3–8. Đã chạy cả hai đầu (25/12): chỉ trả trễ và PWR đổi. Trả trễ 168 giờ cắt 60 / 16 / 0% ở mức 3 / 5 / 8, nên trong bài phải ghi kèm mức thưởng. PWR+D (90 / 88 / 87%), cảnh báo, cap05 và tắt thưởng đổi không quá 3 điểm.
- Với hai lượt phí, ngưỡng để farmer tham gia là 2f thay vì f. Ví dụ trong phần phân tích phải tính lại: thưởng 5 lần phí cho k_min = 1 − 2/5 = 0,6. Các chỗ phải sửa theo trong bản nháp gồm cả phần chứng minh, phụ lục, và mọi câu gọi tường ở bể có tường cũ là "dưới k_min".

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
- Ở lưới sát thật, hệ số 1,5 chỉ hơn mức tắt thưởng 4 điểm, khoảng tin cậy [−17; 16], tức **không phân biệt được**. Về thiệt hại nạn nhân, chênh −1 điểm [−23; 13]. Khi kẻ tấn công được nuôi tường thì hệ số 1,5 kém hẳn: 28 điểm [19; 33] theo Lemma 4, 11 điểm [2; 21] với ε = 1 (mục 19).
- Chỉ cảnh báo mà không giảm thưởng (warn) với hệ số 1,5 thì cắt 32–34%, kém hẳn mức tắt thưởng 60%.

Vậy câu "PWR+D hơn mức bỏ thưởng" phải kèm điều kiện: LP coi cảnh báo như chi phí vốn cao gấp 4 lần. Nếu LP chỉ phản ứng ở mức 1,5 lần thì trên lưới sát thật không viết được câu này.

## 12. Mệnh đề về cờ

Mệnh đề bảo đảm cờ bật khi D ≤ 1/(1 − k), với k là tỉ trọng của tường trong tick. Với D = 100, điều kiện này cần k ≥ 0,99.

- **Trong mô phỏng thì tùy cỡ tường:** tường từ 0,25 cỡ gốc trở lên chiếm trên 99% tick ở cả 30 kịch bản. Nhưng dưới PWR+D, ở bảng 30 kịch bản của bài, kẻ tấn công chọn tường 1–5% cỡ gốc, và chỉ 4 trên 30 tường đó đạt 99%.
- **Ở vụ thật thì chỉ ba trên tám vụ đạt: 4, 20 và 22** (`ket_qua/that/phan_ung_lp/ti_trong_tuong.csv`). Đo ở lúc dựng xong, tức lần đầu tường đạt 90% cỡ lúc rút:

| Vụ | 4 | 7 | 8 | 16 | 20 | 21 | 22 | 23 |
|---|---|---|---|---|---|---|---|---|
| Giờ từ lần nạp đầu tới lúc dựng xong | 17 | 8 | 123 | 4 | 81 | 91 | 15 | 93 |
| Các ví dựng tường chiếm bao nhiêu tick | 99,7% | 14% | 38% | 97% | 99,7% | 93% | 99,4% | 28% |
| Chỉ tính vị thế đúng một tick của tường | 99,7% | 14% | 38% | 97% | 99,7% | 93% | 95% | 28% |

- Trước khi dựng thì tick gần như trống, nhưng dựng mất 4–123 giờ và thanh khoản khác vào trong lúc đó, chủ yếu là vị thế rộng 2 tick. Ở vụ 7 toàn bộ phần đó là của một ví (0xa71d…) không có trong danh sách kẻ tấn công của Lu et al.; ví này cũng có mặt ở vụ 8, giữ vị thế rộng 2 tick bằng 1,1 lần tường và chỉ nạp vị thế một tick sau khi tường đã xong. Nếu mọi vị thế hẹp như vậy, trừ phần còn kẹt lúc giá sập, đều là của người dựng tường thì sáu vụ đạt.
- Ba bản trước của mục này đều sai, đừng dùng lại: "nền dày 0,5–7 lần tường" đo nhầm tick; "bốn trên tám vụ đạt" đo trước khi tường dựng xong; "hai trên tám" bỏ sót vị thế rộng hơn một tick của chính các ví dựng tường.
- Không đạt điều kiện nghĩa là nhánh so với tick lân cận không chắc chắn bật. Nhánh cỡ vẫn bật ở cả 8 vụ: lúc dựng xong, thanh khoản đã đứng trên 168 giờ chiếm dưới 0,001% tick, nên tỉ số trẻ trên già vượt xa ngưỡng 3. Đổi lại, nhánh này báo nhầm nhiều (mục 4).

Chốt tạm:

- Ghi điều kiện k ≥ 1 − 1/D ngay trong phần (b)–(d), và sửa câu trong tóm tắt và mở đầu cho khớp.
- Nói rõ khoảng hở. Nhánh tuổi cần tường gấp 3 lần phần già, tức k ≥ 0,75. Với thưởng 5 lần phí, tường có k từ 0,6 tới 0,75 không bao giờ chạm ngưỡng 3. Khi nó đã già hoặc đủ rộng để được trả thưởng thì chỉ còn nhánh tồn kho có thể báo, và nhánh này bị né bằng cách để token ở ví khác.
- **Không hạ D** để lấp khoảng hở. Hạ sau khi đã thấy số là chỉnh cho khớp, và cờ vốn đã bật quá nhiều (mục 4).

## 13. Số phần trăm phụ thuộc Lemma 4

Lemma 4 coi LP đủ vốn để chọn cỡ tối ưu, nên phản ứng rất mạnh khi phí giảm. Thử cho LP rút dần theo lợi suất (đường cung có độ co giãn ε) trên lưới sát thật:

| Mức cắt Δ | tắt thưởng + cảnh báo | PWR+D | warn40 | tắt thưởng | cap05 | PWR | cap50 |
|---|---|---|---|---|---|---|---|
| Lemma 4 | 91% | 88% | 76% | 60% | 58% | 46% | 31% |
| ε = 2 | 83% | 78% | 64% | 49% | 48% | 36% | 25% |
| ε = 1 | 72% | 66% | 52% | 40% | 38% | 29% | 18% |

Mọi dòng 4 seed, dòng Lemma 4 chính là số ở mục 1.

- Với tường giữ đúng lịch thì thứ hạng không đổi, nên các kết luận ở mục 1 và 2 giữ nguyên. Khi kẻ tấn công nuôi tường và cả bức tường là của họ thì PWR (2% và 13%) thấp hơn cả cap50 (31% và 18%, cap50 không xét tuổi tường nên lấy số giữ đúng lịch) (mục 19). Cho farmer theo độ sâu bể cũng không đổi: mỗi mức cắt lệch không quá 2 điểm.
- Con số tuyệt đối thì đổi nhiều: PWR+D từ 88% còn 66%. Hành vi LP thật ở vụ 7, 8, 16 cho ε khoảng 0,7–1,7 là nhiều nhất, tức gần hàng ε = 1 hơn hàng Lemma 4.
- Bảng của bài cũng vậy (đủ 30 kịch bản, 4 seed, kẻ tấn công tự chọn cỡ tường). Với ε = 1, "tắt thưởng + cảnh báo" từ 90% còn 65%, PWR+D từ 90% còn 64%, warn40 từ 81% còn 51%, tắt thưởng từ 61% còn 32%, PWR từ 61% còn 31%, cap05 từ 60% còn 29%, cap50 từ 32% còn 11%. Thứ hạng giữ nguyên.
- Ở bảng của bài với ε = 1, kẻ tấn công lời nhất khi gần như không dựng tường (cỡ nhỏ nhất, 1%). Câu "tường khuếch đại" vì thế cũng dựa vào Lemma 4.
- Định lý 1 (ngưỡng ρ* mà dưới đó nạn nhân không nạp nữa) cũng dựa vào Lemma 4. Với đường cung thì không có ngưỡng nào, nạn nhân chỉ ít dần.

**Chốt tạm:** giữ Lemma 4 làm bản chính vì đó là mô hình của Lu et al., thêm cột ε = 1 vào bảng thứ hai, và trong tóm tắt không trích số phần trăm nào mà không ghi "theo mô hình LP của Lu et al.".

## 14. Khối lượng mất ở bể không bị tấn công

Câu "PWR mất 0,4% khối lượng, cap05 mất 75%" có ở tóm tắt, RQ1, RQ2 và kết luận của bản TDSC. Nó sai thước đo, và con số thay thế phụ thuộc mạnh vào ba giả định.

**Thước đo lệch.** `volLossNo` đếm khối lượng của farmer (Đức chọn ngày 07/12). Nhưng farmer trong simulator còn mua vì chênh giá, việc đó không cần thưởng, và arbitrageur làm thay khi farmer nghỉ. Thước mới là phần khối lượng cả bể do thưởng tạo ra bị mất: (không phòng thủ − biện pháp) / (không phòng thủ − tắt thưởng).

**Ba giả định đổi hẳn kết quả.** Mỗi ô là phần khối lượng do thưởng tạo ra bị mất, 30 kịch bản, 4 seed, nền đều già:

| Bể thường | Thưởng tạo ra bao nhiêu khối lượng bể | PWR | PWR+D | cap05 | dyncap | warn40 |
|---|---|---|---|---|---|---|
| Giá trôi, farmer chịu trượt giá (bản đang dùng) | 1,6% | 7% [5; 8] | 8% | 78% | 5% | 9% |
| Giá trôi, farmer khứ hồi | 71% | 9% [7; 12] | 8% | 95% | 12% | 0% |
| **Giá yên**, farmer chịu trượt giá | 5% | **85% [81; 90]** | 83% | 81% | 31% | 40% |
| Giá yên, farmer khứ hồi | 70% | 25% [22; 29] | 14% | 95% | 52% | 0% |

- **Giá trôi hay yên.** Bản đang dùng cho giá trôi khoảng 20 tick mỗi giờ trước khi có tường, nên LP một tick chỉ nằm trong khoảng giá 0,6% số giờ. Ở 6 trên 8 bể thật, 48 giờ trước khi dựng tường, giá đứng nguyên một tick 83–98% số giờ (so giá cuối mỗi giờ). Khi giá yên, LP đó là thanh khoản trẻ và hẹp ngay tại tick đang giao dịch, nên PWR giữ gần hết thưởng của giao dịch bình thường.
- **Farmer chịu trượt giá hay khứ hồi:** xem mục 16.
- **Nền trẻ hay già.** Cho 30% nền là vị thế trẻ và hẹp thì PWR mất 47%, 36%, 92% và 47% ở bốn dòng trên. Ở 8 bể thật phần này là 100% ở vụ 4, 16, 20, 21; 81% ở vụ 7; 51% ở vụ 8; và 0% ở vụ 22, 23 (tick gần như trống).

Đây là bể đang có chiến dịch thưởng nên chưa chắc đại diện cho bể thường. Số đáng tin phải đến từ bể đối chứng của Hưng.

**Cảnh báo cũng có giá, trước giờ bảng chi phí không đo.** Khi giá yên, warn40 và PWR+D làm LP chạy theo phí rút 53% thanh khoản ở tick đang giao dịch; PWR và cap05 chỉ 3% (30 kịch bản, 1 seed).

**Chốt tạm (ba agent phản biện độc lập đều đồng ý đổi thước):**

- Bỏ câu "PWR gần như không tốn khối lượng" khỏi tóm tắt, mở đầu, RQ1, RQ2, kết luận, highlights và thư gửi. Không in riêng con số 7%; nếu in thì in cả bốn dòng.
- Viết kèm chữ "trung bình lưới, nền già": cap05 mất 78–95%, PWR mất 7–85% với LP theo Lemma 4. Nền có 30% trẻ và hẹp thì PWR mất 36–92%, nền toàn trẻ và hẹp thì 100%. Từng kịch bản thì cap05 thấp nhất 59% (trung bình 65% ở mức Q = 48.000).
- PWR+D không tốn hơn PWR quá 2 điểm ở cả bốn dòng, với LP theo Lemma 4.

**Thêm 25/12, vòng soát 4: bảng trên chỉ đúng với LP theo Lemma 4.** LP rút dần (ε = 1), 15 kịch bản, 1 seed, nền đều già:

| Bể thường, ε = 1 | PWR | PWR+D | cap05 | warn40 |
|---|---|---|---|---|
| Giá trôi, farmer chịu trượt giá | 25% | 77% | 81% | 145% |
| Giá trôi, farmer khứ hồi | 20% | 20% | 95% | 2% |
| Giá yên, farmer chịu trượt giá | 99% | 99% | 95% | 40% |
| Giá yên, farmer khứ hồi | 63% | 56% | 95% | 0% |

Trên 100% nghĩa là mất cả một phần khối lượng không do thưởng. Gộp cả hai kiểu LP thì PWR mất 7–99%, nên câu nào về chi phí của PWR cũng phải chờ số E4 của Hưng.
- "PWR rẻ hơn cap05" chỉ viết khi E4 cho thấy vậy. Tính từng bể đối chứng rồi mới lấy trung bình, không tra theo `ynCtrlWeekTen` trung bình.
- Thêm vào bảng chi phí một cột thanh khoản mất của LP thường.
- Khóa mới là `volIndNo`; khóa cũ `volLossNo` vẫn còn trong code tới khi nhóm chốt. `claims.yaml` đòi `volLossNoPwr < 0.1`, điều kiện này không giữ được.

**Hưng:** nhờ bạn đo thêm ở bể đối chứng: tỉ lệ số giờ giá đứng nguyên một tick, và phần thanh khoản trẻ hơn 168 giờ, hẹp hơn 10 tick ở tick đang giao dịch.

## 15. Bảng 2 đo ở cỡ tường nào

Code sinh số cho bài đang lấy lưới có cỡ tường cố định theo kịch bản. Mọi con số nhóm bàn ở mục 1 lại là khi kẻ tấn công tự chọn cỡ tường. Hai cách cho hai bảng rất khác nhau:

| Mức cắt Δ, nạn nhân chạy theo phí | cap50 | cap05 | delay168 | warn40 | dyncap | PWR | PWR+D |
|---|---|---|---|---|---|---|---|
| Cỡ tường cố định | 92% | 100% | 44% | 100% | 99% | 100% | 100% |
| Kẻ tấn công tự chọn | 31% | 58% | 28% | 82% | 47% | 60% | 90% |

Ở cỡ cố định gần như biện pháp nào cũng đạt 100%, nên bảng không phân biệt được gì. Kẻ tấn công thật thì tránh được bằng cách dựng tường nhỏ hơn.

**Chốt tạm:** Bảng 2 lấy mọi cột ở cỡ tường kẻ tấn công tự chọn (chọn trên 5 seed, đo trên 5 seed còn lại), và nói rõ vì sao số khác bài hội nghị. Code đã có: `python -m metrics.e2_tdsc --chon <file F> <file Fpwr> ...`. Hai bảng đầy đủ: `ket_qua/gd2/khoa_e2_hai_cach.txt`.

Những câu trong bản TDSC phải sửa theo, chưa có ở các mục trên:

- **"Chỉ PWR đạt đầu an toàn của đường biên" (mở đầu, RQ1, thảo luận).** Ở cỡ cố định thì cap05 cũng đạt ở 30/30 kịch bản và dyncap ở 29/30. Khi kẻ tấn công tự chọn cỡ thì không biện pháp giảm thưởng nào đạt, kể cả bỏ hẳn thưởng: khoảng một phần ba phí ở tick tường không đến từ thưởng.
- **"Muốn an toàn phải cắt khối lượng mà chương trình muốn tạo ra".** Theo Lemma 4, trần động mất 5–52% khối lượng do thưởng tạo ra tùy giả định ở mục 14 và cắt 47% Δ, còn PWR mất 7–85% (tới 99% với ε = 1).
- **"Với nạn nhân nắm đủ thông tin, mọi biện pháp trừ trả trễ, phạt và phí theo độ rộng đều xóa Δ".** Khi tự chọn cỡ tường thì cap50 cắt 47%, dyncap và warn40 73%, cap05 95%. Chỉ PWR và bỏ thưởng đạt 100%, và đó là do mô hình cho nạn nhân này bỏ qua giao dịch nền (mục 17).
- **"Giá sập sâu hơn là tác dụng phụ riêng của cảnh báo và PWR".** Không phòng thủ sập 34%, cap50 39%, PWR 43%, cap05 và bỏ thưởng 44%, warn40 48%. Biện pháp nào cắt được nhiều cũng làm giá sập sâu hơn.
- **"Muốn né phải chuẩn bị trước một tháng".** Con số này lấy từ k = 0,99. Ở thưởng 5 lần phí, tường trẻ chiếm dưới 60% tick vẫn được farmer giao dịch dưới PWR, và ở mức đó không cần dựng dần ngày nào. Liên quan mục 12.
- **Đường biên chung một ρ\*** chỉ đạt R² 0,50. Dùng ρ* riêng từng kịch bản thì 0,94.
- **Hình đường biên (Fig. 3) phải lấy cả hai trục ở cùng một cỡ tường** (mới 30/12). Khi kẻ tấn công tự chọn cỡ, tường dưới warn40 nhỏ hơn khoảng 5 lần so với tường khi không phòng thủ (0,07 so với 0,36 lần cỡ gốc). Tỉ số phí ở tick tường khi đó là 47%, nhưng ở cùng cỡ tường thì cảnh báo giữ lại 99% phí. Định lý 1 cũng chỉ nói về một bức tường cố định. Đề nghị: Fig. 3 dùng cỡ cố định, Bảng 2 dùng cỡ tự chọn, và nói rõ hai chỗ khác nhau.

**Hai hàng còn thiếu của Bảng 2** (mới 30/12, kẻ tấn công tự chọn cỡ tường, 81.600 lượt).

| Mức cắt | Δ, nạn nhân biết trước | Δ, nạn nhân chạy theo phí | Thiệt hại (công thức Lu) |
|---|---|---|---|
| Phạt rút sớm 168 giờ | 0% | 0% [0; 0] | 0% |
| Phí theo độ rộng, thấp nhất và cao nhất trong 15 ô | −9% tới 54% | −13% tới 52% | −3% tới 65% |

- **Phạt rút sớm** trùng với không phòng thủ ở mọi cỡ tường. Khoản phạt đánh vào phí tường thu, còn Δ là lời do ép giá và không gồm phí (mục 20), nên kẻ tấn công không có lý do đổi cách làm.
- **Phí theo độ rộng** chỉ hai ô α = 3 với w₀ = 10 và 50 cắt được khoảng một nửa (52% [49; 55] và 48% [43; 52]). Ở α = 0,5 thì không cắt gì; α = 1,0 và 1,5 với w₀ = 10 làm Δ tăng 7% và 13%. Giữ quyết định cũ: báo khoảng của cả 15 ô, không chọn ô đẹp nhất. Điều kiện `cutOmniWid < 0.5` của câu `rq2-rank` không còn đúng ở đầu trên của khoảng (54%).
- Không in `lossTick` cho hàng phí theo độ rộng. Biện pháp này làm nạn nhân mở vị thế rộng, thanh khoản của họ trong tick tường gần bằng 0 nên `lossTick` báo cắt 90–99% trong khi tiền lỗ thật chỉ giảm 15–65% (α ≥ 1).

**Cột thiệt hại nên in hai thước** (mới 25/12). Thước đang dùng là công thức của Lu et al.: tiền nạp trừ tiền còn lại, cả hai tính theo giá sau sập. Thước này phụ thuộc nạn nhân nạp nhiều token0 hay token1. Với PWR, farmer dừng đúng mép dưới tick tường nên một số nạn nhân nạp toàn token0, và thiệt hại của họ ghi gần 0 dù thanh khoản kẹt vẫn vậy. Thước thứ hai (`lossTick`) lấy thanh khoản đang nằm trong tick lúc rút nhân với phần mất khi đổi trọn tick.

| Mức cắt thiệt hại, kẻ tấn công tự chọn cỡ tường | tắt thưởng + cảnh báo | PWR+D | warn40 | tắt thưởng | cap05 | PWR |
|---|---|---|---|---|---|---|
| Bảng của bài, công thức Lu | 92% | 94% | 84% | 69% | 65% | 71% |
| Bảng của bài, trọn tick | 87% | 88% | 79% | 54% | 53% | 55% |
| Bảng của bài, ε = 1, công thức Lu | 67% | 74% | 49% | 34% | 32% | 50% |
| Bảng của bài, ε = 1, trọn tick | 56% | 56% | 44% | 21% | 19% | 24% |

Theo Lemma 4 thì hai thước cho cùng thứ hạng. Với ε = 1, công thức Lu làm PWR trông hơn bỏ thưởng 15 điểm trong khi Δ và thanh khoản kẹt gần như nhau. Giữ công thức Lu làm cột chính để so được với bài gốc, in thêm `lossTick` bên cạnh, và xếp hạng theo Δ. `lossTick` lớn hơn thiệt hại của Lu khoảng 2,7–5,2 lần nên không được gọi là "thiệt hại của Lu et al.".

Vì câu về chi phí ở mục 14 cũng phải bỏ, PWR đứng một mình không còn lợi thế nào so với bỏ hẳn thưởng (chênh −0,4 điểm [−0,8; 0,0], và kém hẳn khi kẻ tấn công nuôi tường, mục 19). Bài vẫn còn kết quả dùng được: không luật thưởng nào đã thử hơn được việc bỏ thưởng, và cảnh báo thêm được ở phần mà bỏ thưởng để lại: giao dịch không vì thưởng (mục 17) và khối lượng kẻ tấn công tự mua (mục 18). Khi đó tiêu đề, tóm tắt và highlights phải thôi giới thiệu PWR như lời giải.

## 16. Farmer và arbitrageur sát thật hơn

Hai chỗ simulator khác đời thật, tìm ra ở vòng soát 25/12:

- **Farmer.** Bản đang dùng bán số token vừa mua theo giá ngoài, nên farmer chịu trượt giá của lượt mua. Ví cày thật bán lại trong ngày và tốn đúng hai lần phí. Đầu kia của giả định là farmer khứ hồi: bán lại ngay trong bể, không chịu trượt giá.
- **Arbitrageur.** Bản đang dùng luôn kéo giá về đúng giá ngoài, kể cả khi phần lời nhỏ hơn phí. Thật ra họ dừng khi còn lệch một lần phí.

Mức cắt Δ, kẻ tấn công tự chọn cỡ tường, 30 kịch bản, 4 seed:

| | tắt thưởng + cảnh báo | PWR+D | warn40 | tắt thưởng | cap05 | PWR | cap50 | delay168 |
|---|---|---|---|---|---|---|---|---|
| Bảng của bài, bản đang dùng | 90% | 90% | 81% | 61% | 60% | 61% | 32% | 29% |
| Bảng của bài, farmer khứ hồi | 91% | 88% | 73% | 65% | 62% | 63% | 33% | 21% |
| Bảng của bài, thêm arbitrageur theo phí | 96% | 91% | 82% | 73% | 70% | 62% | 33% | 25% |
| Lưới sát thật, bản đang dùng | 91% | 88% | 76% | 60% | 58% | 46% | 31% | 16% |
| Lưới sát thật, farmer khứ hồi | 93% | 89% | 74% | 64% | 62% | 50% | 31% | 6% |
| Lưới sát thật, thêm arbitrageur theo phí | 91% | 89% | 70% | 64% | 58% | 53% | 28% | −1% |

| Phần hơn tắt thưởng (điểm) | PWR+D | warn40 | PWR |
|---|---|---|---|
| Bảng của bài, bản đang dùng | 29 [24; 34] | 21 [17; 25] | 0 [−1; 1] |
| Bảng của bài, farmer khứ hồi | 22 [17; 27] | 8 [2; 13] | −2 [−3; −1] |
| Bảng của bài, thêm arbitrageur theo phí | 18 [10; 27] | 9 [0; 20] | −11 [−17; −7] |
| Lưới sát thật, bản đang dùng | 28 [16; 35] | 15 [8; 21] | −15 [−40; 0] |
| Lưới sát thật, farmer khứ hồi | 25 [14; 32] | 10 [4; 14] | −15 [−41; −1] |
| Lưới sát thật, thêm arbitrageur theo phí | 25 [18; 29] | 6 [−3; 13] | −11 [−30; 1] |

**Còn đứng ở mọi dòng trên:** giữ thưởng kèm cảnh báo hơn bỏ thưởng (mục 17 cho thấy câu này phải kèm điều kiện); không biện pháp chỉ giảm thưởng nào hơn bỏ thưởng; cap50 cắt khoảng 30%.

**Không còn đứng:** "warn40 hơn bỏ thưởng", và mọi câu nói trả trễ 168 giờ có tác dụng đáng kể (ở lưới sát thật nó cắt từ −1% tới 16%).

**Chốt tạm:** giữ bảng chính như cũ để E3 không phải chạy lại, đưa bảng trên vào phần độ nhạy, và chỉ viết những câu đúng ở mọi dòng. Bảng đầy đủ: `ket_qua/gd2/doc_dau_gia_dinh.txt`. Cờ trong code: `--farmer_khu_hoi`, `--arb_theo_phi`, mặc định tắt.

## 17. Bao nhiêu giao dịch không vì thưởng

Hai vòng soát độc lập cùng chỉ vào chỗ này. Mình đã kiểm và quét lại 27.000 lượt. Đây là tham số quyết định câu kết luận chính.

**Vì sao quan trọng.** Bỏ thưởng chỉ xóa được phần phí do thưởng tạo ra. Phần phí còn lại vẫn kéo LP vào, và cảnh báo có ích đúng ở phần đó. Trong mô hình của Lu et al., khối lượng bằng đúng Q nên phần còn lại bằng 0 và bỏ thưởng xóa hết tấn công.

**Ngoài đời chưa biết chắc tỉ lệ này.** Phí trong tick tường còn lại khi bỏ thưởng ở lưới của mình, và phần khối lượng không thuộc ví cày ở vụ thật:

| Vụ | 4 | 7 | 8 | 16 | 20 | 21 | 22 | 23 | Trung bình |
|---|---|---|---|---|---|---|---|---|---|
| Lưới sát thật đang dùng | 28% | 30% | 36% | 30% | 24% | 50% | 31% | 40% | 34% |
| Vụ thật, quy tắc rộng | 5,6% | 32% | 37% | 41% | 34% | 4,3% | 8,7% | 0,4% | 20% |
| Vụ thật, quy tắc hẹp | 0,5% | 7,3% | 5,8% | 1,6% | 0,6% | 0,4% | 2,0% | 0,2% | 2,3% |

Quy tắc rộng tính mọi ví không mua và bán khớp nhau từ 90%, trừ ví chỉ lệch không quá một lệnh. Quy tắc hẹp chỉ tính ví giao dịch một chiều. Số đo lấy trong 24 giờ trước lúc rút tường. Ở bảng của bài, tỉ lệ này là 54 / 35 / 21% theo Q = 12.000 / 24.000 / 48.000.

Đây là hai quy tắc nhận ví, **không phải cận trên và cận dưới**. Bắt khớp từ 95% thì trung bình 8 vụ là 45%; khớp 90% mà không cho lệch một lệnh thì 34%. Riêng vụ 23 có 96% khối lượng là mua rồi bán trong cùng một giao dịch, chưa rõ có vì thưởng không. Vụ 21 là 4% ở ngày cuối nhưng 19% và 34% ở hai ngày trước đó.

**Lưới sát thật chạy lại với tỉ lệ đo từng vụ** (30 kịch bản, 4 seed, kẻ tấn công tự chọn cỡ tường):

| Mức cắt Δ | tắt thưởng + cảnh báo | PWR+D | warn40 | tắt thưởng | cap05 | PWR | cap50 | delay168 |
|---|---|---|---|---|---|---|---|---|
| Tỉ lệ của kịch bản | 91% | 88% | 76% | 60% | 58% | 46% | 31% | 16% |
| Quy tắc rộng | 94% | 90% | 76% | 73% | 72% | 54% | 39% | 17% |
| Quy tắc rộng, farmer khứ hồi, arbitrageur theo phí (tỉ lệ ra 15%) | 95% | 92% | 71% | 77% | 73% | 63% | 18% | 2% |
| Quy tắc hẹp | 100% | 96% | 76% | 98% | 96% | 81% | 46% | 21% |
| ε = 1, tỉ lệ của kịch bản | 72% | 66% | 52% | 40% | 38% | 29% | 18% | |
| ε = 1, quy tắc rộng | 79% | 72% | 53% | 57% | 52% | 40% | 22% | |
| ε = 1, quy tắc hẹp | 95% | 87% | 54% | 88% | 78% | 71% | 31% | |

| Phần hơn tắt thưởng (điểm) | tắt thưởng + cảnh báo | PWR+D | warn40 | PWR |
|---|---|---|---|---|
| Tỉ lệ của kịch bản | 31 [26; 35] | 28 [16; 35] | 15 [8; 21] | −15 [−40; 0] |
| Quy tắc rộng | 21 [5; 30] | 16 [−6; 30] | 3 [−17; 15] | −19 [−52; −1] |
| Quy tắc rộng, farmer khứ hồi, arbitrageur theo phí | 18 [5; 26] | 15 [0; 26] | −7 [−20; 2] | −14 [−32; −2] |
| Quy tắc hẹp | 2 [0; 3] | −2 [−13; 3] | −22 [−23; −21] | −17 [−53; 0] |
| ε = 1, tỉ lệ của kịch bản | 32 [29; 35] | 26 [13; 35] | 12 [5; 17] | −11 [−30; 0] |
| ε = 1, quy tắc rộng | 23 [10; 29] | 15 [−8; 28] | −3 [−28; 10] | −17 [−44; −2] |
| ε = 1, quy tắc hẹp | 7 [3; 9] | −1 [−18; 8] | −35 [−40; −31] | −17 [−48; 0] |

Khoảng tin cậy trong bảng chỉ tính việc lấy mẫu vụ, chưa tính việc chọn quy tắc nhận ví.

Các bảng trên cho kẻ tấn công giữ tường đúng số giờ của vụ thật. Hình và bảng dưới đây cho họ chọn thêm việc nuôi tường cho già (mục 19), nên là bản dùng để viết kết luận. Cột PWR coi cả bức tường là của kẻ tấn công.

![Mức cắt Δ theo mức phí không vì thưởng](ket_qua/gd2/hinh_phan_khong_vi_thuong.png)

| Tỉ lệ không vì thưởng (trung bình nhóm) | tắt thưởng + cảnh báo | PWR+D | tắt thưởng | PWR |
|---|---|---|---|---|
| Lemma 4: 1% / 5% / 24% / 36% / 54% | 100 / 100 / 97 / 91 / 88 | 83 / 76 / 84 / 75 / 74 | 100 / 96 / 79 / 60 / 46 | 4 / 7 / 10 / −1 / −6 |
| ε = 1: 1% / 6% / 24% / 36% / 54% | 97 / 91 / 81 / 72 / 66 | 62 / 64 / 63 / 60 / 55 | 92 / 79 / 57 / 40 / 32 | 16 / 17 / 19 / 15 / 6 |

*(Chạy lại 29/12 với chi phí vốn của lịch thật, xem đính chính ở mục 19. Mọi LP nghe cảnh báo.)*

**Các câu viết được** (hệ số cảnh báo 4, mọi LP nghe):

- Không biện pháp nào chỉ giảm thưởng cắt Δ nhiều hơn việc bỏ thưởng. Đúng ở mọi lưới. Phải ghi rõ là Δ: theo công thức thiệt hại của Lu et al., PWR hơn bỏ thưởng 2 điểm ở bảng của bài và 15 điểm [9; 24] với ε = 1 (mục 15 giải thích vì sao). Nên trình bày như một mốc so sánh, vì trong mô hình LP theo phí thì ít thưởng hơn luôn kéo theo ít phí hơn.
- Thêm cảnh báo vào việc bỏ thưởng luôn có ích với LP chạy theo phí, và giao dịch không vì thưởng càng nhiều thì thêm được càng nhiều.
- PWR+D cắt gần như cố định, 74–84% theo Lemma 4 và 55–64% với ε = 1, còn bỏ thưởng thì giảm dần khi giao dịch không vì thưởng tăng. Theo Δ, hai đường cắt nhau quanh tỉ lệ 20% (khoảng tin cậy 12–26%): dưới mức đó thì bỏ thưởng tốt hơn, trên mức đó thì PWR+D tốt hơn. Theo thiệt hại tính cả tick cũng là 20%, còn theo công thức thiệt hại của Lu et al. thì là 27% với Lemma 4 [12; 33] và 34% với ε = 1 [19; 37]. Nếu chỉ 80% vốn LP nghe thì điểm cắt theo Δ lên 34% [23; 37] và 27% [19; 31]; nếu một nửa nghe thì trong khoảng đã đo không thấy mức nào PWR+D hơn. Các con số này nội suy giữa các nhóm trong bảng (`05_experiments/robustness/nghe_canh_bao/diem_cat_nen.py`). Câu này chỉ nói về Δ và thiệt hại; tính cả phí tường thì PWR+D kém (mục 20).
- "Tắt thưởng + cảnh báo" đứng trên cả hai ở mọi nhóm, với cả ba thước đo.
- Các câu trên đều với kẻ tấn công không tự mua khối lượng. Nếu họ tự mua thì ở mức 2% bỏ thưởng còn cắt 43–57% thay vì 89–98%, ở mức 20% còn 32–44% thay vì 57–73%, và 7–12% khi LP vào đủ ngay (mục 21).

**Sửa 25/12, vòng soát 6:** bản trước tách theo "giữ tường trên hay dưới 168 giờ". Chỗ PWR+D kém bỏ thưởng ở nhóm giữ lâu thật ra chỉ do vụ 22 (giữ 1.018 giờ). Vụ 4, 7, 8 giữ 302–367 giờ nhưng tường của họ được nạp lại nhiều lần nên không già. Thời gian giữ lại là thứ kẻ tấn công tự chọn, nên không dùng làm điều kiện được. Với hệ số cảnh báo 1,5 thì khi kẻ tấn công nuôi tường, PWR+D kém bỏ thưởng 28 điểm [19; 33] theo Lemma 4 và 11 điểm [2; 21] với ε = 1, ở tỉ lệ của kịch bản.

**Nạn nhân nắm đủ thông tin:** câu "bỏ thưởng cắt 100%" là do cách cài. Mô hình cho họ chỉ đếm khối lượng của farmer, bỏ qua giao dịch nền. Cho họ đếm cả nền thì bỏ thưởng còn cắt 79% khi nền chiếm 20% và 63% khi nền chiếm 35%, thêm cảnh báo thì 98% và 92% (8 kịch bản, 1 seed). Không viết 100% như một kết quả.

**Các câu phải bỏ:** "PWR+D hơn bỏ thưởng" nếu không ghi tỉ lệ và hệ số cảnh báo, và "chỉ biện pháp có cảnh báo mới vượt được bỏ thưởng".

**Chốt tạm:** giữ bảng chính, thêm một hình có trục ngang là tỉ lệ giao dịch không vì thưởng, đánh dấu 8 vụ thật trên trục, và viết kết luận chính theo hình đó. Không viết "cận trên", "cận dưới" hay một con số trung bình cho ngoài đời. Tóm tắt không trích riêng con số "hơn 29 điểm". 

**Giới hạn:** chỉ đo được ở 8 vụ, và đều là bể đang bị tấn công. Cờ trong code: kiểu `that_v2_2chieu_gx_nentren` (quy tắc rộng), `_nenduoi` (quy tắc hẹp), thêm `_e1` cho nạn nhân rút dần. Bảng đầy đủ: `ket_qua/gd2/doc_dau_gia_dinh.txt`.

## 18. Kẻ tấn công tự mua khối lượng

Mọi bảng ở trên ngầm cho rằng kẻ tấn công chỉ dùng khối lượng do ví cày tạo ra. Bỏ giả định đó thì các biện pháp giảm thưởng mất phần lớn tác dụng.

*(Sửa 25/12: bản đầu của mục này tính chi phí tự quay quá rẻ và ghi "−22% tới −2%". Đừng dùng các số đó.)*

**Cách đánh.** Trong lúc tường đứng, kẻ tấn công tự mua rồi bán lại ngay trong tick tường. Giá về chỗ cũ, họ chỉ mất hai lần phí, và không xin thưởng nên không luật thưởng nào chặn được. LP chạy theo phí thấy phí cao và nạp vào như thường.

**Chi phí tính theo vụ thật.** Khối lượng mỗi ngày so với cỡ tường ở 8 vụ thật lớn hơn trong mô phỏng từ 4 tới 433 lần, tùy kịch bản. Lượng LP nạp vào không đổi theo tỉ lệ này: thử nhân cả khối lượng và chi phí vốn với 20 thì Δ là 2.304 và 2.303. Chi phí quay thì tăng đúng theo tỉ lệ, nên bảng dưới đã nhân lại chi phí quay theo khối lượng thật của từng vụ.

Khối lượng cả đợt lấy từ số liệu từng giờ của 8 bể: trung bình mỗi ngày bằng 0,59–1,96 lần ngày cuối, sáu trên tám vụ từ 0,75 tới 1,07 (`ket_qua/that/phan_ung_lp/khoi_luong_ca_dot.csv`). Phí quay đã trừ phần chảy về chính tường của kẻ tấn công.

**Mức cắt Δ so với hiện nay** (hiện nay là không phòng thủ và không ai tự quay). Lưới sát thật, 30 kịch bản, 4 seed. Kẻ tấn công chọn cỡ tường, mức quay và số giờ quay có lợi nhất:

| | Kẻ tấn công được làm gì | tắt thưởng + cảnh báo | PWR+D | tắt thưởng | PWR |
|---|---|---|---|---|---|
| Lemma 4 | không tự quay | 91% | 88% | 60% | 46% |
| | tới 1 lần, chỉ được quay cả đợt | 88% | 85% | 34% | 17% |
| | tới 1 lần, chọn giờ, LP vào nhanh như vụ thật | 86% | 83% | **25%** | 12% |
| | tới 1 lần, chọn giờ, LP vào đủ ngay | 78% | 75% | 3% | −6% |
| | tới 4 lần, chọn giờ, LP vào đủ ngay | 38% | 36% | −80% | −87% |
| ε = 1 | không tự quay | 72% | 66% | 40% | 29% |
| | tới 1 lần, chỉ được quay cả đợt | 68% | 63% | 28% | 17% |
| | tới 1 lần, chọn giờ, LP vào nhanh như vụ thật | 65% | 61% | **21%** | 12% |
| | tới 1 lần, chọn giờ, LP vào đủ ngay | 57% | 54% | 6% | −1% |
| | tới 4 lần, chọn giờ, LP vào đủ ngay | 35% | 33% | −34% | −39% |

"1 lần" là bằng trần khối lượng mà thưởng trả, sinh phí gấp khoảng 1,25 lần phí mà ví cày thật sự tạo ra. "Chọn giờ" là 24 giờ cuối, 72 giờ cuối hoặc cả đợt. Số âm nghĩa là kẻ tấn công lời hơn hiện nay.

![Mức cắt Δ khi kẻ tấn công tự mua khối lượng](ket_qua/gd2/hinh_tu_quay.png)

**Vì sao có ba dòng "tới 1 lần".** Quay 24 giờ cuối rẻ hơn nhiều, nhưng chỉ có tác dụng nếu LP kịp vào. Mô phỏng cho LP vào đủ ngay. Ở vụ thật, 46% vốn của nạn nhân vào trong 24 giờ đầu từ khi có tường và 62% trong 72 giờ đầu (14 và 11 vụ có tường đủ dài). Các vụ khác nhau nhiều: khoảng tin cậy là [23; 68] và [37; 84], và riêng 7 vụ của lưới có số liệu thì là 26% và 57%, tức chậm hơn và tắt thưởng cắt được nhiều hơn: 31% và 25% thay vì 25% và 21%. Đi hết khoảng tin cậy của tốc độ thì tắt thưởng cắt 17–32% với Lemma 4 và 15–26% với ε = 1; thứ hạng các biện pháp không đổi. Tỉ lệ này chỉ đếm vị thế rộng tới 10 tick còn kẹt lúc giá sập. Dòng giữa áp hai tỉ lệ này vào phần LP nạp thêm; đây là phép ước, không phải chạy lại mô phỏng. Hai dòng còn lại là hai đầu.

**So với kẻ tấn công cũng được tự quay khi không phòng thủ**, tới 1 lần, cả ba dòng và cả hai mô hình LP: hai biện pháp có cảnh báo cắt 61–90%, tắt thưởng 21–43%, PWR 15–29%.

**Chi phí ở từng vụ thật**, nếu tự mua đúng bằng khối lượng của ví cày, chưa trừ phần phí về tường, so với phần nạn nhân có thể mất:

| Vụ | 4 | 7 | 8 | 16 | 20 | 21 | 22 | 23 |
|---|---|---|---|---|---|---|---|---|
| Quay một ngày | 5% | 38% | 1% | 1% | 32% | 9% | 1% | 17% |
| Quay cả đợt | 63% | 570% | 15% | 3% | 153% | 33% | 46% | 42% |

Ở vụ 7 và 23, trong mô phỏng tự quay không đáng tiền ở mọi trường hợp đã thử: tắt thưởng vẫn cắt nguyên như khi không ai quay.

**Ngoài đời chưa thấy ai làm.** Ví kẻ tấn công trong danh sách của Lu et al. chiếm nhiều nhất 0,5% khối lượng ở tick tường trong 24 giờ cuối (vụ 16 không có ví nào trong danh sách nên không kết luận được). Điều này dễ hiểu vì ví cày đang tạo khối lượng miễn phí cho họ. Đây là phản ứng có thể xảy ra sau khi sàn bỏ thưởng, chưa phải điều đã quan sát được.

**Các câu viết được:**

- Khi kẻ tấn công chịu tự trả tiền tạo khối lượng tới mức thưởng trả, tắt thưởng chỉ còn cắt 3–34% Δ (ước giữa 21–25%) thay vì 40–60%, còn PWR từ −6% tới 17%.
- Hai biện pháp có cảnh báo hệ số 4 vẫn cắt 54–88% trong cùng điều kiện, và hơn tắt thưởng ở mọi dòng, cả hai mô hình LP.
- Cảnh báo không phải lời giải trọn vẹn: nếu kẻ tấn công quay tới 4 lần và LP vào đủ ngay thì còn cắt 33–38%, trong khi tắt thưởng là −80% và −34%.

**Các câu không được viết:** "tự mua bằng khối lượng thưởng là đủ đưa Δ về mức ban đầu" (chỉ đúng khi LP nạp kịp trong 24 giờ), và "chi phí tự quay chỉ 4–7% Δ" (số đó ở quy mô khối lượng của mô phỏng).

**Giới hạn phải ghi:** mô phỏng không cho ai phát hiện khối lượng tự quay, nạn nhân không bị giới hạn vốn, hệ số cảnh báo 4 vẫn là giả định. Bảng chính của bài không gắn với vụ thật nào nên không tính được chi phí thật; bảng của nó ở cuối `doc_tu_quay.txt` chỉ dùng như trường hợp khối lượng rất rẻ.

**Thêm 30/12:** cho kẻ tấn công nuôi tường cùng lúc, chạy thêm quy tắc hẹp (2%) và trường hợp một nửa vốn LP nghe: bảng ở mục 21. Các số ở mục này không cho nuôi tường.

**Chốt tạm:** giữ bảng chính với kẻ tấn công không tự quay (đúng với những gì quan sát được), thêm một đoạn "kẻ tấn công thích nghi" có bảng ở trên, và mọi câu về bỏ thưởng, trần, PWR trong tóm tắt phải kèm điều kiện này. Bảng đầy đủ kèm khoảng tin cậy và từng vụ: `ket_qua/gd2/doc_tu_quay.txt`.

## 19. Kẻ tấn công nuôi tường cho già

PWR giữ lại thưởng của thanh khoản trẻ (dưới 168 giờ) và hẹp. Tường đủ già thì được trả thưởng như LP bình thường. Lưới sát thật giữ tường đúng số giờ của vụ thật nên chưa cho kẻ tấn công dùng cách này. Bảng dưới cho họ chọn thêm: dựng đủ tường trong 80 giờ đầu rồi giữ ít nhất 400 giờ (30 kịch bản, 4 seed, 18.000 lượt):

| Mức cắt Δ | tắt thưởng + cảnh báo | PWR+D | PWR+D, hệ số 1,5 | tắt thưởng | cap05 | PWR |
|---|---|---|---|---|---|---|
| Lemma 4, giữ đúng lịch thật | 91% | 88% | 64% | 60% | 58% | 46% |
| Lemma 4, được chọn nuôi tường | 91% | 78% | **31%** | 60% | 57% | **2%** |
| ε = 1, giữ đúng lịch thật | 72% | 66% | 42% | 40% | 38% | 29% |
| ε = 1, được chọn nuôi tường | 72% | 59% | **29%** | 41% | 39% | **13%** |

| PWR+D (hệ số 4) trừ tắt thưởng, khi được chọn nuôi tường | Lemma 4 | ε = 1 |
|---|---|---|
| Tỉ lệ không vì thưởng của kịch bản (34%) | +18 [12; 30] | +18 [10; 27] |
| Quy tắc rộng (20%) | +5 [−10; 14] | +4 [−18; 16] |
| Quy tắc hẹp (2%) | −20 [−23; −11] | −25 [−30; −18] |

- Bản TDSC đã viết đúng rằng PWR một mình không chặn được việc nuôi tường. Bảng này cho con số ở lưới sát thật: PWR gần như hết tác dụng, còn tắt thưởng và cap05 không đổi.
- **Con số 2% và 13% coi cả bức tường là của kẻ tấn công** (thêm sau vòng soát 7). Nếu trong tick còn thanh khoản trẻ, hẹp của người khác thì PWR vẫn giữ thưởng của phần đó. Cho phần này dày bằng tường gốc (7.200 lượt mới) thì PWR được nuôi tường còn cắt nhiều hơn, nhưng vẫn kém tắt thưởng:

| Thanh khoản trẻ của người khác dày bằng tường, được chọn nuôi tường | PWR+D | tắt thưởng | PWR | PWR trừ tắt thưởng |
|---|---|---|---|---|
| Lemma 4 | 98% | 67% | 36% | −32 [−50; −17] |
| ε = 1 | 72% | 43% | 21% | −23 [−36; −12] |

- Vụ thật nằm ở đâu giữa hai đầu này thì chưa biết. Ví trong danh sách kẻ tấn công của Lu et al. chỉ giữ 0–27% thanh khoản ở tick tường. Phần còn lại là nạn nhân (tới 49% ở vụ 8, 57% ở vụ 22) và các LP không rõ của ai. Câu đúng ở cả hai đầu: khi kẻ tấn công được chờ thì PWR một mình kém bỏ thưởng, 32–57 điểm theo Lemma 4 và 23–28 điểm với ε = 1.
- PWR+D còn đứng được là nhờ cảnh báo, vì phần giữ thưởng đã bị né. Nó kém "tắt thưởng + cảnh báo" 13 điểm ở cả hai mô hình LP ([6; 16] và [7; 18]).
- Chờ lâu không phải rào cản lớn. Bốn trong 8 vụ thật đã giữ tường từ 302 tới 1.018 giờ, và trong lúc chờ tường vẫn thu phí (mục 20). Nhưng tường thật thường được nạp lại: lúc rút chỉ vụ 4 (55%) và vụ 22 (83%) có phần lớn thanh khoản già hơn 168 giờ. Muốn né PWR thì kẻ tấn công phải đổi cách làm này. Bảng chưa trừ chi phí vốn của những giờ chờ thêm.

**Đính chính 29/12, đã chạy lại (25.200 lượt):** kiểu nuôi tường cũ đo lại chi phí vốn của LP khi tường đứng lâu hơn (lệch −15% đến +20% theo kịch bản), nên kẻ tấn công đổi lịch là đổi luôn nhóm LP. Mọi số "được chọn nuôi tường" ở trên và ở mục 17, 20, 21 giờ dùng chi phí vốn của lịch thật. Mức cắt ở bảng của mục này đổi không quá 2 điểm; ở hình mục 17 đổi không quá 3 điểm, riêng PWR ở nhóm 54% đổi 6 điểm. Không thứ hạng nào đổi.

**Chốt tạm:** mọi mức cắt Δ của PWR và PWR+D ở lưới sát thật trong bài lấy từ dòng "được chọn nuôi tường", và số của PWR phải kèm điều kiện cả bức tường là của kẻ tấn công. Khi viết PWR+D hơn tắt thưởng phải kèm hệ số cảnh báo 4, tỉ lệ giao dịch không vì thưởng trên khoảng 20% (theo Δ), và thước đo là Δ. Bảng đầy đủ: `ket_qua/gd2/doc_nuoi_tuong.txt`.

## 20. Phí mà tường thu về

Δ ở mọi bảng chỉ là phần lời do ép giá, giống cách Lu et al. đo ở vụ thật. Công thức (2) của họ còn cộng phí mà tường thu về trong lúc đứng. Trong mô phỏng khoản này nhỏ nên trước đây bỏ qua. Nhân theo khối lượng thật thì không nhỏ: bể ở vụ 4 giao dịch khoảng 2,2 tỉ USD mỗi ngày, và ở 5 trong 8 vụ phí tường ước được lớn hơn cả Δ (0,05 tới 60 lần).

| % cắt, kẻ tấn công chọn cỡ tường theo tổng lợi | tắt thưởng + cảnh báo | PWR+D | warn40 | tắt thưởng | cap05 | PWR |
|---|---|---|---|---|---|---|
| Lemma 4, phần ép giá (Δ) | 95% | 91% | 83% | 63% | 61% | 47% |
| Lemma 4, phần nạn nhân mất | 94% | 90% | 81% | 60% | 59% | 42% |
| Lemma 4, tổng lợi gồm phí | 73% | 68% | **25%** | 60% | 58% | 51% |
| ε = 1, phần ép giá (Δ) | 76% | 69% | 60% | 37% | 36% | 26% |
| ε = 1, phần nạn nhân mất | 75% | 68% | 59% | 36% | 34% | 24% |
| ε = 1, tổng lợi gồm phí | 65% | 61% | **21%** | 50% | 48% | 42% |

- **Các bảng đang có vẫn dùng được.** Cho kẻ tấn công chọn cỡ tường theo tổng lợi thì mức cắt Δ và phần nạn nhân mất đổi không quá 8 điểm và giữ nguyên thứ hạng.
- **Chỉ cảnh báo mà không giảm thưởng thì không làm kẻ tấn công nghèo đi nhiều.** Nạn nhân ít vào hơn nên tường hưởng nhiều phí hơn. Khoảng tin cậy rộng: 25% [2; 54] theo Lemma 4, 21% [2; 41] với ε = 1. Vì vậy câu về warn40 phải ghi rõ là cắt Δ và thiệt hại, không phải tổng lợi.
- **PWR+D cũng vậy khi kẻ tấn công nuôi tường** (thêm sau vòng soát 7). Bảng trên cho tường giữ đúng lịch thật. Khi được chờ, tường được trả thưởng lại, farmer giao dịch đủ và tường thu phí suốt thời gian đứng. So với kẻ tấn công cùng quyền khi không phòng thủ, PWR+D chỉ cắt 24% [2; 45] và 27% [14; 40] tổng lợi, còn tắt thưởng cắt 57% và 51%, tắt thưởng + cảnh báo 61% và 59%. Mức cắt Δ của PWR+D vẫn là 82% và 65%.
- Phí này là phí farmer trả, không phải tiền của nạn nhân, và một LP bình thường dựng cùng bức tường cũng nhận được.

**Chốt tạm:** giữ Δ như hiện tại, thêm một câu định nghĩa rằng Δ không gồm phí, và một câu về bảng này ở phần hạn chế. Chưa trừ chi phí vốn của tường; bảng này lấy tường giữ đúng lịch thật, trừ gạch đầu dòng về nuôi tường. Bảng đầy đủ: `ket_qua/gd2/doc_tong_loi.txt`.

## 21. Tỉ lệ LP nghe cảnh báo

Mô phỏng hiện cho mọi LP nghe cảnh báo, nên mọi số có cảnh báo (warn40, PWR+D, tắt thưởng + cảnh báo) là mức cao nhất. Mục này cho một phần LP không nghe. Đã chạy xong ngày 30/12 (176.400 lượt), gồm cả trường hợp kẻ tấn công tự mua khối lượng và ví to nhỏ.

**Kết quả đợt 1.** Mức cắt Δ, kẻ tấn công được chọn cỡ tường và chọn nuôi tường (%):

| Giao dịch không vì thưởng | Bỏ thưởng | Bỏ thưởng + cảnh báo: 50% / 80% / 100% vốn nghe | PWR+D: 50% / 80% / 100% vốn nghe |
|---|---|---|---|
| Tỉ lệ của kịch bản (34%), Lemma 4 | 60 | 77 / 86 / 91 | 41 / 65 / 78 |
| 34%, ε = 1 | 41 | 56 / 66 / 72 | 38 / 50 / 59 |
| Quy tắc rộng (20%), Lemma 4 | 73 | 85 / 91 / 94 | 43 / 66 / 79 |
| 20%, ε = 1 | 57 | 67 / 75 / 79 | 39 / 51 / 61 |
| Quy tắc hẹp (2%), Lemma 4 | 98 | 99 / 100 / 100 | 43 / 66 / 79 |
| 2%, ε = 1 | 89 | 92 / 94 / 95 | 41 / 55 / 64 |

Phần chênh so với bỏ thưởng, điểm %, khoảng tin cậy 95%:

| | 50% nghe | 80% nghe | 100% nghe |
|---|---|---|---|
| **PWR+D**, 34%, Lemma 4 | −19 [−24; −10] | +5 [−0,3; 16] | +18 [12; 30] |
| 34%, ε = 1 | −3 [−13; 7] | +9 [1; 17] | +18 [10; 27] |
| 20%, Lemma 4 | −31 [−48; −21] | −7 [−23; 2] | +5 [−10; 15] |
| 20%, ε = 1 | −18 [−44; −5] | −5 [−29; 7] | +4 [−18; 16] |
| 2%, Lemma 4 | −55 [−57; −51] | −32 [−35; −24] | −20 [−23; −11] |
| 2%, ε = 1 | −48 [−56; −41] | −34 [−41; −27] | −25 [−30; −18] |
| **Bỏ thưởng + cảnh báo**, 34%, Lemma 4 | +17 [15; 20] | +26 [22; 30] | +31 [27; 37] |
| 34%, ε = 1 | +15 [13; 17] | +25 [22; 27] | +31 [28; 34] |
| 20%, Lemma 4 | +11 [2; 16] | +17 [4; 24] | +21 [5; 29] |
| 20%, ε = 1 | +11 [5; 13] | +18 [8; 22] | +22 [11; 28] |
| 2%, Lemma 4 | +0,8 [0,05; 1,3] | +1,3 [0,1; 2,4] | +1,7 [0,1; 3,0] |
| 2%, ε = 1 | +3 [1; 4] | +5 [2; 7] | +6 [3; 9] |

- **"Bỏ thưởng + cảnh báo" đạt luật đọc ở cả ba mức giao dịch không vì thưởng:** cận dưới lớn hơn 0 ở cả ba mức nghe và cả hai mô hình LP. Ở mức 2%, Lemma 4, phần hơn chỉ 1–2 điểm nên không đáng nhấn mạnh.
- **PWR+D không đạt ở mức nào.** Ngưỡng nghe để nó hơn bỏ thưởng nằm giữa 50% và 80% khi giao dịch không vì thưởng là 34%, giữa 80% và 100% khi là 20% (23–33% số mẫu bootstrap không có ngưỡng nào), và không có ngưỡng khi là 2%. Mức 20% còn dựa vào một vụ: bỏ vụ 16 thì phần chênh khi mọi LP nghe đổi từ +5 thành −1 (Lemma 4) và từ +4 thành −3 (ε = 1).
- **Cùng tỉ lệ nghe thì PWR+D luôn kém "bỏ thưởng + cảnh báo"**: 36 / 21 / 13 điểm ở 34%, Lemma 4 khi 50 / 80 / 100% vốn nghe. PWR+D chỉ bằng được khi LP nghe nó nhiều hơn hẳn: 100% nghe PWR+D ngang với 50% nghe "bỏ thưởng + cảnh báo" (+1 và +3 điểm ở 34%; −6 và −6 ở 20%).
- **Nguyên nhân:** khi được nuôi tường, PWR gần như không giữ thưởng, nên PWR+D chỉ còn dựa vào cảnh báo. Ví không nghe thì không được gì che chở. Bỏ thưởng thì vẫn bảo vệ cả ví không nghe.
- **Cảnh báo mạnh hơn (hệ số 100, gần như rời hẳn)** không cứu được trường hợp một nửa vốn không nghe theo Lemma 4: PWR+D kém bỏ thưởng 9 điểm [2; 16] ở 34% và 22 điểm [11; 43] ở 20%. Với ε = 1 thì hơn 14 điểm [4; 21] ở 34%, và không phân biệt được ở 20%. Khi mọi LP nghe, hệ số 100 cắt 95–100% ở mọi mức, kể cả 2%. Vậy câu "ở mức 2% PWR+D kém bỏ thưởng" chỉ đúng với hệ số 4.
- **Nếu 4 trong 8 vụ nghe hết còn 4 vụ không nghe:** PWR+D trừ bỏ thưởng nằm trong −43 tới +4 điểm (34%, Lemma 4), tùy vụ nào nghe.
- Bảng nội suy trước khi chạy cho ngưỡng 75% / 61% ở mức 34% và 91% / 90% ở mức 20%; lưới thật ra đúng các khoảng đó.

Script: `ket_qua/gd2/doc_ti_le_nghe.py`, bảng đầy đủ `doc_ti_le_nghe.txt`.

**Cách mô phỏng**
- p là phần **vốn** của nạn nhân nghe cảnh báo, không phải số người. Ở lưới sát thật (10 ví bằng nhau), p = 0,8 là 8 ví nghe. Ví nào nghe thì rút thăm theo kịch bản và seed, giống nhau ở mọi biện pháp và cỡ tường.
- Ví không nghe thấy chi phí vốn gốc và chỉ giữ phần của mình. Không khai báo p thì kết quả trùng từng bit với bản hiện tại.
- Không mô phỏng việc người không nghe nạp bù chỗ trống. Khi các ví cùng trạng thái, nạp bù phần ρ có tổng thanh khoản mục tiêu bằng trường hợp tỉ lệ nghe là s = p(1 − ρ). Ví dụ 80% nghe, nạp bù một nửa thì như 40% nghe; nạp bù hết là s = 0, đã có trong lưới. Chưa kiểm chứng phép quy đổi này cho Δ, và chưa có số đo nào về ρ.
- Bỏ các số kiểu "nạp bù" của bản thử 25/12 (68%, 60%, 45%): cách tính đó làm thanh khoản mục tiêu tăng 1,5–4,1 lần ngay cả khi không có cảnh báo.

**Khi kẻ tấn công được tự mua khối lượng (mục 18) và được nuôi tường.** Mức cắt Δ so với hiện nay (%). Mức mua tối đa bằng trần thưởng trả:

| | Kẻ tấn công được làm gì | Bỏ thưởng | Bỏ thưởng + cảnh báo: 50 / 80 / 100% vốn nghe | PWR+D: 50 / 80 / 100% vốn nghe |
|---|---|---|---|---|
| 34%, Lemma 4 | không tự mua | 60 | 77 / 86 / 91 | 41 / 65 / 78 |
|  | chỉ được mua cả đợt | 36 | 66 / 80 / 88 | 42 / 65 / 78 |
|  | chọn giờ, LP vào nhanh như vụ thật | 28 | 59 / 77 / 86 | 32 / 58 / 74 |
|  | chọn giờ, LP vào đủ ngay | 6 | 44 / 67 / 78 | 16 / 44 / 64 |
| 34%, ε = 1 | không tự mua | 41 | 56 / 66 / 72 | 38 / 50 / 59 |
|  | chỉ được mua cả đợt | 30 | 49 / 61 / 69 | 38 / 50 / 59 |
|  | chọn giờ, LP vào nhanh như vụ thật | 22 | 44 / 57 / 66 | 34 / 47 / 57 |
|  | chọn giờ, LP vào đủ ngay | 9 | 33 / 48 / 58 | 25 / 41 / 51 |
| 20%, Lemma 4 | không tự mua | 73 | 85 / 91 / 94 | 43 / 66 / 79 |
|  | chỉ được mua cả đợt | 44 | 73 / 85 / 91 | 43 / 66 / 79 |
|  | chọn giờ, LP vào nhanh như vụ thật | 35 | 64 / 80 / 88 | 32 / 58 / 74 |
|  | chọn giờ, LP vào đủ ngay | 7 | 47 / 68 / 79 | 14 / 43 / 63 |
| 20%, ε = 1 | không tự mua | 57 | 67 / 75 / 79 | 39 / 51 / 61 |
|  | chỉ được mua cả đợt | 43 | 59 / 69 / 76 | 38 / 52 / 61 |
|  | chọn giờ, LP vào nhanh như vụ thật | 32 | 52 / 63 / 71 | 34 / 48 / 58 |
|  | chọn giờ, LP vào đủ ngay | 11 | 36 / 51 / 60 | 21 / 39 / 51 |
| 2%, Lemma 4 | không tự mua | 98 | 99 / 100 / 100 | 43 / 66 / 79 |
|  | chỉ được mua cả đợt | 54 | 80 / 90 / 95 | 43 / 66 / 79 |
|  | chọn giờ, LP vào nhanh như vụ thật | 43 | 69 / 83 / 91 | 30 / 56 / 72 |
|  | chọn giờ, LP vào đủ ngay | 8 | 48 / 69 / 81 | 7 / 37 / 57 |
| 2%, ε = 1 | không tự mua | 89 | 92 / 94 / 95 | 41 / 55 / 64 |
|  | chỉ được mua cả đợt | 57 | 71 / 79 / 84 | 39 / 55 / 64 |
|  | chọn giờ, LP vào nhanh như vụ thật | 43 | 60 / 71 / 77 | 33 / 49 / 61 |
|  | chọn giờ, LP vào đủ ngay | 12 | 36 / 52 / 61 | 20 / 38 / 51 |

Phần chênh so với bỏ thưởng, điểm %, khoảng tin cậy 95%:

| | Kẻ tấn công được làm gì | Bỏ thưởng + cảnh báo, 50% nghe | PWR+D, 50% nghe | PWR+D, 80% nghe | PWR+D, 100% nghe |
|---|---|---|---|---|---|
| 34%, Lemma 4 | không tự mua | +17 [15; 20] | −19 [−24; −10] | +5 [−0,3; 16] | +18 [12; 30] |
|  | chỉ được mua cả đợt | +30 [18; 38] | +6 [−20; 28] | +30 [5; 51] | +42 [18; 64] |
|  | chọn giờ, LP vào nhanh như vụ thật | +32 [23; 39] | +4 [−12; 18] | +30 [14; 46] | +46 [30; 62] |
|  | chọn giờ, LP vào đủ ngay | +38 [34; 41] | +9 [4; 15] | +38 [33; 43] | +58 [52; 65] |
| 34%, ε = 1 | không tự mua | +15 [13; 17] | −3 [−13; 7] | +9 [0,7; 17] | +18 [10; 27] |
|  | chỉ được mua cả đợt | +19 [14; 23] | +8 [−12; 21] | +20 [2; 34] | +30 [11; 44] |
|  | chọn giờ, LP vào nhanh như vụ thật | +21 [18; 24] | +12 [−3; 20] | +25 [12; 33] | +35 [23; 43] |
|  | chọn giờ, LP vào đủ ngay | +24 [23; 25] | +16 [9; 21] | +32 [26; 37] | +42 [38; 47] |
| 20%, Lemma 4 | không tự mua | +11 [2; 16] | −31 [−48; −21] | −7 [−23; 2] | +5 [−10; 15] |
|  | chỉ được mua cả đợt | +29 [12; 39] | −0,7 [−36; 26] | +22 [−12; 48] | +35 [0,1; 61] |
|  | chọn giờ, LP vào nhanh như vụ thật | +29 [17; 38] | −3 [−30; 16] | +23 [−2; 42] | +40 [15; 59] |
|  | chọn giờ, LP vào đủ ngay | +40 [38; 42] | +7 [−3; 12] | +36 [30; 40] | +56 [49; 61] |
| 20%, ε = 1 | không tự mua | +11 [5; 13] | −18 [−44; −5] | −5 [−29; 7] | +4 [−18; 16] |
|  | chỉ được mua cả đợt | +16 [7; 23] | −5 [−41; 16] | +8 [−26; 31] | +18 [−16; 40] |
|  | chọn giờ, LP vào nhanh như vụ thật | +20 [12; 24] | +2 [−27; 17] | +16 [−12; 30] | +27 [−0,1; 41] |
|  | chọn giờ, LP vào đủ ngay | +25 [23; 26] | +10 [−3; 20] | +28 [15; 35] | +40 [29; 48] |
| 2%, Lemma 4 | không tự mua | +0,8 [0,05; 1] | −55 [−57; −51] | −32 [−35; −24] | −20 [−23; −11] |
|  | chỉ được mua cả đợt | +25 [9; 36] | −12 [−45; 17] | +12 [−22; 41] | +24 [−9; 53] |
|  | chọn giờ, LP vào nhanh như vụ thật | +26 [14; 35] | −13 [−35; 4] | +13 [−9; 32] | +29 [6; 49] |
|  | chọn giờ, LP vào đủ ngay | +40 [36; 43] | −0,4 [−8; 7] | +29 [25; 33] | +49 [43; 55] |
| 2%, ε = 1 | không tự mua | +3 [1; 4] | −48 [−56; −41] | −34 [−41; −27] | −25 [−30; −18] |
|  | chỉ được mua cả đợt | +14 [4; 22] | −18 [−52; 10] | −3 [−37; 25] | +7 [−27; 34] |
|  | chọn giờ, LP vào nhanh như vụ thật | +17 [9; 23] | −10 [−35; 8] | +6 [−20; 25] | +18 [−8; 36] |
|  | chọn giờ, LP vào đủ ngay | +24 [23; 25] | +8 [−3; 13] | +26 [14; 32] | +39 [26; 45] |

- **"Bỏ thưởng + cảnh báo" đạt luật đọc ở cả 24 hàng**, tức cận dưới lớn hơn 0 ở cả ba mức nghe, cả hai mô hình LP, dù kẻ tấn công vừa tự mua vừa nuôi tường. Có tự mua thì nó hơn bỏ thưởng 14–40 điểm khi chỉ một nửa vốn nghe.
- **Các con số "bỏ thưởng cắt 89–98%" ở mức 2% và 57–73% ở mức 20% chỉ đúng khi không ai tự mua.** Cho tự mua thì còn 43–57% và 32–44%, và 7–12% nếu LP vào đủ ngay. Khi đó phần thêm nhờ cảnh báo không còn là 1–6 điểm (mức 2%) và 11–22 điểm (mức 20%) mà là 14–73 và 16–73 điểm.
- **PWR+D chỉ đạt luật đọc ở một trường hợp:** mức 34%, kẻ tấn công chọn giờ mua và LP vào đủ ngay. Ở mức 34%, nếu có tự mua thì chỉ cần 80% vốn nghe là PWR+D hơn bỏ thưởng; ở mức 20% và 2% thì chỉ khi LP vào đủ ngay mới rõ ở cả hai mô hình LP, hai cách còn lại dựa nhiều vào vụ 16.
- **Cùng tỉ lệ nghe, PWR+D luôn kém "bỏ thưởng + cảnh báo"** ở mọi hàng.
- Kẻ tấn công gần như không chọn vừa nuôi tường vừa mua cả đợt vì quá đắt (chỉ một kịch bản, ở mức 20%, Lemma 4). Vì vậy đổi giả định về khối lượng ở những giờ giữ thêm chỉ làm bảng đổi tối đa 0,1 điểm.

**Ví to nhỏ như vụ thật.** Thay mười ví bằng nhau bằng tỉ trọng vốn của 8 vụ (ví lớn nhất giữ 34–100% vốn nạn nhân còn kẹt lúc sập, trung vị 53%), ở mức 34%:

| Mức cắt Δ (%), ví to nhỏ / ví bằng nhau | Bỏ thưởng | Bỏ thưởng + cảnh báo: 50% / 100% nghe | PWR+D: 50% / 100% nghe |
|---|---|---|---|
| Lemma 4 | 59 / 60 | 77 / 77 và 91 / 91 | 42 / 41 và 78 / 78 |
| ε = 1 | 40 / 41 | 56 / 56 và 72 / 72 | 37 / 38 và 60 / 59 |

- Phần hơn bỏ thưởng đổi không quá 1,5 điểm ở mọi ô. "Bỏ thưởng + cảnh báo" vẫn hơn 17 điểm [15; 20] và 16 điểm [13; 17] khi một nửa vốn nghe. Giữ mười ví bằng nhau cho các bảng khác là được.
- Con số trung bình che đi khác biệt giữa từng lần tấn công. Khi một ví giữ hơn nửa vốn thì kết quả tùy ví đó có nghe không. Ở các lượt mà dưới 25% vốn nghe (Lemma 4), PWR+D chỉ cắt 15% trong khi bỏ thưởng cắt 66%; "bỏ thưởng + cảnh báo" vẫn cắt 70%. Ở các lượt trên 75% vốn nghe thì là 77%, 63% và 91%. Mỗi nhóm 18 lượt, chỉ để minh họa.
- Chỉ chạy 50% và 100%, không suy ra cho 80%.

Script: `ket_qua/gd2/doc_nghe_tu_quay.py`, `ket_qua/gd2/doc_vi_to_nho.py`.

**Lượt chạy:** 176.400 lượt ở lưới sát thật, đã xong hết. Đợt 1 (66.000 lượt, 29/12): lưới hai chiều, hệ số cảnh báo 100 và các ô nuôi tường. Đợt 2 (40.800 lượt, 30/12): tự mua khối lượng và ví to nhỏ. Đợt bù (36.000 lượt, 30/12): "bỏ thưởng + cảnh báo" và mức 80% vốn nghe khi có tự mua, hai chỗ đợt 2 thiếu; thêm 33.600 lượt tự mua ở mức 20%. Kẻ tấn công chọn lại cỡ tường và lịch tường cho từng ô.

**Sai số làm tròn:** một số ít lượt nhạy với chữ số cuối cùng, nên máy Windows và máy Linux ra khác nhau, nhiều nhất cỡ 0,01% Δ trong các lượt đã so (thử cố ý chỉnh chữ số cuối của một tham số thì có lượt đổi 0,7%). Hai lần chạy trên máy Linux thì trùng tới 14 chữ số. Tính lại hai ô 30 kịch bản trên máy Windows thì tổng Δ trùng tới hai số lẻ, nên không ảnh hưởng tới bảng.

**Luật đọc kết quả, định trước khi chạy lưới (đã xem bản thử và bảng nội suy; sửa 29/12 sau khi Codex phản biện)**
- Chỉ viết "X cắt nhiều hơn bỏ thưởng" khi cận dưới khoảng tin cậy 95% của phần chênh Δ lớn hơn 0 ở cả s = 1, 0,8 và 0,5, theo cả Lemma 4 và ε = 1. Xét riêng từng mức giao dịch không vì thưởng và chỉ viết cho mức đạt. Câu đó luôn kèm: "nếu LP nghe và người khác không nạp bù", hệ số 4, và tỉ lệ giao dịch không vì thưởng.
- Không đạt thì không xếp hạng, chỉ báo hai mốc đã chạy kẹp s* (tỉ lệ nghe nhỏ nhất mà từ đó trở lên PWR+D hơn bỏ thưởng), không ngoại suy, kèm tỉ lệ mẫu bootstrap không có ngưỡng. Mức cắt không tăng đều theo s thì báo từng mốc.
- Báo thêm kết quả khi bỏ từng vụ, khi chỉ đo trên seed 3, và khi 4 trong 8 vụ nghe hết còn 4 vụ không nghe.
- PWR+D và "tắt thưởng + cảnh báo" không nhất thiết có cùng tỉ lệ nghe, nên báo bảng 4 × 4 các cặp s = 0; 0,5; 0,8; 1.
- Kẻ tấn công được chọn cả cỡ tường lẫn việc nuôi tường như nhau ở mọi biện pháp được so sánh và ở trường hợp không phòng thủ (cột "cùng quyền").

**Câu trong bài phải sửa:** bảng chính ghi "every LP heeds (upper bound)"; tóm tắt nêu điều kiện này; Theorem 2(d), mệnh đề PLD ý (d) và chứng minh thêm "every victim heeds"; thêm một bảng độ nhạy hai chiều (tỉ lệ nghe × giao dịch không vì thưởng) và một câu hạn chế.

**Chốt tạm:** viết được "bỏ thưởng + cảnh báo cắt nhiều hơn bỏ thưởng, kể cả khi chỉ một nửa vốn LP nghe và kẻ tấn công được tự mua khối lượng, nuôi tường", kèm hệ số 4, tỉ lệ giao dịch không vì thưởng và điều kiện người khác không nạp bù. Không viết "PWR+D hơn bỏ thưởng", chỉ báo các khoảng ngưỡng ở trên. Khi nói bỏ thưởng cắt 89–98% ở mức 2% hay 57–73% ở mức 20% thì phải ghi "nếu không ai tự mua khối lượng". Bảng chính một nạn nhân giữ nguyên, không chạy tỉ lệ nghe ở giữa.

## 22. Khối tường cũ

Bài có một đoạn (RQ2, 9 khóa `*Old*`) về bể đã có sẵn tường cũ ở đúng tick mà kẻ tấn công nhắm tới. Khi đó tường mới chỉ chiếm k = 1 − 1/r của tick, PWR chỉ giảm bớt thưởng chứ chưa làm farmer dừng (farmer dừng khi k > 0,6). Đã chạy 30/12: 30 kịch bản × 6 mức r × 2 kiểu nền × 5 seed, 7.200 lượt.

| Mức cắt Δ, nạn nhân chạy theo phí | r | PWR | PWR+D | PWR+D khi giấu tồn kho |
|---|---|---|---|---|
| Tường cũ gọn trong một tick, xung quanh mỏng | mọi r | 37% [28; 47] | 100% | 100% |
| Tường cũ nằm giữa vùng dày (q = 50) | mọi r | 35% [27; 44] | 50% [40; 59] | 35% [27; 44] |
| | 1,2 tới 1,9 | 16–35% | bằng PWR | bằng PWR |
| | 2,2 và 2,8 | 38% và 67% | 100% | 38% và 67% |

- **Vì sao hai kiểu nền khác hẳn nhau.** Bộ dò có ba nhánh. Khi xung quanh mỏng, tick tường dày gấp hơn 100 lần chung quanh nên nhánh q báo, giấu tồn kho cũng vô ích. Khi xung quanh dày thì nhánh q im, chỉ còn nhánh tồn kho, và nhánh này đòi tường mới ít nhất bằng tường cũ (tức r ≥ 2). Ví dụ r = 1,9: tường mới bằng 0,9 lần tường cũ, không nhánh nào báo, PWR+D chỉ còn bằng PWR.
- **PWR cắt được hay không tùy kịch bản, không cắt đều.** Ở r = 2,8, trong 30 kịch bản có 19 cái nạn nhân bỏ hẳn và 10 cái vẫn vào như cũ, vì phí từ giao dịch không vì thưởng đã đủ kéo họ.
- **8 vụ thật không có tình huống này.** Lúc dựng, tường mới chiếm ít nhất 96% thanh khoản của tick, và 201 tick quanh đó gần như trống. Tỉ số r = 1,01–2,86 đo ở 14 vụ là so với thanh khoản đang hoạt động, tường cũ thường ở tick khác. Vì vậy đây là phép thử xấu giả định. Kiểu "xung quanh mỏng" gần dữ liệu hơn; q = 50 là mức Đức đặt để nhánh q im, không đo từ vụ nào.
- **Chọn 30 kịch bản thay cho 6.** Bản cũ ghép mỗi kịch bản với một mức r nên không tách được tác dụng của r. Điều kiện `nOldScen <= 6` phải sửa.

**Câu trong bài phải sửa:** "PWR+D cắt X%, chủ yếu nhờ nhánh tồn kho" chỉ đúng ở kiểu nền dày và khi r ≥ 2; "giấu tồn kho thì PWR+D gần bằng PWR" cũng chỉ đúng ở kiểu nền dày. Phần thiết kế nên nói thẳng khoảng hở: bể dày và tường mới nhỏ hơn tường cũ thì bộ dò không báo.

**Chốt tạm:** in cả hai kiểu nền, nói trước là tình huống giả định, và nêu khoảng hở r < 2. Bảng đầy đủ: `ket_qua/gd2/doc_tuong_cu.txt`.

## Ghi vào phần hạn chế, không cần họp

- Δ và thiệt hại nạn nhân gần như là một phép đo (gộp mọi lượt chạy trong từng lưới thì tương quan là 0,85–0,90 theo công thức Lu và 0,96–0,99 theo `lossTick`), nên không viết hai cột này như hai bằng chứng độc lập.
- Ở 6 trong 8 vụ, phần lớn bức tường thuộc về ví không nằm trong danh sách kẻ tấn công của Lu et al. Mô phỏng gộp cả tường cho một kẻ tấn công.
- Mô phỏng chỉ có một pool, nên farmer không thể bỏ sang pool khác khi PWR trừ thưởng.
- Giá sàn c_A = 0,5 dùng chung cho 30 kịch bản. Gán theo từng vụ thì mức cắt trong một vụ đổi không quá 3 điểm.

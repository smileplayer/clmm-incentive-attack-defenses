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
| 14 | Câu "PWR gần như không mất khối lượng ở bể thường" (mới 25/12) | Bỏ câu này. Mô phỏng cho từ 7% tới 85% tùy giả định; chỉ E4 trả lời được | **Hưng**, cả nhóm |
| 15 | Bảng 2 của bài đo ở cỡ tường nào (mới 25/12) | Kẻ tấn công tự chọn cỡ tường; bỏ câu "chỉ PWR đạt mức an toàn" | Cả nhóm |
| 16 | Farmer và arbitrageur sát thật hơn (mới 25/12) | Giữ bảng chính, thêm bảng độ nhạy; bỏ câu "warn40 hơn bỏ thưởng" | Cả nhóm |
| 17 | Bao nhiêu giao dịch không vì thưởng (mới 25/12, quan trọng nhất) | Kết luận chính viết theo tỉ lệ này; bỏ câu "cảnh báo luôn hơn bỏ thưởng" | Cả nhóm |

**Cần trả lời sớm nhất:** mục 9 (Hoàng, trước khi chạy E3) và mục 5 (Hưng, trước HU4). Mục 14 chờ khóa `ynCtrlWeekTen` của Hưng ở E4. Hưng đã lưu cả hai cách đo w ở HU3 nên không phải tải lại gì.

## 1. Câu "PWR hơn cap05"

Mức cắt Δ (phần lợi kẻ tấn công có thêm), nạn nhân chạy theo phí, theo cách tính ở mục 9:

| | PWR+D | tắt thưởng + cảnh báo | warn40 | tắt thưởng | cap05 | PWR |
|---|---|---|---|---|---|---|
| Bảng của bài, 30 kịch bản | 90% | 90% | 82% | 60% | 58% | 60% |
| Lưới tác nhân sát thật, 30 kịch bản | 88% | 91% | 76% | 60% | 58% | 46% |

Cảnh báo ở bảng này có hệ số 4 (LP coi chi phí vốn cao gấp 4 lần).

- **PWR một mình không hơn việc bỏ hẳn thưởng.** Ở bảng của bài hai cách ngang nhau. So với cap05, PWR hơn 1,5 điểm về Δ [0,9; 2,0] ở bảng của bài và kém 12 điểm [−38; 2] ở lưới sát thật. Câu nên viết là "không hơn", chưa đủ để viết "kém".
- **Khi farmer khứ hồi và arbitrageur chỉ giao dịch phần có lời sau phí, PWR kém việc bỏ thưởng 11 điểm [7; 17] và kém cap05 8 điểm [4; 13]** ở bảng của bài (mới 25/12, mục 16).
- **Mức thưởng càng cao thì PWR càng yếu** (mới 25/12, lưới sát thật, 4 seed). Thưởng bằng 3, 5, 8 lần phí thì PWR cắt 53, 46, 36%, còn cap05 đứng yên ở 58%. Ở mức 8 PWR kém cap05 22 điểm [−48; −1], khoảng tin cậy chỉ vừa đủ không chứa 0.
- **Câu "không hơn" đứng vững khi đổi từng giả định về tác nhân** (mới 25/12: giao dịch nền ×0,3, bot dày, nạn nhân cạnh tranh, tường dựng sớm). Riêng tường dựng sớm, PWR chỉ còn 30%, kém cap05 27 điểm [−53; −3], vì tường đứng đủ lâu thì được trả thưởng như LP bình thường. Bốn lưới còn lại (kể cả lưới gốc), bỏ vụ 22 thì PWR ngang cap05.
- **PWR+D cũng không cắt nhiều hơn "tắt thưởng + cảnh báo".** Phần chênh là −0,1 điểm [−0,2; 0,0] ở bảng của bài và −3,4 điểm [−10,2; 0,0] ở lưới sát thật. Vậy lợi thế của PWR+D, nếu có, là vẫn trả thưởng cho khối lượng do thanh khoản già hoặc rộng khớp. Bài không được viết là PWR+D bảo vệ tốt hơn.
- **Phần thưởng giữ lại được bao nhiêu thì chưa biết**, phải chờ E4 của Hưng (`rewLostBenign`). Điều kiện đã có sẵn trong `claims.yaml` là mất dưới 20%. Nếu E4 cho thấy PWR giữ lại phần lớn thưởng của farmer bình thường và cờ gần như luôn bật, thì PWR+D thực chất là "bỏ thưởng + cảnh báo". Khi đó kết luận chính đổi thành câu ở mục 17: cảnh báo chỉ thêm được phần do giao dịch không vì thưởng để lại.

## 2. Lưới tác nhân sát thật

Lưới mới có nạn nhân nhiều ví, tường vào ra như thật, bot tạo lập thị trường và độ trễ xả. Giữ bảng 30 kịch bản làm bảng chính và đặt lưới này thành bảng thứ hai. Kết luận viết được:

- **"Tắt thưởng + cảnh báo" không kém "tắt thưởng" ở dòng nào, nhưng hơn bao nhiêu thì tùy lượng giao dịch không vì thưởng** (sửa 25/12, mục 17). Theo tỉ lệ của kịch bản thì hơn 23–34 điểm. Theo tỉ lệ đo ở 8 vụ thật thì hơn 2–21 điểm. PWR+D cũng vậy: 18–33 điểm theo kịch bản, còn −2 tới 16 điểm theo số đo, và khoảng tin cậy chứa hoặc chạm 0.
- **warn40 một mình thì không viết được là hơn tắt thưởng** (sửa 25/12). Phần hơn 15–21 điểm co còn 6–10 điểm ở mục 16, có chỗ khoảng tin cậy chứa 0. Nó cũng đổi dấu theo lượng giao dịch không vì thưởng: tắt thưởng cắt 43 / 63 / 81% khi trần thưởng Q là 12.000 / 24.000 / 48.000, còn warn40 đứng ở 75–77%. Ở 4 trên 8 bể thật, giao dịch không vì thưởng chiếm dưới 9% (cận trên), tức nghiêng về phía tắt thưởng hơn.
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

- **Giá trôi hay yên.** Bản đang dùng cho giá trôi khoảng 20 tick mỗi giờ trước khi có tường, nên LP một tick chỉ nằm trong khoảng giá 0,6% số giờ. Ở 6 trên 8 bể thật, 48 giờ trước khi dựng tường, giá đứng nguyên một tick 83–98% số giờ. Khi giá yên, LP đó là thanh khoản trẻ và hẹp ngay tại tick đang giao dịch, nên PWR giữ gần hết thưởng của giao dịch bình thường.
- **Farmer chịu trượt giá hay khứ hồi:** xem mục 16.
- **Nền trẻ hay già.** Cho 30% nền là vị thế trẻ và hẹp thì PWR mất 47%, 36%, 92% và 47% ở bốn dòng trên. Ở 8 bể thật phần này là 100% ở vụ 4, 16, 20, 21; 81% ở vụ 7; 51% ở vụ 8; và 0% ở vụ 22, 23 (tick gần như trống).

Đây là bể đang có chiến dịch thưởng nên chưa chắc đại diện cho bể thường. Số đáng tin phải đến từ bể đối chứng của Hưng.

**Cảnh báo cũng có giá, trước giờ bảng chi phí không đo.** Khi giá yên, warn40 và PWR+D làm LP chạy theo phí rút 53% thanh khoản ở tick đang giao dịch; PWR và cap05 chỉ 3% (30 kịch bản, 1 seed).

**Chốt tạm (ba agent phản biện độc lập đều đồng ý đổi thước):**

- Bỏ câu "PWR gần như không tốn khối lượng" khỏi tóm tắt, mở đầu, RQ1, RQ2, kết luận, highlights và thư gửi. Không in riêng con số 7%; nếu in thì in cả bốn dòng.
- Viết kèm chữ "trung bình lưới": cap05 mất 78–95%, PWR mất 7–85%. Từng kịch bản thì rộng hơn: cap05 thấp nhất 59% (trung bình 65% ở mức Q = 48.000), PWR cao nhất 100% khi nền toàn vị thế trẻ và hẹp.
- PWR+D không tốn hơn PWR quá 2 điểm ở cả bốn dòng.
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
- **"Muốn an toàn phải cắt khối lượng mà chương trình muốn tạo ra".** Trần động mất 5–52% khối lượng do thưởng tạo ra tùy giả định ở mục 14 và cắt 47% Δ, còn PWR mất 7–85%.
- **"Với nạn nhân nắm đủ thông tin, mọi biện pháp trừ trả trễ, phạt và phí theo độ rộng đều xóa Δ".** Khi tự chọn cỡ tường thì cap50 cắt 47%, dyncap và warn40 73%, cap05 95%. Chỉ PWR và bỏ thưởng đạt 100%.
- **"Giá sập sâu hơn là tác dụng phụ riêng của cảnh báo và PWR".** Không phòng thủ sập 34%, cap50 39%, PWR 43%, cap05 và bỏ thưởng 44%, warn40 48%. Biện pháp nào cắt được nhiều cũng làm giá sập sâu hơn.
- **"Muốn né phải chuẩn bị trước một tháng".** Con số này lấy từ k = 0,99. Ở thưởng 5 lần phí, tường chỉ cần chiếm 60% tick là đã kéo được farmer, và ở mức đó không cần dựng dần ngày nào. Liên quan mục 12.
- **Đường biên chung một ρ\*** chỉ đạt R² 0,50. Dùng ρ* riêng từng kịch bản thì 0,94.

**Cột thiệt hại phải đổi thước khi dùng cỡ tường tự chọn** (mới 25/12). Cột đang dùng so với việc giữ token đã nạp. Với PWR, farmer dừng đúng mép dưới tick tường nên nạn nhân nạp toàn token0; token0 mất giá thì giữ hay nạp cũng mất như nhau, nên thiệt hại ghi gần 0 dù thanh khoản kẹt vẫn y như khi bỏ thưởng. Cột mới (`lossTick`) lấy thanh khoản kẹt lúc rút nhân với phần mất khi đổi trọn tick: PWR cắt 56% thiệt hại thay vì 68%, ngang bỏ thưởng (54%). Ở cỡ tường cố định hai cột bằng nhau nên bảng hiện tại không sai.

Vì câu về chi phí ở mục 14 cũng phải bỏ, PWR đứng một mình không còn lợi thế nào so với bỏ hẳn thưởng (chênh −0,4 điểm [−0,8; 0,0]). Bài vẫn còn kết quả dùng được: không luật thưởng nào đã thử hơn được việc bỏ thưởng, và cảnh báo chỉ thêm được phần do giao dịch không vì thưởng để lại (mục 17). Khi đó tiêu đề, tóm tắt và highlights phải thôi giới thiệu PWR như lời giải.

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

Agent soát vòng hai chỉ ra chỗ này, mình đã kiểm và quét lại 16.200 lượt. Đây là tham số quyết định câu kết luận chính.

**Vì sao quan trọng.** Bỏ thưởng chỉ xóa được phần phí do thưởng tạo ra. Phần phí còn lại vẫn kéo LP vào, và cảnh báo có ích đúng ở phần đó. Trong mô hình của Lu et al., khối lượng bằng đúng Q nên phần còn lại bằng 0 và bỏ thưởng xóa hết tấn công.

**Lưới của mình đặt cao hơn ngoài đời.** Phí trong tick tường còn lại khi bỏ thưởng:

| Vụ | 4 | 7 | 8 | 16 | 20 | 21 | 22 | 23 | Trung bình |
|---|---|---|---|---|---|---|---|---|---|
| Lưới sát thật đang dùng | 28% | 30% | 36% | 30% | 24% | 50% | 31% | 40% | 34% |
| Đo ở vụ thật, cận trên | 5,6% | 32% | 37% | 41% | 34% | 4,3% | 8,7% | 0,4% | 20% |
| Đo ở vụ thật, cận dưới | 0,5% | 7,3% | 5,8% | 1,6% | 0,6% | 0,4% | 2,0% | 0,2% | 2,3% |

Cận trên tính mọi giao dịch không phải của ví cày, gồm cả bot chênh lệch giá. Cận dưới chỉ tính ví giao dịch một chiều. Số đo lấy trong 24 giờ trước lúc rút tường. Ở bảng của bài, tỉ lệ này là 54 / 35 / 21% theo Q = 12.000 / 24.000 / 48.000.

**Lưới sát thật chạy lại với tỉ lệ đo từng vụ** (30 kịch bản, 4 seed, kẻ tấn công tự chọn cỡ tường):

| Mức cắt Δ | tắt thưởng + cảnh báo | PWR+D | warn40 | tắt thưởng | cap05 | PWR | cap50 | delay168 |
|---|---|---|---|---|---|---|---|---|
| Tỉ lệ của kịch bản | 91% | 88% | 76% | 60% | 58% | 46% | 31% | 16% |
| Cận trên | 94% | 90% | 76% | 73% | 72% | 54% | 39% | 17% |
| Cận trên, farmer khứ hồi, arbitrageur theo phí | 95% | 92% | 71% | 77% | 73% | 63% | 18% | 2% |
| Cận dưới | 100% | 96% | 76% | 98% | 96% | 81% | 46% | 21% |

| Phần hơn tắt thưởng (điểm) | tắt thưởng + cảnh báo | PWR+D | warn40 | PWR |
|---|---|---|---|---|
| Tỉ lệ của kịch bản | 31 [26; 35] | 28 [16; 35] | 15 [8; 21] | −15 [−40; 0] |
| Cận trên | 21 [5; 30] | 16 [−6; 30] | 3 [−17; 15] | −19 [−52; −1] |
| Cận trên, farmer khứ hồi, arbitrageur theo phí | 18 [5; 26] | 15 [0; 26] | −7 [−20; 2] | −14 [−32; −2] |
| Cận dưới | 2 [0; 3] | −2 [−13; 3] | −22 [−23; −21] | −17 [−53; 0] |

**Quy tắc ngắn:** ở mọi lưới đã chạy theo Lemma 4, "tắt thưởng + cảnh báo" hơn "tắt thưởng" khoảng 0,65–0,9 lần tỉ lệ này. Ví dụ tỉ lệ 35% thì hơn khoảng 27 điểm, tỉ lệ 5% thì hơn 3–5 điểm. Riêng lưới sát thật có arbitrageur theo phí thì hệ số là 1,05–1,25.

**Các câu còn viết được:**

- Không biện pháp nào chỉ giảm thưởng hơn được việc bỏ thưởng. Đúng ở mọi lưới. Nên trình bày như một mốc so sánh, vì trong mô hình LP theo phí thì ít thưởng hơn luôn kéo theo ít phí hơn.
- Bỏ thưởng cắt 60–98% Δ ở lưới sát thật; theo tỉ lệ đo được thì 73–98%.
- Cảnh báo chỉ thêm được phần mà giao dịch không vì thưởng để lại, nên đáng làm khi phần này lớn.

**Các câu phải bỏ:** "PWR+D hơn bỏ thưởng" nếu không ghi điều kiện, và "chỉ biện pháp có cảnh báo mới vượt được bỏ thưởng".

**Chốt tạm:** giữ bảng chính, thêm một hình có trục ngang là tỉ lệ giao dịch không vì thưởng, tô vùng đo được 0–41%, và viết kết luận chính theo hình đó. Tóm tắt không trích riêng con số "hơn 29 điểm". Đường cho PWR+D và warn40 cũng nằm trong hình này.

**Giới hạn:** chỉ đo được ở 8 vụ, và đều là bể đang bị tấn công. Cờ trong code: kiểu `that_v2_2chieu_gx_nentren`, `_nenduoi`. Bảng đầy đủ: `ket_qua/gd2/doc_dau_gia_dinh.txt`.

## Ghi vào phần hạn chế, không cần họp

- Δ và thiệt hại nạn nhân gần như là một phép đo (tương quan 0,98), nên không viết hai cột này như hai bằng chứng độc lập.
- Ở 6 trong 8 vụ, phần lớn bức tường thuộc về ví không nằm trong danh sách kẻ tấn công của Lu et al. Mô phỏng gộp cả tường cho một kẻ tấn công.
- Mô phỏng chỉ có một pool, nên farmer không thể bỏ sang pool khác khi PWR trừ thưởng.
- Giá sàn c_A = 0,5 dùng chung cho 30 kịch bản. Gán theo từng vụ thì mức cắt trong một vụ đổi không quá 3 điểm.

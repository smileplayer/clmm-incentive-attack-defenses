# Nhắc nhóm, 23/12/2026 (cập nhật 25/12)

Đọc cùng `NHAC_NHOM_20_12.md`. File này thêm một lưới có tác nhân sát thật hơn, thay số 8 vụ thật, và ghi việc cần Hoàng, Hưng làm. **Lấy code mới nhất của nhánh `journal` trước khi chạy bất cứ thứ gì.** Bản 23/12 sửa lỗi nhận vai nạn nhân, bản 24/12 sửa số đo của 8 vụ thật (mục E7 bên dưới).

> **Tối 24/12:** 12 mục của `HOP_NHOM_can_chot_23_12.md` đã chốt tạm. Mục 3 và 9 chờ Hoàng, mục 4 và 5 chờ Hưng xác nhận. Việc của từng người ở cuối file này đã viết lại theo các quyết định đó.
>
> **25/12:** thêm mục 13 vào file đó: số phần trăm phụ thuộc mô hình LP của Lu et al., thứ hạng thì không (bảng "nạn nhân không theo Lemma 4" bên dưới). Simulator chạy nhanh hơn 1,3–1,85 lần, kết quả không đổi; lấy code mới của nhánh `journal`.
>
> **25/12, sáng:** thêm mục 14 (khối lượng mất ở bể thường) và mục 15 (Bảng 2 đo ở cỡ tường nào). Mục 15 kéo theo sáu câu phải sửa trong bản TDSC, gồm câu "chỉ PWR đạt mức an toàn". Mục 16: farmer và arbitrageur sát thật hơn, kéo theo việc bỏ câu "warn40 hơn bỏ thưởng". **Mục 17 là mục cần bàn nhất:** PWR+D chỉ hơn việc bỏ thưởng khi giao dịch không vì thưởng chiếm trên khoảng 20% (theo Δ; bản sáng 25/12 ghi 10%). Ngoài đời tỉ lệ này trung bình 2–45% tùy cách nhận ví cày, nên bài phải viết kết luận theo tỉ lệ đó, kèm một hình.
>
> **25/12, chiều: đọc mục 19 trước, rồi 17, 18, 20.** Mục 19: kẻ tấn công chỉ cần chờ tường già hơn 168 giờ thì PWR một mình kém tắt thưởng rõ rệt: còn cắt 2–12% Δ ở lưới sát thật nếu cả bức tường là của họ, 21–38% nếu trong tick còn nhiều thanh khoản trẻ của người khác. PWR+D còn 59–78% nhờ cảnh báo, tắt thưởng không đổi. Mục 17: PWR+D và tắt thưởng ngang nhau quanh mức 20% giao dịch không vì thưởng; "tắt thưởng + cảnh báo" đứng trên cả hai ở mọi mức. Mục 18: kẻ tấn công tự mua khối lượng thì tắt thưởng chỉ còn cắt 3–34%, hai biện pháp có cảnh báo còn 54–88%. Mục 20: Δ không gồm phí mà tường thu về; gồm vào thì chỉ cảnh báo còn cắt 21–25%, PWR+D 24–26% khi kẻ tấn công nuôi tường. Các bản mục 17, 18 đẩy lên trước 14 giờ ngày 25/12 đã được sửa, đừng dùng số cũ. Mục 12 cũng vừa sửa: con số "nền dày 0,5–7 lần tường trước khi dựng" đo nhầm tick. Đo lại lúc tường dựng xong thì chỉ vụ 4, 20 và 22 có các ví dựng tường chiếm từ 99% tick; vụ 7 và 23 chỉ 14% và 28%.
>
> **Hoàng:** cờ chạy E3 ở mục 9 giữ nguyên, không phải chạy lại gì. **Hưng:** mục 14 nhờ đo thêm hai số ở bể đối chứng (số giờ giá đứng nguyên một tick, phần thanh khoản trẻ và hẹp ở tick đang giao dịch).

## Cả nhóm: lưới tác nhân sát thật

> Bản 24/12: bảng mức cắt chính và bảng "đổi từng giả định về tác nhân" dưới đây đã chạy lại với số đo sửa của vụ 7, 16, 21, 22, 23.

Bảng 30 kịch bản trong bài (`ket_qua/gd2/doc_F_at.txt`) chưa đổi, nhưng cột Δ của nó đang bị tính cao (mục "Bảng trong bài" bên dưới). Lưới mới dùng cùng 30 kịch bản nhưng đổi các chỗ sau theo số đo trên chuỗi:

| Phần | Bảng trong bài | Lưới mới |
|---|---|---|
| Nạn nhân | 1 ví | 10 ví chia nhau cùng mức nạp; nếu giá chưa sập ngay khi tường rút thì mỗi ví có 25% khả năng nhận ra và thoát |
| Tường | dựng 2 lần, đứng yên 96–120 giờ | nạp, rút, nạp lại đúng từng mảnh của 8 vụ thật, giữ 93–1.018 giờ |
| LP khác | nền tĩnh | thêm bot tạo lập thị trường, nạp lại mỗi giờ, cỡ 0,1 tường; 48 giờ trước khi dựng tường và những giờ giá nằm ngoài tick tường (vụ 16, 23) thì dày đúng như đo trên chuỗi |
| Tỉ lệ nạn nhân/tường | tham số k của kịch bản | đo ở từng vụ (0,03–2,5): lúc tường rút, riêng vụ 22 lúc giá rời hẳn tick |
| Xả | ngay sau khi rút | trễ như từng vụ (0 giờ ở bảy vụ, 331 giờ ở vụ 22) |

Đường tường dựng lại theo mã vị thế NFT, khớp thanh khoản ghi trong swap ở cả 7 vụ có swap để so. 8 vụ dùng được là 4, 7, 8, 16, 20, 21, 22, 23. Các vụ còn lại không dùng vì lúc giá rời tick không còn tường, hoặc không còn ai kẹt.

Nạn nhân là LP còn vị thế ở tick tường khi giá rời tick, trùng danh sách `victims_oot` của Lu et al. ở cả 8 vụ. Bài gốc còn một mốc muộn hơn, lúc giá thủng (`victims_tb`). Hai mốc chỉ khác nhiều ở vụ 16, nên có thêm lưới độ nhạy theo mốc sau.

Mức cắt khi kẻ tấn công tự chọn cỡ tường (30 kịch bản, 4 seed, nạn nhân chạy theo phí; khoảng 95% lấy mẫu lại theo vụ):

| Biện pháp | Δ [95%] | Thiệt hại nạn nhân [95%] | Δ theo σ/phí = 2 / 4 / 8 |
|---|---|---|---|
| PWR+D | **86%** [79; 93] | 86% [78; 91] | 90 / 88 / 81 |
| warn40 | **72%** [69; 75] | 69% [66; 73] | 72 / 72 / 71 |
| tắt hẳn thưởng (mốc so) | **66%** [61; 74] | 64% [57; 71] | 62 / 66 / 69 |
| cap05 | **64%** [58; 71] | 62% [55; 69] | 60 / 63 / 67 |
| PWR | **43%** [23; 61] | 40% [20; 56] | 56 / 39 / 37 |
| cap50 | **34%** [31; 38] | 32% [28; 36] | 32 / 35 / 35 |
| dyncap | **19%** [5; 40] | 18% [3; 40] | 13 / 11 / 32 |
| delay168 | **18%** [12; 24] | 18% [12; 24] | 60 / 0 / 2 |

σ thật ước khoảng 5 lần phí. Bảng đầy đủ: `ket_qua/gd2/doc_tn_that_v2.txt` (`doc_tn_that.txt` là bản 23/12). So với bản 23/12, dyncap giảm từ 29% xuống 19%, PWR từ 46% xuống 43%, sáu dòng còn lại lệch không quá 1 điểm.

- **PWR một mình không hơn cap05.** Ở bảng trong bài PWR hơn 2 điểm về Δ và 6 điểm về thiệt hại. Ở lưới này PWR kém cap05 21 điểm [−47; 0] về Δ. PWR vẫn cắt nhiều hơn ở 19/30 kịch bản, nhưng thua ở các vụ giữ tường lâu: vụ 4 (43% so với 71%), vụ 8 (34% so với 61%) và nhất là vụ 22 (0% so với 73%), nơi 83% tường đã già hơn 168 giờ lúc rút. Trong bài không nên viết "PWR hơn cap05".
- **Mức chênh PWR so với cap05 dựa nhiều vào vụ 22.** Bỏ vụ này thì PWR 52%, cap05 61%, tức kém khoảng 9 điểm thay vì 21. Bỏ từng vụ khác thì PWR vẫn kém 19–31 điểm. Thứ hạng của hai biện pháp không đổi ở lần bỏ nào.
- **PWR+D dẫn đầu ở mọi mức trợ cấp, nhưng dựa nhiều vào cảnh báo.** Kết quả này giả định nạn nhân nghe cảnh báo với hệ số 4. Với hệ số 1,5 thì PWR+D còn 61%, dưới mức tắt hẳn thưởng, và cảnh báo thường còn 29%.
- **delay168 chỉ cắt được khi trợ cấp thấp.** Không nên trích riêng số gộp 18%.
- **dyncap chỉ có tác dụng ở vụ 22 (61%) và vụ 23 (49%)**, còn lại là 14% ở vụ 16 và 0–4% ở năm vụ kia. Bỏ vụ 22 thì còn 10%.
- Thiếu tường thì kẻ tấn công vẫn giữ được 56% Δ (tường bằng 1% cỡ gốc). Tức là tường giải thích khoảng 44% phần lợi trong mô phỏng.

**Độ nhạy: farmer trả phí cả lượt mua lẫn lượt bán lại** (mục 9 của file cần chốt). Cùng 30 kịch bản, 4 seed, thưởng 5 lần phí ở mọi kịch bản, tức 2,5 lần chi phí thật của farmer:

| Biện pháp | Δ, một lượt (bảng trên) | Δ, hai lượt [95%] |
|---|---|---|
| PWR+D | 86% | 87% [79; 94] |
| warn40 | 72% | 71% [69; 74] |
| tắt hẳn thưởng | 66% | 66% [61; 73] |
| cap05 | 64% | 63% [58; 71] |
| PWR | 43% | **50%** [29; 66] |
| cap50 | 34% | 34% [31; 37] |
| dyncap | 19% | 20% [5; 40] |
| delay168 | 18% | 18% [11; 31] |

Chỉ PWR đổi đáng kể, vì farmer có lãi mỏng hơn nên bỏ cuộc sớm hơn khi bị trừ thưởng. PWR vẫn kém cap05 13 điểm [−41; 2], nhưng bỏ vụ 22 thì hai biện pháp ngang nhau (61%). Bảng đầy đủ: `ket_qua/gd2/doc_tn_that_v2_2chieu.txt`.

**Chỗ lệch ở giờ xả, tìm ra sáng 24/12.** Trong mỗi giờ farmer mô phỏng chỉ mua, đẩy giá lên trong tick, tới cuối giờ giá mới được kéo về. Kẻ tấn công lại xả ngay sau farmer, nên lệnh xả bắt đầu ở chỗ giá đang lệch. Biện pháp nào làm farmer cày ít đi thì cũng hạ điểm bắt đầu này, và mức cắt Δ bị tính cao hơn thật. Khóa `gia_ngoai_luc_xa` kéo giá về giá ngoài trước lệnh xả. So trên cùng 30 kịch bản, cùng 2 seed:

| Biện pháp | Δ, như các bảng ở đây | Δ, đã kéo giá | Thiệt hại, như các bảng ở đây | Thiệt hại, đã kéo giá |
|---|---|---|---|---|
| PWR+D | 85% | 85% | 85% | 85% |
| warn40 | 72% | 75% | 71% | 71% |
| tắt hẳn thưởng | 64% | 57% | 65% | 65% |
| cap05 | 62% | 56% | 62% | 63% |
| PWR | 39% | 34% | 39% | 40% |
| cap50 | 37% | 33% | 32% | 34% |
| dyncap | 19% | 21% | 16% | 22% |
| delay168 | 16% | 13% | 17% | 17% |

Bốn biện pháp giảm thưởng (tắt thưởng, cap05, cap50, PWR) bị tính cao 5–7 điểm ở cột Δ. Thứ hạng ở cột Δ giữ nguyên cho cả tám biện pháp, và PWR vẫn kém cap05 khoảng 22 điểm. Cột thiệt hại nạn nhân lệch không quá 3 điểm, trừ dyncap (6 điểm), nên khi trích mức tuyệt đối thì dùng cột này. Ở 8 vụ thật chỉ cap50 đổi đáng kể (71% lên 77%, 1 seed), các biện pháp khác lệch không quá 2 điểm. Bảng đầy đủ: `ket_qua/gd2/doc_tn_that_v2_gx.txt`, `ket_qua/that/doc_vu_pwr_tuong_v2_gx.txt`.

**Bản đề xuất làm bản chính (mục 9 của file cần chốt).** Farmer trả phí hai lượt, thưởng 5 lần phí, giá được kéo về trước lệnh xả. Lưới 30 kịch bản chạy 4 seed, 8 vụ thật chạy 2 seed:

| Biện pháp | Lưới, Δ [95%] | Lưới, thiệt hại [95%] | 8 vụ thật, Δ | 8 vụ thật, thiệt hại |
|---|---|---|---|---|
| PWR+D | **88%** [83; 93] | 88% [80; 94] | 99% | 98% |
| warn40 | **76%** [74; 77] | 70% [67; 75] | 96% | 96% |
| tắt hẳn thưởng (mốc so) | **60%** [55; 67] | 64% [58; 72] | 93% | 93% |
| cap05 | **58%** [53; 65] | 62% [56; 70] | 92% | 93% |
| PWR | **46%** [26; 58] | 47% [26; 61] | 70% | 68% |
| cap50 | **31%** [29; 35] | 34% [31; 37] | 76% | 78% |
| dyncap | **18%** [5; 36] | 18% [3; 39] | 29% | 30% |
| delay168 | **16%** [9; 30] | 18% [9; 32] | 42% | 40% |

- Thứ hạng ở lưới giống bảng chính một lượt phí.
- **Ở bản này, PWR chỉ thua cap05 vì vụ 22.** Tính cả 8 vụ thì PWR kém 12 điểm [−38; 2]. Bỏ vụ 22 thì hai biện pháp ngang nhau (cùng 55%, chênh −1 điểm [−5; 3]). Riêng vụ 22, tường đứng 1.018 giờ, PWR cắt 2% còn cap05 cắt 70%. Câu đúng cho bài là "PWR một mình không hơn cap05, và mất tác dụng khi tường đứng lâu hơn H", không phải "PWR kém cap05".
- PWR+D hơn mốc tắt thưởng 28 điểm [16; 35], bỏ vụ 22 vẫn hơn 33 điểm. warn40 cũng hơn mốc này 15 điểm [8; 21]; ở bảng chính một lượt phí thì chưa rõ (6 điểm [−2; 12]). Hệ số cảnh báo 1,5 thay vì 4 thì PWR+D (bản chờ 1 giờ) còn 64% [50; 75], ngang mốc tắt thưởng (chênh +4 điểm [−17; 15]), và cảnh báo thường còn 32%.

Bảng đầy đủ: `ket_qua/gd2/doc_tn_that_v2_2chieu_gx.txt`, `ket_qua/that/doc_vu_pwr_tuong_v2_2chieu_s5_gx.txt`.

**Bảng trong bài, chạy lại trưa 24/12.** Bảng 30 kịch bản của bài cũng dính chỗ lệch ở giờ xả. Cột "chỉ sửa giờ xả" so với cột đầu trên cùng 2 seed; cột "bản đề xuất" là bản ở trên, đủ 10 seed (bản đẩy lên lúc trưa mới có 4 seed, lệch không quá 1 điểm ở Δ và 4 điểm ở thiệt hại), thêm hai cỡ tường 0,01 và 0,025. Cỡ tường chọn trên nửa số seed, đo trên nửa kia, rồi đổi vai, nên cột đầu lệch vài điểm so với số in trong bài (PWR 66%, cap05 64%):

| Biện pháp | Δ, cách tính cũ | Δ, chỉ sửa giờ xả | Δ, bản đề xuất | Thiệt hại, cách tính cũ | Thiệt hại, chỉ sửa giờ xả | Thiệt hại, bản đề xuất |
|---|---|---|---|---|---|---|
| PWR+D | 94% | 91% | 90% | 94% | 94% | 94% |
| warn40 | 82% | 81% | 82% | 84% | 85% | 84% |
| PWR | 69% | 59% | 60% | 69% | 71% | 69% |
| tắt hẳn thưởng (mốc so) | chưa có | 59% | 60% | chưa có | 69% | 67% |
| cap05 | 66% | 57% | 58% | 64% | 67% | 64% |
| dyncap | 51% | 46% | 47% | 45% | 51% | 48% |
| cap50 | 32% | 29% | 31% | 26% | 28% | 28% |
| warn15 | 27% | 33% | 34% | 36% | 30% | 29% |
| delay168 | 18% | 15% | 28% | 18% | 22% | 37% |

- **Cột Δ của PWR và cap05 trong bài đang cao hơn thật 9–10 điểm.** Lợi của kẻ tấn công khi không phòng thủ cũng cao hơn 31% (1.583 so với 1.212). Cột thiệt hại nạn nhân lệch không quá 6 điểm.
- **PWR, cap05 và tắt hẳn thưởng gần như bằng nhau ở bảng này.** Ở bản đề xuất, PWR hơn cap05 1,5 điểm về Δ [0,9; 2,0] và 5 điểm về thiệt hại [4; 6]; so với tắt hẳn thưởng thì chênh −0,4 và +2,1 điểm. PWR và cap05 đã chạm trần của cách "giảm thưởng".
- **Mốc "tắt thưởng + cảnh báo" (hệ số 4) cắt 90% Δ, ngang PWR+D** (chênh −0,1 điểm [−0,2; 0,0]). Ở lưới sát thật mốc này cắt 91%, PWR+D 88%. Trong mô phỏng, cờ của PWR+D bật ngay khi có LP bình thường nạp vào, kể cả khi không có kẻ tấn công (30/30 kịch bản), nên PWR+D trong bảng thực chất là PWR kèm một cảnh báo gần như luôn bật.
- **Hệ số cảnh báo 1,5 thay vì 4:** PWR+D còn 73% ở bảng của bài và 64% ở lưới sát thật; tắt thưởng + cảnh báo còn 73% và 74%.
- **PWR+D hơn tắt hẳn thưởng 30 điểm [24; 36]**, và hơn warn40 8 điểm [5; 10]. warn40 hơn tắt hẳn thưởng 22 điểm [18; 26]. Ba kết luận này đúng ở cả hai lưới theo bản đề xuất: chỉ các biện pháp cảnh báo nạn nhân vượt được mức bỏ thưởng.
- delay168 cắt 55 / 34 / 0% khi thưởng bằng 1,25 / 2,5 / 5 lần chi phí của farmer. Đừng trích riêng số gộp 28%.
- **Lưới cỡ tường trong bài dừng ở 0,05, hơi thuận cho PWR+D.** Với PWR+D, kẻ tấn công chọn đúng cỡ nhỏ nhất đó ở cả 30 kịch bản. Thêm 0,01 và 0,025 thì họ chuyển xuống các cỡ này ở 21–24 kịch bản và PWR+D giảm từ 91% còn 90%; các biện pháp khác đổi không quá 1 điểm. Bản 10 seed đã có hai cỡ này.
- Nạn nhân toàn tri: PWR, PWR+D và tắt thưởng đều cắt 100%, cap05 95% (98% nếu lưới dừng ở 0,05). Con số 100% là do mô hình cho họ bỏ qua giao dịch nền, xem mục 17 của file cần chốt.

**E1 và bảng cỡ tường cố định trên bản đề xuất (tối 24/12).** Đủ 30 kịch bản, 10 seed, đúng bộ cờ ở mục 9:

- **E1 khớp Định lý 1 mà không phải chỉnh tham số nào:** ngưỡng ρ* tính riêng cho từng kịch bản cho R² 0,935 và sai số trung bình 0,019 trên 29 kịch bản. Khớp một ρ* chung cho mọi kịch bản thì chỉ được R² 0,497, nên bài phải dùng ρ* riêng. Kịch bản L27_06 bị bỏ vì không có nạn nhân nào nạp ngay cả khi chưa cắt thưởng.
- Mức cắt thanh khoản nạn nhân dự báo được sát số đo ở các biện pháp giảm thưởng (cap50 dự báo 91%, đo 92%; delay168 57% và 56%). Với warn40 thì Định lý 1 không dự báo được (2% so với 100%), vì cảnh báo không đi qua phần thưởng.
- File: `quet_rho_f001_sau045_that_s5_cVgop_at_2chieu_gx.csv`, `tomtat_tdsc_f001_sau045_that_s5_cVgop_at_2chieu_gx.csv`; đọc bằng `ket_qua/gd2/doc_rho_cVgop.py`.

Bảng đầy đủ: `ket_qua/gd2/doc_F_at_gx.txt` (chỉ sửa giờ xả), `ket_qua/gd2/doc_F_at_2chieu_gx.txt` (bản đề xuất), `ket_qua/gd2/doc_F_moc_2chieu_gx.txt` và `doc_tn_moc_v2_2chieu_gx.txt` (thêm các mốc kèm cảnh báo và hệ số 1,5). So từng cặp bằng `ket_qua/gd2/doc_F_cap_doi.py`.

**Độ nhạy: chốt nạn nhân lúc giá thủng (`victims_tb`).** Mới có bản 23/12, chưa chạy lại với số đo mới, nên không đưa vào bài. Ở bản đó thứ hạng giữ nguyên trừ dyncap, và PWR kém cap05 23 điểm [−45; −3]. Bảng: `ket_qua/gd2/doc_tn_that_tb.txt`.

**Khối lượng mất ở bể không bị tấn công (mới, 25/12): đừng dùng số `volLossNo` cũ và cũng đừng dùng số 7%.** Theo thước đúng, PWR mất từ 7% tới 85% phần khối lượng do thưởng tạo ra, tùy giá trôi hay yên và cách farmer mua bán; cap05 mất 78–95%. Bảng đủ và chốt tạm: mục 14 của file cần chốt.

**Độ nhạy: đổi từng giả định về tác nhân (chạy lại 25/12 trên bản đề xuất).** Mỗi lưới 30 kịch bản, 4 seed; số trong bảng là mức cắt Δ khi kẻ tấn công tự chọn cỡ tường.

| Biện pháp | Bản đề xuất | Giao dịch nền ×0,3 | Bot dày bằng tường | 10 nạn nhân cạnh tranh | Tường dựng sớm |
|---|---|---|---|---|---|
| tắt thưởng + cảnh báo | 91% | 97% | 99% | 95% | 91% |
| PWR+D | 88% | 93% | 99% | 94% | 84% |
| warn40 | 76% | 76% | 90% | 80% | 75% |
| tắt hẳn thưởng | 60% | 84% | 67% | 65% | 59% |
| cap05 | 58% | 81% | 64% | 63% | 58% |
| PWR | 46% | 68% | 56% | 53% | 30% |
| cap50 | 31% | 43% | 36% | 32% | 30% |
| dyncap | 18% | 24% | 14% | 22% | 25% |
| PWR trừ cap05 (điểm) | −12 [−38; 2] | −13 [−47; 3] | −8 [−32; 3] | −10 [−33; 3] | −27 [−53; −3] |
| PWR+D trừ tắt thưởng (điểm) | 28 [16; 35] | 8 [−3; 15] | 33 [21; 39] | 29 [21; 36] | 25 [13; 35] |
| Bỏ vụ 22: PWR so với cap05 | 55 / 55 | 81 / 80 | 65 / 62 | 62 / 61 | 36 / 55 |
| Δ khi gần như không có tường | 51% | 50% | 95% | 100% | 52% |

- **PWR một mình không hơn cap05 ở cả năm lưới.** Chỉ khi tường dựng sớm thì khoảng tin cậy mới cho phép viết "kém". Bốn lưới còn lại, bỏ vụ 22 thì hai biện pháp ngang nhau. (Bản chạy trên nền cũ, phí một lượt, từng cho PWR dưới cap05 dù bỏ vụ nào; trên bản đề xuất câu đó không còn đúng.)
- **Tường dựng sớm làm PWR yếu nhất:** 46% còn 30%, bằng cap50. Tường đứng đủ lâu thì được PWR trả thưởng như LP bình thường. Mức này chưa tính việc kẻ tấn công cố tình ủ tường, phần đó thuộc E3.
- **Câu "biện pháp có cảnh báo hơn tắt thưởng" cần điều kiện.** Khi giao dịch nền chỉ còn 0,3 lần, warn40 kém tắt thưởng 8 điểm [−13; −4] và PWR+D chỉ hơn 8 điểm [−3; 15]. Lý do: lúc đó gần hết phí của LP đến từ farmer, nên tắt thưởng đã cắt 84%. Ở bốn lưới kia warn40 hơn 15–23 điểm, khoảng tin cậy không chứa 0.
- Mức cắt của các biện pháp giảm thưởng phụ thuộc mạnh vào lượng giao dịch không vì thưởng: bớt lượng này còn 0,3 lần thì cap05 tăng từ 58% lên 81%. Số tuyệt đối vì vậy chỉ nên đọc theo thứ hạng.
- **dyncap hầu như chỉ làm được việc ở vụ 22 và 23**: 41–69% ở cả năm lưới. Sáu vụ còn lại phần lớn gần 0; cao nhất là 41% ở vụ 16 khi tường dựng sớm.
- **Có lúc kẻ tấn công không cần tường.** Khi nạn nhân cạnh tranh nhau, hoặc bot đã dày, tường bằng 1% cỡ gốc cho Δ gần bằng tường tự chọn cỡ (100% và 95%): riêng phần thưởng đã đủ kéo LP vào. Câu "tường hút nạn nhân" trong bài cần kèm điều kiện này.

Bảng đầy đủ: `ket_qua/gd2/doc_tn_gd_v2_2chieu_gx.txt`; so từng cặp, bỏ từng vụ và mức cắt ở từng vụ: `ket_qua/gd2/doc_tn_gd_bo_vu.txt`. Chạy lại: `quet_tn_that --seeds 4 --kieu <kiểu>_v2_2chieu_gx --out <file mới>`, đọc bằng `doc_tn_that.py` và `doc_tn_bo_vu.py`. Bản chạy trên nền cũ còn ở `doc_that_<kiểu>_v2.txt`.

**Độ nhạy: nạn nhân không theo Lemma 4, farmer theo độ sâu bể (mới, 25/12).** Lemma 4 coi LP có đủ vốn để tự chọn cỡ tối ưu, nên khối lượng giảm vài phần trăm là họ có thể rút sạch. Thử thay bằng hai kiểu khác, giữ nguyên mọi thứ còn lại của lưới sát thật bản đề xuất (30 kịch bản, 4 seed):

- *Chỉ nạp:* nạn nhân nạp thêm chứ không rút bớt cho tới khi tường rút, kể cả khi thấy cảnh báo.
- *Đường cung:* tổng thanh khoản nạn nhân tỉ lệ với (lợi suất)^ε, chỉnh để khi không phòng thủ vẫn khớp lượng thật. Ví dụ ε = 1: lợi suất còn một nửa thì thanh khoản còn một nửa.
- *Farmer theo độ sâu:* bể mỏng hơn tường thật thì farmer chạy ít đi theo (L/L tường)^0,45. Trên chuỗi, khối lượng ở 8 vụ co giãn theo độ sâu 0,15–0,62; ở vụ 22 và 23, khi tường đứng khối lượng gấp 225 và 131 lần 48 giờ trước đó.

| Mức cắt Δ | Lemma 4 | chỉ nạp | ε = 2 | ε = 1 | ε = 0,5 | Lemma 4, farmer theo độ sâu | ε = 1, farmer theo độ sâu |
|---|---|---|---|---|---|---|---|
| tắt thưởng + cảnh báo | 91% | 90% | 83% | 72% | 55% | 91% | 71% |
| PWR+D | 88% | 87% | 78% | 66% | 50% | 88% | 66% |
| warn40 | 76% | 76% | 64% | 52% | 38% | 78% | 54% |
| tắt hẳn thưởng | 60% | 55% | 49% | 40% | 29% | 59% | 38% |
| cap05 | 58% | 53% | 48% | 38% | 28% | 57% | 37% |
| PWR | 46% | 43% | 36% | 29% | 21% | 45% | 27% |
| cap50 | 31% | 30% | 25% | 18% | 13% | 33% | 17% |
| PWR trừ cap05 (điểm) | −12 [−38; 2] | −10 [−34; 2] | −12 [−33; 0] | −10 [−28; 1] | −7 [−21; 2] | −12 [−39; 2] | −10 [−29; 1] |

Mọi cột 4 seed, cùng cách đọc với bảng chính.

- **Thứ hạng giống nhau ở cả bảy cột** (tắt thưởng và cap05 luôn sát nhau, chênh không quá 2 điểm). Đây là kết quả chắc nhất của lưới này.
- **Số phần trăm thì phụ thuộc Lemma 4.** Với ε = 1, PWR+D còn 66% và tắt thưởng còn 40%.
- **Hành vi LP thật nghiêng về ε thấp.** Lấy mức lợi suất mà từng lô bị kẹt đã chấp nhận lúc nạp và lúc giữ làm chặn, ở mức cắt mạnh (cap05, tắt thưởng) thì ε không quá 1,6–1,7 ở vụ 7, 0,7–0,8 ở vụ 8 và 1,2–1,5 ở vụ 16. Các vụ còn lại không cho chặn có ích. Phép chặn này coi LP có theo dõi lợi suất, nên chỉ là ước lượng thô.
- Với ε = 1 và hệ số cảnh báo 1,5, PWR+D cắt 42%, gần bằng tắt thưởng (40%); tắt thưởng + cảnh báo cắt 51%.
- Khi nạn nhân theo đường cung, bỏ hẳn bức tường vẫn giữ 100% Δ, so với 51% theo Lemma 4. Vậy phần "tường khuếch đại" trong mô phỏng đến từ Lemma 4.
- **Cho farmer theo độ sâu thì mỗi mức cắt đổi không quá 2 điểm**, và bỏ tường vẫn giữ 48% Δ (cũ 51%). Lý do: khi không có tường, LP tự nạp đủ dày nên farmer vẫn tới.

Chạy lại: `quet_tn_that --seeds 4 --kieu <kiểu> --out <file mới>` với kiểu `that_v2_2chieu_gx` thêm đuôi `_cn`, `_e2`, `_e1`, `_e05`, `_ds`, `_ds_e1`. Bảng đầy đủ: `ket_qua/gd2/doc_tn_nn_v2_2chieu_gx.txt`, `doc_tn_ds_v2_2chieu_gx.txt`.

**Độ nhạy: mức thưởng 3 và 8 lần phí (mới, 25/12).** Bản đề xuất chỉ chạy ở thưởng 5 lần phí, trong khi dữ liệu cho khoảng 0,03–0,08%, tức 3–8 lần phí. Chạy thêm hai đầu khoảng này (30 kịch bản, 4 seed ở cả ba cột):

| Mức cắt Δ | 3 lần phí | 5 lần phí | 8 lần phí |
|---|---|---|---|
| tắt thưởng + cảnh báo | 91% | 91% | 91% |
| PWR+D | 90% [88; 93] | 88% [83; 93] | 87% [82; 93] |
| warn40 | 76% | 76% | 76% |
| tắt hẳn thưởng | 60% | 60% | 60% |
| cap05 | 58% | 58% | 58% |
| delay168 | **60%** [55; 67] | **16%** [9; 30] | **0%** [0; 0] |
| PWR | 53% [43; 62] | 46% [26; 58] | 36% [17; 53] |
| cap50 | 31% | 31% | 31% |
| PWR trừ cap05 (điểm) | −5 [−21; 3] | −12 [−38; 2] | −22 [−48; −1] |

- **Trả trễ 168 giờ chỉ có tác dụng khi thưởng thấp.** Trễ 168 giờ làm thưởng còn 0,995^168 = 0,43 giá trị, còn farmer tốn 2 lần phí mỗi vòng. Thưởng 3 lần phí còn 1,3 nên farmer bỏ; 5 lần còn 2,15, vừa đủ lời; 8 lần còn 3,4. Khi viết phải kèm mức thưởng, không trích một số.
- **PWR yếu dần khi thưởng tăng**, và ở 8 lần phí thì kém cap05 (khoảng tin cậy vừa đủ không chứa 0). Câu "PWR không hơn cap05" đúng ở cả ba mức.
- PWR+D, cảnh báo, cap05, cap50 và tắt thưởng gần như không phụ thuộc mức thưởng.

Chạy lại: kiểu `that_v2_2chieu_gx_s3`, `that_v2_2chieu_gx_s8`; bảng đầy đủ ở `ket_qua/gd2/doc_tn_muc_v2_2chieu_gx.txt`.

**Đính chính cột thiệt hại ở cỡ tường cố định (chỉ về các bảng bản 23/12).** Bản đẩy lên sáng 23/12 tính nhầm kẻ tấn công thành nạn nhân ở những lượt không còn nạn nhân nào (sai số làm tròn của tường vượt ngưỡng "còn thanh khoản"). Đã chạy lại các dòng đó; chỉ các cột về nạn nhân đổi, Δ và mọi cột còn lại giữ nguyên. Cột "thiệt hại cố định m = 1" trong `doc_tn_that.txt` đổi nhiều (PWR+D 82 → 98, warn40 49 → 80, cap05 60 → 70, cap50 19 → 44). Bảng 30 kịch bản trong bài (`doc_F_at.txt`) chỉ đổi hai đầu khoảng tin cậy, mỗi chỗ 1 điểm (cap50 [80; 95] → [80; 96], dyncap [92; 99] → [93; 99]). Các bảng cũ hơn (`tomtat_tdsc_*`, `quet_rho_*`) chưa chạy lại; mỗi bảng có nhiều nhất khoảng 150 dòng có thể dính.

## Cả nhóm: số mới của 8 vụ thật (E7)

Bảng này thay mọi số 8 vụ thật trước đây. Đừng trích mục "đính chính số 8 vụ thật" của file 20/12 (6%, 100%, 29%, 99%) và các file `doc_vu_pwr.txt`, `doc_vu_pwr_min.txt`, `doc_vu_pwr_H.txt`: ở đó tường đứng đủ cỡ từ giờ đầu và thanh khoản khác ở tick tường bị đo thiếu.

Mỗi vụ giờ chạy với tường, nền và khối lượng đo từ chính vụ đó: từng mảnh tường và từng vị thế nền vào ra đúng giờ thật, khối lượng của ví không cày thưởng đo trong 24 giờ trước lúc rút, xả trễ như thật. Ngay trước lúc rút, lượng nạn nhân trong mô phỏng lệch không quá 3% so với chuỗi ở năm vụ, 5–9% ở vụ 16, 22, 23. Khối lượng cày trong 24 giờ cuối lệch dưới 1% ở bảy vụ; vụ 16 chỉ khớp (dưới 5%) trong những giờ có tường, còn lúc tường vắng thì farmer mô phỏng vẫn cày, farmer thật gần như không. Kẻ tấn công dựng tường đúng cỡ thật, không tự chọn cỡ.

**Bản 24/12 sửa bốn chỗ đo sai của bảng đẩy lên tối 23/12:**

- *Mốc giá sập ở vụ 7 và 22.* Mốc cũ là lần đầu giá rời tick, nhưng ở vụ 7 đó chỉ là cú nhích 5 giây và ở vụ 22 là cú chớp 20 giây. Giá rời hẳn trễ hơn 20,3 giờ và 244 giờ. Bảng mới lấy lần rời đầu tiên kéo dài từ 10 phút. Vụ 21 chỉ trễ 3 giây nhưng một LP rút đúng trong 3 giây đó, nên lượng nạn nhân giảm 17%. Năm vụ còn lại không đổi.
- *Thanh khoản trước khi dựng tường.* Bản cũ để tick gần như trống. Đo trên chuỗi, trong 48 giờ trước đó tick đang hoạt động đã dày bằng 1,7 / 7,0 / 0,5 / 1,6 / 0,7 / 1,3 lần tường ở vụ 4 / 7 / 8 / 16 / 20 / 21, và gần 0 ở vụ 22, 23.
- *Giá nằm ngoài tick tường ở vụ 16.* Trong 111 giờ tường đứng, giá chỉ ở đúng tick tường 32% số giờ. Những giờ còn lại giá ở tick khác, dày khoảng 2,1 lần tường. Bản cũ giữ giá ở tick tường suốt nên trần động báo nhầm. Vụ 23 cũng có 12% số giờ như vậy; sáu vụ kia không quá 1%.
- *Nạn nhân ở vụ 22.* Giá sập 331 giờ sau khi tường rút, và trong lúc đó nạn nhân còn nạp thêm. Lượng nạn nhân lúc giá sập là 1,41 lần tường, bản cũ dùng 1,03 (đo lúc tường rút).

Mức cắt Δ theo từng vụ (nạn nhân chạy theo phí, σ/phí = 4, 3 seed):

| Vụ (giờ giữ tường) | PWR+D | warn40 | tắt thưởng | cap05 | PWR 336 | cap50 | PWR 168 | dyncap | delay168 |
|---|---|---|---|---|---|---|---|---|---|
| 21 (93) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 0 | 0 |
| 23 (102) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 0 |
| 16 (111) | 100 | 76 | 62 | 58 | 62 | 30 | 62 | 0 | 0 |
| 20 (126) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 0 | 0 |
| 4 (302) | 100 | 100 | 100 | 100 | 100 | 100 | 0 | 0 | 0 |
| 7 (334) | 100 | 100 | 100 | 100 | 100 | 100 | 0 | 0 | 0 |
| 8 (367) | 100 | 100 | 85 | 79 | 85 | 37 | 73 | 60 | 0 |
| 22 (1.018) | 89 | 89 | 100 | 100 | 3 | 29 | 6 | 60 | 0 |
| **Trung bình Δ** | **99** | **96** | **93** | **92** | **81** | **75** | **55** | **28** | **0** |
| **Trung bình thiệt hại** | **98** | **95** | **93** | **93** | **79** | **78** | **53** | **30** | **−2** |
| Trung bình lượng thanh khoản nạn nhân nạp | 99 | 95 | 92 | 90 | 79 | 76 | 53 | 28 | 0 |
| Trung bình Δ, bản cũ | 100 | 100 | 93 | 92 | 80 | 76 | 64 | 86 | −1 |

- **Trần động (dyncap) tụt từ 86% xuống 28%.** Luật chỉ báo khi thanh khoản tăng mạnh so với trước. Ở vụ 4, 7, 16, 20, 21 bể đã dày sẵn nên không có cú tăng nào để báo. Áp luật này lên thanh khoản thật của 8 vụ cũng cho kết quả báo hay không báo như vậy.
- **Cùng kết luận với lưới 30 kịch bản:** PWR một mình không hơn cap05. PWR không cắt được gì ở vụ 4, 7 và 22, vì ở đó có nhiều thanh khoản già hơn 168 giờ nên farmer vẫn được trả thưởng. Ở vụ 4 và 22 phần già là chính bức tường (55% và 83% tường lúc rút). Ở vụ 7 là một lô LP khác dày bằng 1,12 lần tường, đứng suốt từ lúc dựng tường.
- **Kết quả của trả trễ và PWR phụ thuộc cách tính phí của farmer.** Bảng trên cho farmer trả phí một lượt mua. Ví cày thật mua rồi bán lại, tức trả hai lượt. Tính hai lượt thì delay168 từ 0 lên 93, PWR từ 55 lên 82, PWR 336 từ 81 lên 88, các biện pháp khác lệch không quá 1 điểm. Hai số đầu còn phụ thuộc mức thưởng: bảng này đặt thưởng 4 lần phí, đổi sang 5 lần (gần số ước từ dữ liệu thật hơn) thì delay168 còn 37 và PWR còn 70. Đừng trích riêng con số 93. Việc này cần nhóm chốt (mục 9).
- **Năm vụ 4, 7, 20, 21, 23 không phân biệt được các mức trần.** Ở đó cap50, cap05 và tắt hẳn thưởng đều ra đúng 100%, vì chỉ cần giảm một nửa thưởng là phí không còn bù nổi rủi ro và nạn nhân không nạp. Phân biệt được chỉ có vụ 8, 16, 22.
- **Phân loại ví cày không đổi kết luận.** Nếu chỉ coi ví mua hoặc bán một chiều là không cày thưởng thì cap05 và tắt thưởng cắt 100%, cap50 83%, PWR 63%, dyncap 23%. Khác biệt nằm ở vụ 8 và 16, nên khi viết bài nên ghi cả hai cách như một khoảng.
- **Vụ 8 phụ thuộc lúc đo nền:** nền ở tick tường bằng 0,77 lần tường lúc 6 giờ trước khi rút nhưng 1,77 lần trong giờ cuối.
- Thiệt hại tính theo từng lô: lô rút trước lệnh xả tính ở giá lúc rút, phần còn kẹt tính ở giá trung bình một giờ từ lệnh sập như Lu et al. Vụ 22 giá hồi gần hết trong hai giờ nên thiệt hại theo cách này gần 0; tính ở giá ngay sau xả thì mức cắt không đổi.
- Mỗi vụ một phiếu. Chưa gộp theo USD vì nhóm chưa chốt cách quy đổi.

Bảng đầy đủ: `ket_qua/that/doc_vu_pwr_tuong_v2.txt`; farmer trả phí hai lượt: `doc_vu_pwr_tuong_v2_2chieu.txt`, thêm thưởng 5 lần phí: `doc_vu_pwr_tuong_v2_2chieu_s5.txt`; đổi cách phân loại ví: `doc_vu_pwr_tuong_1chieu_v2.txt`. Các file cùng tên không có `v2` là bản cũ.

## Cả nhóm: cảnh báo của PWR+D bật gần như suốt ở bể thật

Ở cả 8 vụ, nhánh tuổi của PLD (thanh khoản trẻ hơn 168 giờ gấp từ 3 lần phần già hơn) bật 99–100% số giờ tường đứng. **Bỏ hẳn tường và mọi vị thế một tick ra, nhánh này vẫn bật 53–100% số giờ**, vì các bể này gần như không có thanh khoản già hơn 168 giờ. Như vậy:

- Số 99% của PWR+D ở bảng trên nghĩa là "nếu mọi người đều nghe cảnh báo thì tránh được", chưa phải bằng chứng PLD phân biệt được tường với LP bình thường.
- Script đo ở trên chỉ tính nhánh tuổi và lệnh nạp từ 1/1000 tường trở lên. Tính đủ luật trong bài (thêm nhánh q, mọi lệnh nạp) thì cờ bật 99–100% số giờ ở cả 8 vụ khi đã bỏ tường.
- Bản chờ 1 giờ (`cho` = 1) bỏ được báo nhầm do bot trong mô phỏng, nhưng ở nền thật của 8 vụ cờ vẫn bật 39–100% số giờ. Chờ 24 giờ thì còn 0–96%. Bảng từng vụ ở mục 4 của `HOP_NHOM_can_chot_23_12.md`.
- Phần đo báo động nhầm ở bể đối chứng (E4, Hưng) quyết định PWR+D có dùng được hay không, nên làm trước các phần khác của E4.

## Cả nhóm: PWR gần như tắt chương trình thưởng

Ở 8 vụ thật, lúc tường đứng, gần như mọi thanh khoản đang hoạt động đều trẻ hơn 168 giờ và hẹp hơn 10 tick: trung vị 100%, thấp nhất 56% (vụ 22). PWR không trả thưởng cho phần khối lượng do loại thanh khoản này khớp, nên farmer thật cũng gần như không còn thưởng. Vì vậy lưới mới có thêm mốc `tat_thuong` (bỏ hẳn thưởng). Kết quả: tắt hẳn thưởng cắt 66%, PWR cắt 43%, và cả hai đều làm khối lượng farmer trước khi có tường về 0. Như vậy, trong lưới này PWR trả giá bằng cả chương trình thưởng mà bảo vệ kém hơn việc bỏ thưởng (−24 điểm [−49; −3]). Chỉ có PWR+D hơn rõ mốc này (+20 điểm [7; 30]). warn40 hơn 6 điểm nhưng khoảng 95% là [−2; 12], nên chưa kết luận được. Cả hai cần nạn nhân nghe cảnh báo.

Con số 0% phụ thuộc một giả định: trước khi có tường, bot tạo lập thị trường (rộng 4 tick, nạp lại mỗi giờ) giữ phần lớn thanh khoản trong mô phỏng. Vì vậy chưa đưa vào bài trước khi Hưng đo tỉ lệ thật ở bể đối chứng.

## Việc cần Hoàng

1. **Xác nhận mục 9 của file cần chốt, rồi chạy E3 trên nền mới.** Lấy code mới nhất trước: bản trước tối 24/12 thì hộp đen và quét ρ chưa nhận hai cờ mới. Không dùng các kiểu `that*`, vì đường tường của chúng lấy từ vụ thật nên chưa ghép được với các kiểu né.

   Lưới né (chạy lại thì bỏ phần đã có; thêm `--chia i/n` để mở n cửa sổ song song, xong thì chạy lại lệnh với `--gop`):

   ```powershell
   $env:PYTHONIOENCODING="utf-8"; python -m scenarios.quet_gd2 --ne --seeds 10 --c_V_gop --arb_truoc --farmer_hai_chieu --gia_ngoai_luc_xa --bien_the f001_sau045_that_s5 --co_tuong ket_qua/gd2/tomtat_F_f001_sau045_that_s5_v5_cVgop_at_2chieu_gx.csv
   ```

   Hộp đen, không gian 240 giờ (đổi `ngan` thành `dai` cho 2.160 giờ):

   ```powershell
   $env:PYTHONIOENCODING="utf-8"; python -m scenarios.tim_kiem_tan_cong --khong_gian ngan --bien_phap khong,pwr,pwrd --victim adaptive --n_thu 100 --seed_hl 3 --tien_trinh 8 --c_V_gop --arb_truoc --farmer_hai_chieu --gia_ngoai_luc_xa --bien_the f001_sau045_that_s5 --co_tuong ket_qua/gd2/tomtat_F_f001_sau045_that_s5_v5_cVgop_at_2chieu_gx.csv
   ```

   Cả hai lệnh đã chạy thử bản nhỏ và ra file đúng. File sau `--co_tuong` phải là `tomtat_F_...`, không phải `tomtat_Fpwr_...` (file đó không có lượt không phòng thủ).
2. **Chạy các cặp `khong` và `pwr*` trước, các cặp `pwrd*` sau.** Luật bật cờ có thể còn đổi khi có số báo nhầm của Hưng (mục 4), còn phần PWR thì không.
3. **Thêm hàng `tat_thuong` vào Bảng 3** (sửa 29/12). Dùng đúng lệnh lưới né ở việc 1, thêm `--bp khong,tat_thuong`: `--ne` nay nhận mốc này, chạy ở cùng cỡ tường và cùng 10 seed đo, 600 lượt cho riêng `tat_thuong`. Đừng dùng lệnh `--tdsc --bp khong,tat_thuong` của bản trước, vì nó đo trên nền và cỡ tường khác. Đức đã chạy mốc `tat_w40` (tắt thưởng và luôn cảnh báo) cho hai bảng chính, Hoàng không cần chạy mốc này. Các câu trả lời khác cho Hoàng: `TRA_LOI_HOANG_29_12.md`.
4. **Hook tính w (E6):** chia cho tick spacing của pool, theo mục 5.
5. **Tuổi tường.** Vụ 22 giữ tường 1.018 giờ, 83% tường già hơn 168 giờ lúc rút, nên PWR với H = 168 không chặn được. Đây là bằng chứng ngoài đời cho kiểu né "ủ tường", nên trích ở phần bàn về né.

## Việc cần Hưng

1. **Xác nhận mục 4 và 5 của file cần chốt.** Hai việc đổi so với `experiment_guide.md`: không chọn lại m, D, d (khóa 3, 100, 30%), và w chia cho tick spacing.
2. **Báo động nhầm (làm trước).** Ngay khi xong HU3, đo trên 2–3 pool đối chứng phần trăm số giờ mà tick đang có giá bị gắn cờ. Chỉ cần nhánh tuổi và nhánh q, tức chỉ cần Mint/Burn. Đo cả luật gốc lẫn bản chờ 1 giờ (`cho` = 1). Ngưỡng đánh giá đã ghi trước ở mục 4.
3. **Phần khối lượng do thanh khoản trẻ và hẹp khớp (E4)** ở pool đối chứng, và phần thưởng của LP bình thường bị giữ lại, báo **riêng từng mức phí**. Thêm cấu hình (168 giờ, 3) bên cạnh (168, 10) và (72, 3). Con số này quyết định bài có được viết "PWR vẫn trả thưởng cho người giao dịch bình thường" hay không.
4. **Bot tạo lập thị trường**: đo độ rộng, thời gian giữ và tỉ trọng thanh khoản của các ví nạp/rút liên tục ở pool đối chứng. Lưới mới đang đặt tạm rộng 4 tick, nạp lại mỗi giờ, dày 0,1 tường.

## Hạn chế cần ghi trong bài

- Ví mà Lu et al. gán là kẻ tấn công chỉ giữ 0–69% tường lúc rút. Phần còn lại là LP rút kịp, chưa biết có liên quan hay không. Mô phỏng cho một kẻ tấn công giữ cả tường.
- Lu et al. ghi vụ 14 và 15 có nạn nhân, nhưng theo mã vị thế thì các vị thế đó đã rút trước hoặc đúng lúc giá sập.
- 25% ví nhận ra tường rút và hệ số cảnh báo 4 là giả định, không phải số đo.
- Thiệt hại ở hai lưới 30 kịch bản tính cả token nạn nhân đã rút từ trước theo giá sau sập. Thử lại trên 8 kịch bản bằng cách tính từng lô: cap05 63% → 60%, PWR 48,5% → 50%; cột Δ không bị ảnh hưởng.
- LP bình thường không đổi hành vi khi có PWR; giá ngoài đứng yên.
- Mô phỏng chia hết phí cho LP, còn PancakeSwap giữ lại một phần: đọc trên chuỗi ngày 25/12, 17 trong 18 bể bị tấn công có mức 33%, một bể 20%. Trừ 33% này ra thì mức cắt Δ của mọi biện pháp đổi không quá 1 điểm, vì phí trong tick tường chỉ bằng 6–8% Δ khi không phòng thủ.
- Các mức cắt tính theo Lemma 4. Nếu LP rút dần khi lợi suất giảm thì mọi con số thấp hơn, thứ hạng không đổi (bảng "nạn nhân không theo Lemma 4").
- 30 kịch bản chỉ dùng 8 vụ thật, nên khoảng tin cậy lấy mẫu lại theo vụ.
- Đừng báo khoảng tin cậy theo seed ở bảng 8 vụ: phần lớn dòng vào là phát lại từ chuỗi nên các seed gần trùng nhau (độ lệch chuẩn trung vị 0,06%), trong khi đổi một giả định đo có thể làm một ô lệch 15–60 điểm.
- Nạn nhân mô phỏng nạp sớm hơn thật ở vụ 8, 16, 21, 23. Thử cho vào đúng lúc ở vụ 8 và 16 (1 seed, trước bản sửa 24/12) thì mức cắt Δ đổi không quá 8 điểm, trừ warn40 ở vụ 16 (98% → 75%).

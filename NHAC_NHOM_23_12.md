# Nhắc nhóm, 23/12/2026

Đọc cùng `NHAC_NHOM_20_12.md`. File này thêm một lưới có tác nhân sát thật hơn, thay số 8 vụ thật, và ghi việc cần Hoàng, Hưng làm. Dùng code từ commit `6f2aeee` trở đi.

## Cả nhóm: lưới tác nhân sát thật

Bảng 30 kịch bản trong bài (`ket_qua/gd2/doc_F_at.txt`) giữ nguyên. Lưới mới dùng cùng 30 kịch bản nhưng đổi năm chỗ theo số đo trên chuỗi:

| Phần | Bảng trong bài | Lưới mới |
|---|---|---|
| Nạn nhân | 1 ví | 10 ví chia nhau cùng mức nạp; nếu giá chưa sập ngay khi tường rút thì mỗi ví có 25% khả năng nhận ra và thoát |
| Tường | dựng 2 lần, đứng yên 96–120 giờ | nạp, rút, nạp lại đúng từng mảnh của 8 vụ thật, giữ 93–1.018 giờ |
| LP khác | nền tĩnh | thêm bot tạo lập thị trường, nạp lại mỗi giờ, cỡ 0,1 tường |
| Tỉ lệ nạn nhân/tường | tham số k của kịch bản | đo ở từng vụ, ngay trước lúc tường rút (0,03–2,5) |
| Xả | ngay sau khi rút | trễ như từng vụ (0 giờ ở 6 vụ, 2 giờ ở vụ 7, 87 giờ ở vụ 22) |

Đường tường dựng lại theo mã vị thế NFT, khớp thanh khoản ghi trong swap ở cả 7 vụ có swap để so. 8 vụ dùng được là 4, 7, 8, 16, 20, 21, 22, 23. Các vụ còn lại không dùng vì lúc giá rời tick không còn tường, hoặc không còn ai kẹt.

Nạn nhân là LP còn vị thế ở tick tường khi giá rời tick, trùng danh sách `victims_oot` của Lu et al. ở cả 8 vụ. Bài gốc còn một mốc muộn hơn, lúc giá thủng (`victims_tb`). Hai mốc chỉ khác nhiều ở vụ 16, nên có thêm lưới độ nhạy theo mốc sau.

Mức cắt khi kẻ tấn công tự chọn cỡ tường (30 kịch bản, 6 seed, nạn nhân chạy theo phí; khoảng 95% lấy mẫu lại theo vụ):

| Biện pháp | Δ [95%] | Thiệt hại nạn nhân [95%] | Δ theo σ/phí = 2 / 4 / 8 |
|---|---|---|---|
| PWR+D | **87%** [82; 93] | 87% [81; 92] | 90 / 89 / 84 |
| warn40 | **73%** [70; 77] | 72% [70; 75] | 74 / 73 / 72 |
| tắt hẳn thưởng (mốc so) | **65%** [61; 73] | 65% [61; 71] | 59 / 66 / 70 |
| cap05 | **63%** [59; 70] | 62% [59; 68] | 57 / 64 / 67 |
| PWR | **46%** [28; 61] | 46% [25; 60] | 55 / 45 / 40 |
| cap50 | **34%** [32; 38] | 33% [30; 36] | 31 / 35 / 36 |
| dyncap | **29%** [9; 40] | 33% [12; 42] | 23 / 28 / 36 |
| delay168 | **17%** [10; 22] | 18% [13; 24] | 57 / 1 / 0 |

σ thật ước khoảng 5 lần phí. Bảng đầy đủ: `ket_qua/gd2/doc_tn_that.txt`.

- **PWR một mình không còn hơn cap05.** Ở bảng trong bài PWR hơn 6 điểm. Ở lưới này PWR kém cap05 17 điểm [−41; 0] về Δ. PWR vẫn cắt nhiều hơn ở 20/30 kịch bản, nhưng thua ở các vụ giữ tường lâu: vụ 4 (42%), vụ 8 (39%) và nhất là vụ 22 (0%), nơi 83% tường đã già hơn 168 giờ lúc rút. Trong bài không nên viết "PWR hơn cap05".
- **PWR+D dẫn đầu ở mọi mức trợ cấp, nhưng dựa nhiều vào cảnh báo.** Kết quả này giả định nạn nhân nghe cảnh báo với hệ số 4. Với hệ số 1,5 thì PWR+D còn 64%, ngang mức tắt hẳn thưởng, và cảnh báo thường còn 30%.
- **delay168 chỉ cắt được khi trợ cấp thấp.** Không nên trích riêng số gộp 17%.
- **dyncap phụ thuộc nhiều vào vụ 16**: bỏ vụ này thì còn 20%.
- Thiếu tường thì kẻ tấn công vẫn giữ được 57% Δ (tường bằng 1% cỡ gốc). Tức là tường giải thích khoảng 43% phần lợi trong mô phỏng.

**Độ nhạy: chốt nạn nhân lúc giá thủng (`victims_tb`).** Thứ hạng giữ nguyên, trừ dyncap giảm nhiều. Đổi mốc chỉ làm khác 11 kịch bản của vụ 16, 21, 22.

| Biện pháp | Δ, mốc giá rời tick (bảng trên) | Δ, mốc giá thủng [95%] |
|---|---|---|
| PWR+D | 87% | 86% [80; 95] |
| tắt hẳn thưởng | 65% | 68% [63; 74] |
| cap05 | 63% | 65% [60; 71] |
| PWR | 46% | 42% [25; 63] |
| cap50 | 34% | 35% [32; 38] |
| dyncap | 29% | 19% [3; 30] |

PWR kém cap05 23 điểm [−45; −3] theo mốc này. Bảng đầy đủ: `ket_qua/gd2/doc_tn_that_tb.txt`. Các lưới độ nhạy còn lại (bot dày bằng tường, giao dịch nền ×0,3, tường dựng sớm, 10 nạn nhân cạnh tranh nhau) chưa chạy xong.

## Cả nhóm: chưa dùng số 8 vụ thật (E7)

Đừng trích số ở mục "đính chính số 8 vụ thật" của file 20/12 (6%, 100%, 29%, 99%). Bảng đó có hai chỗ sai so với chuỗi:

- Tường được cho đứng đủ cỡ từ giờ đầu, trong khi tường thật nạp, rút rồi nạp lại nhiều lần, phần lớn dưới 168 giờ tuổi.
- Thanh khoản khác ở tick tường bị đo thiếu. Ở vụ 7, 8, 23 có các vị thế rộng 2 tick dày gấp 1,1–1,9 lần tường lúc rút, còn mô phỏng chỉ có 0,006–0,32.

Các file `ket_qua/that/doc_vu_pwr*.txt` trong repo vẫn là số cũ này. Đức sửa phần nền rồi chạy lại. Lưới 30 kịch bản ở trên không dùng bảng nền này.

## Cả nhóm: PWR gần như tắt chương trình thưởng

Ở 8 vụ thật, lúc tường đứng, gần như mọi thanh khoản đang hoạt động đều trẻ hơn 168 giờ và hẹp hơn 10 tick: trung vị 100%, thấp nhất 56% (vụ 22). PWR không trả thưởng cho phần khối lượng do loại thanh khoản này khớp, nên farmer thật cũng gần như không còn thưởng. Vì vậy lưới mới có thêm mốc `tat_thuong` (bỏ hẳn thưởng). Kết quả: tắt hẳn thưởng cắt 65%, PWR cắt 46%, và cả hai đều làm khối lượng farmer trước khi có tường về 0. Như vậy, trong lưới này PWR trả giá bằng cả chương trình thưởng mà bảo vệ kém hơn việc bỏ thưởng (−19 điểm [−44; −3]). Chỉ có PWR+D (+22 điểm [10; 29]) và warn40 hơn mốc này, và cả hai cần nạn nhân nghe cảnh báo.

Con số 0% phụ thuộc một giả định: trước khi có tường, bot tạo lập thị trường (rộng 4 tick, nạp lại mỗi giờ) giữ phần lớn thanh khoản trong mô phỏng. Vì vậy chưa đưa vào bài trước khi Hưng đo tỉ lệ thật ở bể đối chứng.

## Việc cần Hoàng

1. **E3 vẫn chạy trên nền cũ** (`f001_sau045_that`), không dùng kiểu `that`: đường tường của kiểu này lấy từ vụ thật nên chưa ghép được với các kiểu né (`_ne`). Các điểm cần quyết trước khi chạy vẫn như trong `NHAC_NHOM_20_12.md`: cỡ đệm 1 lần và 3 lần, `--co_tuong` làm mốc, nạn nhân toàn tri chỉ ghi là cận trên.
2. **Thêm hàng tham chiếu "tắt thưởng"** vào Bảng 3 và phần E6 nếu có so chi phí: một biện pháp cắt được bao nhiêu chỉ có ý nghĩa khi đặt cạnh mức "bỏ hẳn thưởng". Cấu hình là `{"name": "cap", "ty_le": 0.0}`, hiện mới có tên `tat_thuong` trong `quet_tn_that` và `quet_vu_that`, chưa có trong `quet_gd2`.
3. **Tuổi tường.** Vụ 22 giữ tường 1.018 giờ, 83% tường già hơn 168 giờ lúc rút, nên PWR với H = 168 không chặn được. Đây là bằng chứng ngoài đời cho kiểu né "ủ tường", nên trích ở phần bàn về né.
4. **Cờ PWR+D.** Có bot tạo lập thị trường thì PWR+D theo đúng luật trong bài báo động gần như liên tục. Bản `pwrd_cho1` chỉ xét lô đứng từ 1 giờ trở lên, hết báo nhầm mà mức cắt không đổi (87% ở cả hai bản). Đề xuất đưa vào bài, cần nhóm đồng ý.

Chạy thử lưới mới (ghi dần, chạy lại thì bỏ phần đã có):

```powershell
$env:PYTHONIOENCODING="utf-8"; python -m scenarios.quet_tn_that --kieu that --bp khong,pwr,tat_thuong --m 1.0 --seeds 1 --out thu.csv
```

## Việc cần Hưng

1. **Đo ở các bể đối chứng** phần khối lượng do thanh khoản trẻ hơn 168 giờ và hẹp hơn 10 tick khớp (E4). Con số này quyết định PWR có làm mất thưởng của farmer bình thường hay không. Hiện mới có số ở bể bị tấn công.
2. **Bot tạo lập thị trường**: đo độ rộng, thời gian giữ và tỉ trọng thanh khoản của các ví nạp/rút liên tục ở bể đối chứng. Lưới mới đang đặt tạm rộng 4 tick, nạp lại mỗi giờ, dày 0,1 tường.
3. **Báo động nhầm**: đo cả luật gốc và bản chờ 1 giờ (`cho` = 1).

## Hạn chế cần ghi trong bài

- Ví mà Lu et al. gán là kẻ tấn công chỉ giữ 0–69% tường lúc rút. Phần còn lại là LP rút kịp, chưa biết có liên quan hay không. Mô phỏng cho một kẻ tấn công giữ cả tường.
- Lu et al. ghi vụ 14 và 15 có nạn nhân, nhưng theo mã vị thế thì các vị thế đó đã rút trước hoặc đúng lúc giá sập.
- 25% ví nhận ra tường rút và hệ số cảnh báo 4 là giả định, không phải số đo.
- LP bình thường không đổi hành vi khi có PWR; giá ngoài đứng yên; chưa trừ phí giao thức 33%.
- 30 kịch bản chỉ dùng 8 vụ thật, nên khoảng tin cậy lấy mẫu lại theo vụ.

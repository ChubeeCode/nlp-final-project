# Giảm ảo giác trong dịch máy bằng mô hình ngôn ngữ lớn

**Kịch bản thuyết trình tiếng Việt (Flow 2)** · 20 slide · ~15 phút · 4 người nói

- **Thành viên:** Nguyễn Chánh Chương · Phạm Hữu Nam · Huỳnh Chí Tôn · Bùi Nguyễn Đức Trọng
- **Môn học:** CS418 Xử lý ngôn ngữ tự nhiên, Trường ĐH Khoa học Tự nhiên, ĐHQG-HCM
- **Tài liệu đi kèm:** Mở [slides-hallucination-trung-viet.html](slides-hallucination-trung-viet.html) khi đọc lời thoại; chi tiết thiết kế nằm trong [bao-cao-pipeline-hallucination-trung-viet.md](docs/bao-cao-pipeline-hallucination-trung-viet.md). Bản tiếng Anh nằm ở [suon-thuyet-trinh-hallucination-trung-viet.md](suon-thuyet-trinh-hallucination-trung-viet.md).

---

## Người 1 · Vấn đề, Phân loại & Bản đồ phương pháp (Slides 01–04 · ~2 phút)
*Gợi ý: Nguyễn Chánh Chương*

### Slide 01. Trang bìa
**Trên màn hình** · Tiêu đề, tên 4 thành viên, môn học và 3 trục nội dung chính.

**Lời nói** · Xin chào thầy và các bạn. Hôm nay nhóm mình trình bày seminar về chủ đề giảm ảo giác (hallucination) trong dịch máy bằng mô hình ngôn ngữ lớn, đi từ các phương pháp tổng quát đến hướng áp dụng thử nghiệm cho cặp Trung → Việt. Bài nói được tổ chức theo ba điểm can thiệp — phát hiện sau dịch, giải mã tương phản và tối ưu hóa ưu tiên lúc huấn luyện — trước khi chốt đề xuất đồ án của nhóm.

### Slide 02. Ảo giác trong dịch máy bằng LLM là gì?
**Trên màn hình** · So sánh bảng phân biệt Trung–Việt (trái) với lỗi lặp thật trên NewsCrawl trong Tang et al. (2025, Table 24) (phải).

**Lời nói** · Khác với các mô hình dịch truyền thống chỉ học trên cặp câu song ngữ, LLM được huấn luyện để sinh văn bản trôi chảy nên dễ tự thêm chi tiết nghe hợp lý nhưng không có trong câu nguồn, hoặc rơi vào vòng lặp từ. Ở bảng trái, câu tiếng Trung chỉ nói cuộc họp hoãn đến thứ Sáu: thêm “vì mưa lớn” là ảo giác; bỏ mất “thứ Sáu” là bỏ sót; còn đổi cách diễn đạt mà giữ nguyên nghĩa là diễn đạt tương đương hợp lệ. Bên phải là ví dụ lỗi thật trong Tang và cộng sự (2025, Table 24), khi ALMA-7B-R lặp chữ “答案” (đáp án) hàng chục lần.

### Slide 03. Các chiều phân loại ảo giác (bấm hiệu ứng 4 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 4 nhánh từ trên xuống dưới.

**Lời nói** · Các nghiên cứu phân loại ảo giác dịch máy theo bốn chiều để thiết kế bộ phát hiện và sửa lỗi phù hợp. *(Bước 1)* HalOmi chia theo mức độ nặng nhẹ: Không lỗi, Nhỏ (1–2 từ), Một phần và Toàn phần (Dale et al., 2023). *(Bước 2)* HalloMTBench tách giữa lệch nguồn (tự bịa thông tin) và lệch chỉ dẫn (phá vỡ lệnh dịch, Zhang et al., 2026). *(Bước 3)* Raunak và cộng sự (2021) đo lỗi lặp n-gram. *(Bước 4)* Và Sennrich và cộng sự (2024) xử lý lỗi dịch sai ngôn ngữ hoặc chép lại chữ nguồn.

### Slide 04. Ba điểm can thiệp trong tài liệu (bấm hiệu ứng 3 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 3 điểm can thiệp: Detection → Decoding → Training.

**Lời nói** · Tương ứng với các lỗi đó, tài liệu nghiên cứu can thiệp tại ba thời điểm. *(Bước 1)* Benkirane và cộng sự (2024) phát hiện bản dịch lỗi sau khi dịch xong mà không cần bản tham chiếu. *(Bước 2)* Sennrich và cộng sự (2024) chỉnh điểm xác suất token ngay lúc giải mã. *(Bước 3)* Tang và cộng sự (2025) lọc cặp lỗi–tốt ngoại tuyến để tinh chỉnh mô hình lúc huấn luyện. *Chuyển ý:* Bạn Nam sẽ trình bày chi tiết hai hướng đầu tiên.

---

## Người 2 · Phát hiện (Benkirane) & Giải mã tương phản (Sennrich) (Slides 05–10 · ~5,5 phút)
*Gợi ý: Phạm Hữu Nam*

### Slide 05. Benchmark HalOmi: Dữ liệu, nhãn nhị phân và thước đo MCC (bấm hiệu ứng 3 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 3 dòng: HalOmi là gì → Gộp nhãn nhị phân → Vì sao dùng MCC.

**Lời nói** · Trước khi xem điểm số của hướng phát hiện, ta cần hiểu bộ dữ liệu đánh giá. *(Bước 1)* HalOmi (Dale et al., 2023) là tập chuẩn gắn nhãn ảo giác thủ công; Benkirane và cộng sự (2024) lọc riêng phần dịch tự nhiên không chèn nhiễu, gồm tập phát triển Đức–Anh (301 cặp) và 16 chiều kiểm thử (2.558 cặp: 8 cặp giàu tài nguyên HRL và 8 cặp ít tài nguyên LRL). *(Bước 2)* Vì từng mức độ nặng/nhẹ có quá ít mẫu, tác giả gộp cả 3 mức lỗi thành nhãn nhị phân 1 (có ảo giác) vs. 0 (không ảo giác). *(Bước 3)* Do nhóm giàu tài nguyên có tới 79–94% câu sạch, độ chính xác thông thường dễ gây ngộ nhận nên tác giả dùng hệ số tương quan Matthews (**MCC**).

### Slide 06. Ba kiến trúc phát hiện không cần bản tham chiếu (bấm hiệu ứng 3 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 3 nhánh từ trên xuống.

**Lời nói** · Cả ba kiến trúc trong Benkirane đều chỉ nhận `(câu nguồn, bản dịch)`. *(Bước 1)* Mốc SOTA cũ là **BLASER 2.0-QE**, chấm điểm chất lượng liên tục. *(Bước 2)* Nhóm thứ hai là 4 mô hình **Embedding đa ngôn ngữ** (`SONAR`, OpenAI, `Cohere`, `Mistral`): mã hóa riêng nguồn và dịch rồi gắn cờ nếu độ tương đồng cosin dưới ngưỡng chốt trên cặp Đức–Anh. *(Bước 3)* Nhóm thứ ba là 8 **LLM không tinh chỉnh** (`temperature = 0`), hỏi thẳng nhãn 0/1 — lưu ý `Llama3-8B` bị loại vì mô hình cỡ 8B không hiểu ổn định yêu cầu chấm (§2.3, chú thích 2).

### Slide 07. Kết quả trên cặp giàu & ít tài nguyên (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ hình gốc `Figure 2` phía trên, rồi bấm `→` hiện 3 dòng tóm tắt phía dưới.

**Lời nói** · Nhìn vào `Figure 2`, hai cụm HRL bên trái cao vượt trội so với bốn cụm LRL bên phải. *(Bước 1)* Trên nhóm HRL, `Llama3-70B` đạt trung bình **0,63 MCC** so với **0,46** của `BLASER-QE` (riêng tiếng Trung ở Figure 15, `EN→ZH` đạt **0,78** và `ZH→EN` đạt **0,65** với `SONAR`). Sang nhóm LRL, tất cả đều tụt xuống dưới `0,35` (`Claude Sonnet` dẫn đầu nhóm LLM). Hạn chế cốt lõi là nhãn nhị phân cấp câu chưa chỉ ra vị trí lỗi và chưa sửa được câu dịch.

### Slide 08. Giải mã tương phản (Sennrich et al., EACL 2024) (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ sơ đồ cơ chế từ 3 đầu vào đến điểm tương phản, rồi bấm `→` hiện công thức.

**Lời nói** · Để sửa lỗi ngay lúc sinh văn bản mà không cần huấn luyện lại, Sennrich và cộng sự (2024) dùng giải mã tương phản. Tại mỗi bước sinh token, mô hình lấy xác suất dưới câu nguồn thật trừ đi xác suất dưới một câu nguồn ngẫu nhiên `X′` (trọng số `0,7`) và dưới nhãn ngôn ngữ sai `l_y′` (trọng số `0,1`). *(Bước 1)* Nhờ công thức này, các token tách khỏi câu nguồn hoặc lạc sang ngôn ngữ khác bị phạt trực tiếp ngay lúc giải mã.

### Slide 09. Kết quả theo nhóm tài nguyên (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ biểu đồ `Table 3` bên trái, rồi bấm `→` hiện 3 dòng tóm tắt bên phải.

**Lời nói** · Thực nghiệm trên `M2M-100` và `SMaLL-100` qua 57 chiều `Flores-101` cho thấy sự phân hóa rất rõ. *(Bước 1)* Nhóm ít tài nguyên (`LRL X-branch`) hưởng lợi lớn nhất: tỷ lệ lỗi nặng `chrF2 < 10` giảm từ **13,0% xuống 2,0%** và điểm dịch tăng `+3,3 chrF2`, còn lỗi lặp vòng giảm 75–92% trên toàn tập. Ngược lại, nhóm giàu tài nguyên vốn đã sạch (`0,0%` lỗi nặng) nên chịu mức phạt đồng loạt lại bị tụt nhẹ `−0,6 chrF2` (`61,3 → 60,7`, Table 1).

### Slide 10. Thử nghiệm bóc tách, LLM & Giới hạn thực tế (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ bảng `Table 5` bên trái, rồi bấm `→` hiện 3 dòng bên phải.

**Lời nói** · Ở `Table 5`, chỉ dùng **1 câu tương phản ngẫu nhiên** đã thu được hầu hết mức cải thiện (`+1,34 chrF2`), tăng lên 2–3 câu chỉ thêm `0,1`. *(Bước 1)* Tuy nhiên, phần thử nghiệm trên LLM (§5) mới chỉ kiểm tra nhánh chống sai ngôn ngữ trên `Llama-2` cho Anh–Đức và Anh–Pháp. Phương pháp này chạy song song cho **mọi câu** nên tốn độ trễ, cần truy cập trực tiếp vào xác suất token, làm giảm nhẹ chất lượng câu sạch và chưa kiểm chứng trên Trung–Việt. *Chuyển ý:* Bạn Tôn sẽ trình bày hướng thứ ba can thiệp lúc huấn luyện của Tang và cộng sự (2025).

---

## Người 3 · Tối ưu hóa lúc huấn luyện (Tang) & Tổng hợp (Slides 11–15 · ~4,5 phút)
*Gợi ý: Huỳnh Chí Tôn*

### Slide 11. Vì sao cần xây dữ liệu ưu tiên tập trung vào ảo giác?
**Trên màn hình** · Trỏ theo 4 bước từ NewsCrawl đến Scaled CPO.

**Lời nói** · Tang và cộng sự (NAACL 2025) chọn cách sửa từ trọng số lúc huấn luyện để không tốn thêm độ trễ khi chạy thật. Vì ảo giác tự nhiên ở LLM mạnh rất hiếm (chỉ `0,13%` trên `ALMA-7B-R`), dữ liệu ưu tiên thông thường không đủ để mô hình học tránh lỗi. Quy trình của họ dịch 2–10 triệu câu NewsCrawl, lọc lỗi bằng `BLASER 2.0-QE` (`HS ≥ 0,5`), sửa ngoại tuyến tạo 16.612 bộ ba ưu tiên rồi tinh chỉnh bằng Scaled CPO trộn dữ liệu ALMA.

### Slide 12. Bước sửa hậu kỳ & Vai trò của LaBSE (Step 3) (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ bảng `Tables 3 & 14` bên trái, rồi bấm `→` hiện 2 dòng giải thích bên phải.

**Lời nói** · Bước 3 tạo bản sửa sạch bằng cách nào? `Table 3` so sánh các chiến lược trên tập dev chứa lỗi. *(Bước 1)* Việc lấy mẫu 40 ứng viên bằng *Epsilon sampling* (`ε = 0,02`) hiệu quả vì các câu bị ảo giác rất không ổn định giữa các lần sinh, nên trong 40 ứng viên sẽ có bản dịch sạch. Sau đó `LaBSE` xếp hạng lại 40 ứng viên theo độ khớp nghĩa với câu nguồn, đạt tỷ lệ sửa **99,6%**, vượt qua cả COMET và chrF. Lưu ý ở đây `LaBSE` đóng vai trò **xếp hạng lại ứng viên**, khác với việc dùng làm cổng lọc đầu vào.

### Slide 13. Scaled CPO và trộn dữ liệu chất lượng chung (bấm hiệu ứng 3 bước)
**Trên màn hình** · Chỉ công thức mất mát, rồi bấm `→` mở lần lượt 3 dòng bên dưới.

**Lời nói** · Bước 4 huấn luyện bằng hàm mất mát Scaled CPO. *(Bước 1)* Thành phần `L′_P` đẩy mô hình rời xa bản lỗi `y_d` về phía bản sạch `y_p`, có trọng số tỷ lệ theo khoảng cách chất lượng thực tế. *(Bước 2)* Thành phần `L_NLL` giữ độ trôi chảy trên `y_p` — nếu chỉ dùng `L′_P` đơn lẻ mô hình bị sụp đổ (`3,556% HR`, Table 6). *(Bước 3)* Và nếu chỉ học trên cặp ảo giác (`M_p`), điểm COMET trên WMT'23 bị tụt `1,0` điểm (`81,8 → 80,8`), nên tác giả trộn thêm dữ liệu ưu tiên chung `D_alma` (`M_{p+a}`) để giữ COMET ở `81,6`.

### Slide 14. Giảm 96% ảo giác nhưng chi phí ngoại tuyến rất lớn
**Trên màn hình** · Đi qua 4 dòng bảng `Tables 4 & 6`.

**Lời nói** · Kết quả trên tập kiểm thử rất ấn tượng: Scaled CPO giảm **96% tỷ lệ ảo giác** (từ `0,127%` xuống `0,005%`), vượt xa SFT (`0,078%`), giữ nguyên COMET `81,6` và không tốn thêm thời gian suy luận. Tuy nhiên Phụ lục B và phần Limitations nêu rõ cái giá phải trả: lọc dữ liệu tốn khoảng **1.150 giờ GPU V100**, huấn luyện cần **8 GPU H100**, phụ thuộc bộ lọc ngoài `BLASER 2.0-QE` và mới chỉ đánh giá cho chiều từ tiếng Anh đi.

### Slide 15. Tổng hợp bài học qua 3 phương pháp (bấm hiệu ứng 1 bước)
**Trên màn hình** · Đi qua 3 dòng bảng tổng hợp, rồi bấm `→` hiện khung rút ra cho đồ án.

**Lời nói** · Đặt cả ba nghiên cứu lên cùng một bảng: phát hiện đơn lẻ chưa sửa được lỗi; giải mã tương phản chạy trên mọi câu gây tụt điểm câu sạch; còn CPO vượt quá tài nguyên GPU của nhóm và chưa thử cho Trung–Việt. *(Bước 1)* Từ đây nhóm rút ra giả thuyết sửa có chọn lọc ở bước suy luận, bạn Trọng sẽ trình bày đề xuất cụ thể của nhóm.

---

## Người 4 · Đề xuất đồ án, Kết luận & Tài liệu tham khảo (Slides 16–20 · ~3 phút)
*Gợi ý: Bùi Nguyễn Đức Trọng*

### Slide 16. Thích nghi cho cặp Trung → Việt ở bước suy luận
**Trên màn hình** · Phân biệt rõ: Bài học từ paper (dòng 1), Giả thuyết của nhóm (dòng 2), và Điểm chưa kiểm chứng (dòng 3).

**Lời nói** · Từ các bài học trên, nhóm đặt một câu hỏi nghiên cứu cụ thể: trên cặp Trung → Việt, nếu chỉ gắn cờ các bản nháp nghi ngờ (lệch embedding hoặc sót chữ Hán) rồi yêu cầu LLM **đối chiếu bản nháp với câu nguồn trước khi viết lại**, liệu 1 lượt sửa có giảm ảo giác tốt hơn dịch lại thông thường? Nhóm tách bạch rõ: Tang dùng `LaBSE` để xếp hạng ứng viên; việc dùng `LaBSE` làm cổng lọc đầu vào và khả năng tự kiểm chứng của mô hình 3B trên Trung–Việt là giả thuyết nhóm cần thực nghiệm kiểm chứng.

### Slide 17. Vì sao chọn dữ liệu VLSP 2022 (ViBidirectionMT-Eval)?
**Trên màn hình** · Chỉ bảng chia tập và khung lưu ý màu vàng bên dưới.

**Lời nói** · Để kiểm chứng câu hỏi này, nhóm cần nguồn tiếng Trung hiện đại đi kèm bản tham chiếu tiếng Việt chuẩn và tập dev/test tách biệt. Bộ **VLSP 2022** đáp ứng đúng với 300.348 cặp train, 1.000 dev và 1.000 test. Hai điểm thiếu hụt cần xử lý: thứ nhất, dữ liệu song ngữ chưa có sẵn nhãn ảo giác nên nhóm phải sinh bản dịch và bổ sung nhãn; thứ hai, Hugging Face yêu cầu duyệt quyền tải nên nếu hết Ngày 2 chưa được duyệt, nhóm chuyển sang bộ mở **FLORES-200** (`zho_Hans → vie_Latn`).

### Slide 18. Phạm vi kiểm chứng và tiêu chí thành công
**Trên màn hình** · Đi qua 3 dòng: Phạm vi & đối chứng, Tiêu chí thắng, Tính kiểm chứng được.

**Lời nói** · Nhóm giới hạn phạm vi ở dịch câu đơn Trung → Việt bằng suy luận trên `Qwen2.5-3B-Instruct` trên Kaggle 2× T4, so sánh bản gốc 1 lượt với dịch lại/sửa trực tiếp và sửa có đối chiếu nguồn trên cùng các câu bị gắn cờ. Tiêu chí thắng là giảm tỷ lệ ảo giác (theo dõi song song lỗi bỏ sót, lỗi mới và rò chữ Hán) mà không làm giảm `chrF++` hay `COMET-22`. Theo bài học từ HAT (2026) và lưu ý cỡ mô hình 8B của Benkirane, nhóm dùng giám khảo LLM đủ mạnh khác họ mô hình dịch xuất kèm đoạn lỗi và lý do, có 2 người đọc song ngữ kiểm chéo. Nếu đợt thử trên dev có tỷ lệ ảo giác dưới 5%, nhóm sẽ bổ sung mô hình yếu hơn hoặc tập câu nhiễu trước khi khóa test.

### Slide 19. Kết luận & Hướng phát triển (bấm hiệu ứng 3 bước)
**Trên màn hình** · Bấm `→` mở từng dòng bài học → bước tiếp theo.

**Lời nói** · Tổng kết lại, ba bài báo đều dẫn tới các hướng mở rộng rõ ràng dựa trên lỗi quan sát được: *(Bước 1)* nếu bộ lọc embedding bỏ sót lỗi tinh vi thì nâng cấp lên `COMETKiwi`; *(Bước 2)* nếu giải mã tương phản hữu ích thì chỉ áp dụng chọn lọc trên câu bị gắn cờ; *(Bước 3)* và nếu bước sửa bằng prompt vẫn còn dư lỗi, khai thác cặp lỗi–sửa từ tập `VLSP train` để tinh chỉnh `LoRA-SFT` hoặc `CPO`.

### Slide 20. Tài liệu tham khảo
**Trên màn hình** · Giữ nguyên trang tài liệu tham khảo khi trả lời Q&A.

**Lời nói** · Đây là danh sách đầy đủ các bài báo, mô hình, bộ dữ liệu và độ đo nhóm sử dụng. Cảm ơn thầy và các bạn đã lắng nghe, nhóm mình rất mong nhận được câu hỏi và góp ý ạ.

# Giảm ảo giác trong dịch máy Trung → Việt bằng mô hình ngôn ngữ lớn

**Kịch bản thuyết trình tiếng Việt** · 20 slide · ~14–15 phút · 4 người nói (~3,5 phút/người)

- **Thành viên:** Nguyễn Chánh Chương · Phạm Hữu Nam · Huỳnh Chí Tôn · Bùi Nguyễn Đức Trọng
- **Môn học:** CS418 Xử lý ngôn ngữ tự nhiên, Trường ĐH Khoa học Tự nhiên, ĐHQG-HCM
- **Tài liệu đi kèm:** Mở [slides-hallucination-trung-viet.html](slides-hallucination-trung-viet.html) khi đọc lời thoại; chi tiết thiết kế nằm trong [bao-cao-pipeline-hallucination-trung-viet.md](bao-cao-pipeline-hallucination-trung-viet.md). Bản tiếng Anh nằm ở [suon-thuyet-trinh-hallucination-trung-viet.md](suon-thuyet-trinh-hallucination-trung-viet.md).

---

## Người 1 · Đặt vấn đề & Phân loại lỗi (Slides 01–04 · ~3 phút)
*Gợi ý: Nguyễn Chánh Chương*

### Slide 01. Trang bìa
**Trên màn hình** · Tiêu đề, tên 4 thành viên và 3 bài báo nền tảng.

**Lời nói** · Xin chào thầy và các bạn. Hôm nay nhóm mình trình bày seminar về đề tài giảm ảo giác (hallucination) trong dịch máy từ tiếng Trung sang tiếng Việt trên mô hình ngôn ngữ lớn. Bài nói dựa trên 3 công trình nền tảng là Benkirane và cộng sự (EMNLP 2024), Sennrich và cộng sự (EACL 2024) và Tang và cộng sự (NAACL 2025), từ đó đề xuất hướng thực nghiệm cho đồ án cuối kỳ.

### Slide 02. Động lực — Vì sao ảo giác dịch thuật làm mất độ tin cậy?
**Trên màn hình** · So sánh hai bảng: bên trái là ví dụ thêm nguyên nhân không có trong nguồn; bên phải là lỗi lặp thật trong Tang et al. (2025, Table 24).

**Lời nói** · Ảo giác trong dịch máy nguy hiểm ở chỗ nó phá vỡ độ trung thực theo hai kiểu rất khác nhau. Nhìn sang bảng bên trái, câu tiếng Trung “会议推迟到周五。” chỉ nói cuộc họp được hoãn đến thứ Sáu. Nhưng một bản dịch tiếng Việt rất trôi chảy lại tự thêm cụm “vì mưa lớn”. Trong tin tức, hợp đồng hay giao tiếp công việc, người đọc không thể nhận ra chi tiết này là bịa nếu không biết tiếng Trung để đối chiếu. Còn bên phải là một lỗi thật được Tang và cộng sự (2025, Appendix J, Table 24) ghi nhận trên mô hình ALMA-7B-R: khi dịch sang tiếng Trung, mô hình bị kẹt và lặp chữ “答案” (đáp án) hàng chục lần.

### Slide 03. Định nghĩa bài toán & Phạm vi
**Trên màn hình** · Trỏ theo sơ đồ: Câu nguồn → Mô hình dịch LLM → Đầu ra đạt yêu cầu (xanh) đối lập với Đầu ra ảo giác (đỏ), rồi bảng 3 loại lỗi và dòng phạm vi đồ án.

**Lời nói** · Dịch máy là chuyển một câu từ ngôn ngữ nguồn sang ngôn ngữ đích sao cho vừa trôi chảy vừa trung thực với nghĩa gốc. Khác với các mô hình dịch truyền thống chỉ học trên cặp câu song ngữ, mô hình ngôn ngữ lớn được huấn luyện để sinh văn bản tự nhiên nên dễ tự điền thêm các chi tiết nghe hợp lý nhưng không có trong câu nguồn. Đây là bài toán tổng quát gặp ở mọi cặp ngôn ngữ. Trong phạm vi đồ án, nhóm tập trung giải quyết cho **cấp câu tiếng Trung hiện đại sang tiếng Việt**, nhằm loại bỏ phần tự bịa như hộp đỏ. Theo Benkirane và cộng sự (2024, §2.2–2.3) và HAT (Chatterjee et al., 2026), nhóm tách riêng lỗi bỏ sót để tránh hệ thống gian lận bằng cách xóa bớt ý đúng, và vẫn chấp nhận các cách diễn đạt khác chữ nhưng giữ đúng nghĩa. Dịch nhiều câu liên hoàn, chiều Việt–Trung hay chỉnh văn phong đều nằm ngoài phạm vi đồ án.

### Slide 04. Các chiều phân loại ảo giác (bấm hiệu ứng 4 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 4 nhánh: Severity → Detachment → Oscillatory loops → Off-target / Writing system.

**Lời nói** · Để biết bộ lọc cần bắt những lỗi nào, nhóm tổng hợp 4 chiều phân loại từ các nghiên cứu.
*(Bước 1)* Thứ nhất là mức độ nặng nhẹ theo bộ dữ liệu HalOmi (Dale et al., 2023): từ thêm 1–2 từ, từ 3 từ trở lên, đến sai gần như cả câu.
*(Bước 2)* Thứ hai là nguồn gốc lỗi ở LLM theo Zhang và cộng sự (HalloMTBench, 2026): tách giữa lệch nguồn (tự bịa thông tin) và lệch chỉ dẫn (không làm theo lệnh dịch).
*(Bước 3)* Thứ ba là lỗi lặp n-gram theo Raunak và cộng sự (2021).
*(Bước 4)* Và thứ tư, đặc thù cho cặp Trung–Việt, là lỗi dịch nhầm ngôn ngữ hoặc để lọt ký tự chữ Hán chưa dịch vào câu tiếng Việt theo Sennrich và cộng sự (2024).
*Chuyển ý:* Vậy với các dạng lỗi này, những nghiên cứu hiện có đang can thiệp vào công đoạn nào của quá trình dịch? Mình xin chuyển sang phần trình bày của bạn Nam.

---

## Người 2 · Tổng quan nghiên cứu (Slides 05–11 · ~5 phút)
*Gợi ý: Phạm Hữu Nam*

### Slide 05. Ba điểm can thiệp trong tài liệu (bấm hiệu ứng 3 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 3 nhánh: Sau dịch → Lúc giải mã → Lúc huấn luyện.

**Lời nói** · Các nghiên cứu hiện nay can thiệp vào ba giai đoạn khác nhau.
*(Bước 1)* Hướng thứ nhất can thiệp **sau khi dịch xong**: Benkirane và cộng sự (2024) dùng LLM hoặc vector câu để phát hiện bản dịch lỗi.
*(Bước 2)* Hướng thứ hai can thiệp **ngay lúc giải mã**: Sennrich và cộng sự (2024) chỉnh điểm xác suất của từng token để ép mô hình bám nguồn.
*(Bước 3)* Hướng thứ ba can thiệp **lúc huấn luyện**: Tang và cộng sự (2025) lọc dữ liệu lỗi rồi tinh chỉnh lại trọng số mô hình bằng CPO. Mỗi hướng đều đánh đổi rõ rệt giữa chi phí huấn luyện và độ trễ khi chạy thật.

### Slide 06. Benkirane et al. (2024): Ba kiến trúc phát hiện trên HalOmi (bấm hiệu ứng 3 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 3 nhánh kiến trúc từ trên xuống: (1) BLASER 2.0-QE SOTA, (2) Embedding đa ngôn ngữ, (3) LLM không tinh chỉnh.

**Lời nói** · Trước khi xem điểm số, ta nhìn qua 3 kiến trúc phát hiện mà Benkirane và cộng sự (EMNLP 2024 Findings) đem lên bàn cân — cả ba đều chỉ nhận câu nguồn và bản dịch, không cần bản dịch mẫu.
*(Bước 1)* Thứ nhất là **BLASER 2.0-QE**, mô hình đánh giá chất lượng không cần bản tham chiếu đang giữ kỷ lục SOTA trên HalOmi.
*(Bước 2)* Thứ hai là 4 mô hình **Embedding đa ngôn ngữ** (`SONAR`, OpenAI `text-embedding-3-large`, `Cohere`, `Mistral`): mã hóa riêng câu nguồn và bản dịch rồi gắn cờ nếu độ tương đồng cosin dưới một ngưỡng chốt trên cặp Đức–Anh (`n = 301`).
*(Bước 3)* Thứ ba là 8 **LLM không tinh chỉnh** (ở `temperature = 0`), hỏi thẳng nhãn nhị phân 0/1 — lưu ý là họ phải loại `Llama3-8B` vì mô hình cỡ 8B không hiểu ổn định yêu cầu chấm ảo giác (§2.3, chú thích 2).

### Slide 07. Benkirane et al. (2024): Kết quả trên cặp giàu & ít tài nguyên (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ biểu đồ gốc `Figure 2` phía trên (hai cụm HRL bên trái cao hẳn so với 4 cụm LRL bên phải), rồi bấm `→` hiện 3 dòng tóm tắt số liệu phía dưới.

**Lời nói** · Đây là kết quả so sánh trên 16 chiều dịch của tập HalOmi (2.558 câu). Nhìn vào hình gốc `Figure 2` ở trên, thấy rất rõ hai cụm giàu tài nguyên (`HRL`) bên trái cao vượt trội so với bốn cụm ít tài nguyên (`LRL`) bên phải.
*(Bước 1)* Cụ thể ở 3 dòng tóm tắt: trên nhóm HRL, `Llama3-70B` đạt trung bình **0,63 MCC** so với **0,46** của `BLASER-QE` (riêng tiếng Trung ở `Figure 15`, `EN→ZH` đạt **0,78** và `ZH→EN` đạt **0,65** với `SONAR`). Sang nhóm LRL, tất cả đều tụt xuống dưới `0,35` (`Claude Sonnet` dẫn đầu nhóm LLM; trên `ES↔YO`, `Opus` đạt **0,28** so với **0,11** của `BLASER-QE`). Và quan trọng là phát hiện xong vẫn chưa sửa được lỗi.

### Slide 08. Sennrich et al. (2024): Giải mã tương phản (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ sơ đồ cơ chế bên trái, rồi bấm `→` hiện biểu đồ so sánh theo nhóm tài nguyên trên M2M-100 từ Tables 1 & 3 (phải).

**Lời nói** · Hướng thứ hai là giải mã tương phản của Sennrich và cộng sự (EACL 2024), không cần huấn luyện lại mô hình. Ở mỗi bước sinh token, mô hình lấy xác suất dưới câu nguồn thật trừ đi xác suất dưới câu nguồn ngẫu nhiên (`λ_src = 0,7`) và nhãn ngôn ngữ sai (`λ_lang = 0,1`).
*(Bước 1)* Biểu đồ bên phải cho thấy sự khác biệt rất rõ giữa các nhóm tài nguyên: nhóm **ít tài nguyên (`X-branch`)** hưởng lợi lớn nhất — lỗi hỏng nặng `chrF2 < 10` giảm từ **13,0% xuống 2,0%** và điểm dịch tăng `+3,3 chrF2`; toàn tập 57 hướng giảm `92%` lỗi lặp vòng. Ngược lại, nhóm **giàu tài nguyên (`High-res`)** vốn đã sạch (`0,0%` lỗi nặng) nên việc trừ xác suất đồng loạt làm tụt nhẹ chất lượng (`−0,6 chrF2`, từ `61,3` xuống `60,7` ở Table 1). Phần thử nghiệm trên LLM (§5) mới chỉ kiểm tra nhánh chống sai ngôn ngữ trên Llama-2 cho Anh–Đức và Anh–Pháp.

### Slide 09. Tang et al. (2025): Sửa hậu kỳ + Tinh chỉnh CPO (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ pipeline 4 bước phía trên, rồi bấm `→` hiện bảng so sánh số liệu từ Tables 4 & 6.

**Lời nói** · Hướng thứ ba của Tang và cộng sự (NAACL 2025) đi theo quy trình 4 bước trên mô hình ALMA-7B-R: dịch hàng triệu câu NewsCrawl, lọc câu lỗi bằng BLASER 2.0-QE, sửa ngoại tuyến để tạo cặp tốt–xấu, rồi huấn luyện Scaled CPO.
*(Bước 1)* Nhìn vào kết quả ở bảng dưới: Scaled CPO trộn dữ liệu ALMA giảm **96% tỷ lệ ảo giác** (từ `0,127%` xuống `0,005%`, vượt trội SFT ở mức `0,078%`) mà vẫn giữ điểm COMET ở `81,6` và không tốn thêm thời gian suy luận. Tuy nhiên rào cản phần cứng rất lớn: Phụ lục B ghi nhận nhóm tác giả tốn khoảng **1.150 giờ GPU V100** chỉ để lọc dữ liệu lỗi cùng cụm **8 GPU H100** để huấn luyện, và mới thử cho chiều từ tiếng Anh đi. Điểm sáng đáng chú ý ở Bước 3 (Table 3) là chiến lược sinh nhiều ứng viên kết hợp xếp hạng lại bằng **LaBSE** đạt tỷ lệ sửa thành công tới **99,6%** — chứng minh hướng sửa dựa trên LaBSE lúc suy luận rất khả thi.

### Slide 10. Bài học về gán nhãn và đánh giá
**Trên màn hình** · Đối chiếu hai khung: HAT (ACL 2026) bên trái và bài học từ Benkirane et al. (2024) bên phải.

**Lời nói** · Về cách đánh giá, bài báo HAT (Chatterjee et al., ACL 2026) nhấn mạnh cần tách ảo giác khỏi lỗi dịch thông thường và khoanh đúng đoạn chữ bị bịa. Kết hợp với cảnh báo từ Benkirane về việc lệch lớp và LLM nhỏ dễ chấm sai, nhóm mình rút ra nguyên tắc: thay vì chỉ bắt giám khảo trả về 0 hoặc 1, phải yêu cầu trả về cấu trúc gồm nhãn, đoạn lỗi và lý do ngắn để người đọc song ngữ kiểm chứng lại được.

### Slide 11. Tổng hợp so sánh & Khoảng trống nghiên cứu
**Trên màn hình** · Đi lần lượt qua 4 hàng trong bảng, dừng ở hàng màu xanh cuối cùng.

**Lời nói** · Đặt cả ba công trình lên cùng một bảng để thấy rõ khoảng trống: Benkirane chỉ phát hiện chứ chưa sửa; Sennrich chạy song song trên mọi câu nên tốn chi phí và dễ làm giảm chất lượng câu vốn đúng; còn Tang đòi hỏi tài nguyên GPU vượt xa khả năng sinh viên và chưa thử cho Trung–Việt. *Chuyển ý:* Vì vậy, nhóm chọn hướng xây dựng một khung lọc và đối chiếu nguồn mang tính tổng quát ở bước suy luận, rồi thích nghi cho cặp Trung–Việt trên Kaggle 2× T4. Bạn Tôn sẽ trình bày thiết kế đề xuất của nhóm.

---

## Người 3 · Dữ liệu & Phương pháp đề xuất (Slides 12–15 · ~3,5 phút)
*Gợi ý: Huỳnh Chí Tôn*

### Slide 12. Thích nghi khung tổng quát cho cặp Trung → Việt
**Trên màn hình** · Chỉ khung câu hỏi nghiên cứu và hai cột đối chiếu: Lõi tổng quát (trái) và Thích nghi Trung–Việt (phải).

**Lời nói** · Câu hỏi nghiên cứu trung tâm mang tính tổng quát: trên cùng tập câu bị gắn cờ và cùng ngân sách **1 lượt sinh để sửa**, việc yêu cầu mô hình đối chiếu bản dịch nháp với câu nguồn có giúp giảm ảo giác tốt hơn dịch lại thông thường (nhánh B) và sửa trực tiếp không đối chiếu (nhánh C) hay không? Phần lõi gồm lọc bằng `LaBSE`, đối chiếu nguồn và đánh giá mù hoàn toàn không phụ thuộc ngôn ngữ. Để thích nghi cho cặp Trung–Việt, nhóm bổ sung kiểm tra rò ký tự Hán, dùng bộ VLSP 2022 và tạo ra một tập đánh giá Trung–Việt chạy gọn trên Kaggle 2× T4.

### Slide 13. Dữ liệu VLSP 2022 & Phương án dự phòng FLORES-200
**Trên màn hình** · Chỉ bảng chia tập Train/Dev/Test và khung lưu ý màu vàng bên dưới.

**Lời nói** · Nhóm sử dụng phần Trung–Việt của bộ VLSP 2022 trong ViBidirectionMT-Eval, gồm hơn 300 nghìn cặp huấn luyện, 1.000 cặp dev và 1.000 cặp test, giữ nguyên chia tập chuẩn và mã ID cố định. Nhóm xác định trước hai hạn chế của dữ liệu: thứ nhất là VLSP chưa có sẵn nhãn ảo giác nên nhóm tự sinh bản dịch rồi gán nhãn; thứ hai là dữ liệu này yêu cầu duyệt quyền tải trên Hugging Face — nếu hết Ngày 2 chưa được duyệt, nhóm sẽ chuyển ngay sang bộ dữ liệu mở **FLORES-200** (`zho_Hans → vie_Latn`, 997 dev và 1.012 devtest) để không bị trễ tiến độ.

### Slide 14. Kiến trúc đề xuất tổng thể (bấm hiệu ứng 4 bước)
**Trên màn hình** · Bấm `→` đi từ trái sang phải qua 4 khối kiến trúc.

**Lời nói** · Đây là kiến trúc tổng thể của hệ thống. Đầu tiên, câu tiếng Trung đi qua mô hình `Qwen2.5-3B-Instruct` ở độ chính xác FP16, giải mã cố định để tạo bản nháp `y0`.
*(Bước 1)* Sau đó bản nháp `y0` đi qua **cổng lọc lai** gồm hai điều kiện OR: kiểm tra Regex xem có lọt ký tự chữ Hán nào không, hoặc độ tương đồng cosin của `LaBSE` có dưới ngưỡng `τ` chốt trên tập dev không.
*(Bước 2–3)* Nếu đạt ngưỡng, tất cả các nhánh đều giữ nguyên `y0` theo đường nét đứt phía trên để không làm hỏng câu sạch. Chỉ những câu bị gắn cờ mới đi vào một lượt sửa ở các nhánh B, C, D.
*(Bước 4)* Cuối cùng, toàn bộ đầu ra được đưa qua bước đánh giá độc lập.

### Slide 15. Thiết kế đối chứng 4 hệ thống A / B / C / D (bấm hiệu ứng 4 bước)
**Trên màn hình** · Bấm `→` mở lần lượt từng dòng A, B, C, D trong bảng.

**Lời nói** · Để bóc tách tác động thật sự của từng bước, nhóm thiết kế 4 nhánh dùng chung checkpoint và chung tập câu gắn cờ:
*(Bước 1)* **Nhánh A** giữ nguyên bản dịch gốc `y0`.
*(Bước 2)* **Nhánh B** dịch lại từ câu tiếng Trung bằng lấy mẫu có seed cố định — cần bật lấy mẫu vì nếu chạy lại đúng câu lệnh và giải mã cố định của A thì kết quả sẽ lặp y hệt `y0`.
*(Bước 3)* **Nhánh C** là đối chứng bóc tách: được xem cả câu nguồn lẫn `y0` rồi viết lại trực tiếp, không có bước liệt kê lỗi.
*(Bước 4)* **Nhánh D** là phương pháp đề xuất: yêu cầu chỉ ra thực thể, ngày tháng hay nguyên nhân thiếu căn cứ trong `y0` trước khi viết lại. So sánh D với B đo hiệu quả cả chiến lược, còn so sánh D với C đo riêng đóng góp của bước đối chiếu nguồn. *Chuyển ý:* Tiếp theo, bạn Trọng sẽ trình bày cách đánh giá và phân tích.

---

## Người 4 · Đánh giá, Phân tích & Hướng phát triển (Slides 16–20 · ~3,5 phút)
*Gợi ý: Bùi Nguyễn Đức Trọng*

### Slide 16. Quy trình chấm LLM-as-a-judge & Kiểm chéo người đọc
**Trên màn hình** · Đi qua 4 dòng: Judge selection, Blinded JSON output, Human validation, Sample budget.

**Lời nói** · Để tránh thiên vị tự chấm và lỗi hiểu sai lệnh ở mô hình nhỏ mà Benkirane đã cảnh báo, nhóm sẽ chọn một LLM giám khảo **khác họ** với `Qwen2.5` và khóa prompt trên tập dev. Khi chấm, tên hệ thống và trạng thái gắn cờ được ẩn hoàn toàn; giám khảo trả về JSON gồm nhãn, loại lỗi, đoạn chữ bịa và lý do. Sau đó, hai người đọc biết Trung–Việt trong nhóm sẽ chấm mù độc lập 30–50 bản dịch để đo hệ số đồng thuận **Cohen's kappa** (xử lý lệch lớp) và độ khớp với giám khảo. Mục tiêu là chấm toàn bộ 1.000 câu test, hoặc rút xuống mẫu ngẫu nhiên 200–300 câu chốt trước nếu vượt ngân sách thời gian.

### Slide 17. Các độ đo đánh giá
**Trên màn hình** · Chỉ qua 3 nhóm độ đo: Hallucination & safety, Translation quality, Detector & runtime.

**Lời nói** · Nhóm đánh giá trên ba nhóm chỉ số:
Nhóm 1 đo độ trung thực gồm tỷ lệ ảo giác (`n/N`), tỷ lệ sửa thành công, tỷ lệ sinh lỗi mới, tỷ lệ rò chữ Hán (`CJK leakage %`) và tỷ lệ đầu ra hỏng phải quay về `y0`.
Nhóm 2 đo chất lượng dịch chung trên toàn bộ 1.000 câu test bằng cả **`chrF++`** (khớp bề mặt) và **`COMET-22`** (độ tương đồng ngữ nghĩa, tránh phạt nhầm các câu tiếng Việt diễn đạt hay nhưng khác chữ).
Nhóm 3 đo hiệu quả bộ lọc bằng `MCC, Precision, Recall` cùng thời gian chạy trên GPU T4.

### Slide 18. Kế hoạch phân tích lỗi & Cổng kiểm tra trên tập dev (bấm hiệu ứng 4 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 4 tình huống phân tích lỗi và dòng cổng kiểm tra 5% bên dưới.

**Lời nói** · Bên cạnh bảng số liệu định lượng có khoảng tin cậy bootstrap, nhóm sẽ mổ xẻ định tính 4 tình huống thật: *(Bước 1)* ca D sửa được lỗi mà B và C giữ nguyên; *(Bước 2)* ca lỗi sống sót qua cả ba nhánh; *(Bước 3)* ca bộ lọc lai bỏ sót vì điểm LaBSE vẫn cao; *(Bước 4)* và ca sửa quá tay làm mất ngày tháng hoặc sinh lỗi mới trên câu vốn đúng. Ngoài ra, ở đợt thử nghiệm 50–100 câu dev, nếu tỷ lệ ảo giác nền dưới 5%, nhóm sẽ bổ sung thêm một mô hình yếu hơn (`Qwen2.5-1.5B` hoặc `NLLB-200`) hoặc một tập câu dài/nhiễu trước khi khóa tập test để đảm bảo đủ ca lỗi so sánh.

### Slide 19. Hướng phát triển theo lỗi quan sát (bấm hiệu ứng 3 bước)
**Trên màn hình** · Bấm `→` mở từng dòng `Lỗi quan sát → Thử nghiệm kế tiếp`.

**Lời nói** · Hướng phát triển sẽ đi thẳng từ kết quả lỗi thực nghiệm: *(Bước 1)* nếu bộ lọc lai sót nhiều lỗi nhỏ, nâng cấp lên mô hình đánh giá không cần bản tham chiếu như `COMETKiwi` hoặc NLI đa ngôn ngữ; *(Bước 2)* nếu bước sửa lúc suy luận vẫn còn dư lỗi, khai thác cặp lỗi–sửa từ tập train 300 nghìn câu để thử `LoRA-SFT / CPO` theo Tang và cộng sự hoặc giải mã tương phản chọn lọc theo Sennrich; *(Bước 3)* và vì phần lõi không phụ thuộc ngôn ngữ, nhóm có thể mở rộng sang dịch cấp đoạn văn hoặc các cặp ngôn ngữ khác như Anh–Việt, Nhật–Việt hay Việt–Trung chỉ bằng cách thay bộ kiểm tra ký tự đặc thù.

### Slide 20. Tài liệu tham khảo
**Trên màn hình** · Giữ trang tài liệu tham khảo để trả lời câu hỏi.

**Lời nói** · Đây là danh sách đầy đủ các bài báo, mô hình, bộ dữ liệu và độ đo nhóm sử dụng. Cảm ơn thầy và các bạn đã lắng nghe, nhóm mình rất mong nhận được câu hỏi và góp ý ạ.

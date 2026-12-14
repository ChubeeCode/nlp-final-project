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

**Lời nói** · Trước tiên, ta cần làm rõ ảo giác trong dịch máy bằng LLM là gì. Khác với các mô hình dịch truyền thống chỉ học trên cặp câu song ngữ, LLM được huấn luyện để sinh văn bản trôi chảy nên dễ tự thêm chi tiết nghe hợp lý nhưng không có trong câu nguồn, hoặc rơi vào vòng lặp từ. Ở bảng trái, câu tiếng Trung chỉ nói cuộc họp hoãn đến thứ Sáu: thêm “vì mưa lớn” là ảo giác; bỏ mất “thứ Sáu” là bỏ sót; còn đổi cách diễn đạt mà giữ nguyên nghĩa là diễn đạt tương đương hợp lệ. Bên phải là ví dụ lỗi thật trong Tang và cộng sự (2025, Table 24), khi ALMA-7B-R lặp chữ “答案” (đáp án) hàng chục lần.

### Slide 03. Các chiều phân loại ảo giác (bấm hiệu ứng 4 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 4 nhánh từ trên xuống dưới.

**Lời nói** · Từ các ví dụ đó, để thiết kế bộ phát hiện và sửa lỗi đúng chỗ, các nghiên cứu phân loại ảo giác theo bốn chiều. *(Bước 1)* HalOmi chia theo mức độ nặng nhẹ: Không lỗi, Cấp từ (1–2 từ), Một phần và Toàn phần (Dale et al., 2023). *(Bước 2)* HalloMTBench tách giữa lệch nguồn (tự bịa thông tin) và lệch chỉ dẫn (phá vỡ lệnh dịch, Zhang et al., 2026). *(Bước 3)* Raunak và cộng sự (2021) đo lỗi lặp n-gram vượt câu nguồn qua chỉ số **TNG** (*Top N-Gram*). *(Bước 4)* Và Sennrich và cộng sự (2024) xử lý lỗi dịch sai ngôn ngữ hoặc chép lại chữ nguồn.

### Slide 04. Các điểm can thiệp trong tài liệu (bấm hiệu ứng 4 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 4 nhánh: Detection → Decoding → Training → Các hướng khác (...).

**Lời nói** · Khi đã gọi tên được các dạng lỗi đó, câu hỏi tiếp theo là: ta có thể can thiệp ở những giai đoạn nào? Seminar này đi sâu vào ba trục chính. *(Bước 1)* Phát hiện sau dịch với Benkirane và cộng sự (2024). *(Bước 2)* Điều chỉnh xác suất lúc giải mã với Sennrich và cộng sự (2024). *(Bước 3)* Tinh chỉnh mô hình lúc huấn luyện với Tang và cộng sự (2025). *(Bước 4)* Ngoài ra còn các hướng bổ trợ như lọc dữ liệu, prompting/RAG hay giải mã MBR. *Chuyển ý:* Tiếp theo, bạn Nam sẽ đi vào trục thứ nhất — **Phát hiện sau dịch** — và trục thứ hai — **Giải mã tương phản**.

---

## Người 2 · Phát hiện (Benkirane) & Giải mã tương phản (Sennrich) (Slides 05–10 · ~5,5 phút)
*Gợi ý: Phạm Hữu Nam*

### Slide 05. Thiết lập thực nghiệm Detection trên HalOmi (Benkirane et al., 2024) (bấm hiệu ứng 3 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 3 dòng: Tập con HalOmi → Gộp nhãn nhị phân → Vì sao dùng MCC.

**Lời nói** · Mình xin bắt đầu với hướng tiếp cận đầu tiên — **Phát hiện ảo giác sau dịch (Detection)**. Trong thực tế, ta không có bản dịch mẫu để đối chiếu và cũng không thể kiểm tra tay từng câu, nên cần một bộ lọc tự động gắn cờ các câu nghi bịa đặt. Bài báo của Benkirane và cộng sự (EMNLP 2024 Findings) đóng vai trò như một **khảo sát thực nghiệm (empirical benchmark)**, đánh giá sức mạnh của các LLM và embedding đa ngôn ngữ so với mốc SOTA **BLASER 2.0-QE**. *(Bước 1)* Để làm phép so sánh đó, tác giả dùng tập **HalOmi** (Dale et al., 2023) — gồm 18 chiều dịch xuôi–ngược giữa các ngôn ngữ giàu và ít tài nguyên, với 2.865 cặp `(câu nguồn, bản dịch)` do người gán nhãn lỗi. Họ lọc bỏ phần nhiễu nhân tạo để giữ đúng bản dịch tự nhiên, lấy 301 cặp Đức–Anh làm tập dev và 16 chiều còn lại (2.558 cặp) làm tập test. *(Bước 2)* Vì từng mức độ nặng/nhẹ có quá ít mẫu, họ gộp cả 3 mức lỗi thành bài toán phân loại nhị phân: `1` (có ảo giác) và `0` (sạch). *(Bước 3)* Và do nhóm giàu tài nguyên có tới 79–94% câu sạch, độ chính xác thông thường dễ gây ngộ nhận nên họ dùng hệ số tương quan Matthews (**MCC**) để chấm điểm.

### Slide 06. Ba kiến trúc phát hiện không cần bản tham chiếu (bấm hiệu ứng 3 bước)
**Trên màn hình** · Bấm `→` mở lần lượt 3 nhánh từ trên xuống.

**Lời nói** · Trên cùng thiết lập nhị phân và thước đo MCC đó, Benkirane và cộng sự đưa ba nhóm kiến trúc vào thử nghiệm — tất cả đều chỉ nhận `(câu nguồn, bản dịch)` mà không cần bản tham chiếu. *(Bước 1)* Mốc SOTA cũ là **BLASER 2.0-QE**, chấm điểm chất lượng liên tục. *(Bước 2)* Nhóm thứ hai là 4 mô hình **Embedding đa ngôn ngữ** (`SONAR`, OpenAI, `Cohere`, `Mistral`): mã hóa riêng nguồn và dịch; nếu bản dịch bịa thêm nghĩa thì vector sẽ lệch nguồn, kéo độ tương đồng cosin xuống dưới ngưỡng `τ`, nên sẽ bị gắn cờ. Đáng chú ý là tác giả chỉ chốt một ngưỡng `τ` duy nhất trên tập dev Đức–Anh (`n = 301`) rồi áp thẳng sang 16 hướng kiểm thử còn lại chứ không tinh chỉnh riêng từng ngôn ngữ. *(Bước 3)* Nhóm thứ ba là 8 **LLM không tinh chỉnh** (`temperature = 0`, như `GPT-4/4o`, `Claude`, `Llama3-70B`), hỏi thẳng nhãn `0/1` mà không cần chỉnh ngưỡng.

### Slide 07. Kết quả phát hiện trên cặp giàu & ít tài nguyên (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ hình gốc `Figure 2` phía trên, rồi bấm `→` hiện 3 dòng tóm tắt phía dưới.

**Lời nói** · Vậy trong ba kiến trúc đó, nhóm nào phát hiện tốt nhất? Nhìn vào `Figure 2`, hai cụm HRL bên trái cao vượt trội so với bốn cụm LRL bên phải. *(Bước 1)* Trên nhóm HRL, `Llama3-70B` đạt trung bình **0,63 MCC** so với **0,46** của `BLASER-QE`, và các mô hình embedding như `GPT emb` hay `SONAR` cũng vượt `BLASER-QE`. Sang nhóm LRL, tất cả đều tụt mạnh xuống dưới `0,40`: `BLASER-QE` vẫn dẫn đầu ở các cặp có tiếng Anh (`EN↔LRL`), nhưng khi bỏ tiếng Anh sang `ES↔LRL` thì tụt xuống `0,17` và `0,06`, thua `Claude Sonnet` và `GPT4o`. Quan trọng hơn, phát hiện cấp câu chỉ mới **gắn cờ** chứ chưa chỉ ra vị trí lỗi và chưa sửa được câu dịch.

### Slide 08. Giải mã tương phản (Sennrich et al., EACL 2024) (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ sơ đồ cơ chế từ 3 đầu vào đến điểm tương phản, rồi bấm `→` hiện công thức.

**Lời nói** · Chính vì phát hiện sau dịch chưa sửa được câu, ta chuyển sang **trục 2: Giảm ảo giác lúc giải mã** của Sennrich và cộng sự (EACL 2024). Ý tưởng cốt lõi là giữ nguyên trọng số mô hình; tại mỗi bước sinh token, ta chạy song song 3 đầu vào qua cùng mô hình để phạt các token vẫn có xác suất cao dưới câu nguồn ngẫu nhiên hoặc ngôn ngữ sai. Chẳng hạn như trên hình, để dịch *“I like apples”* sang tiếng Pháp, ta đối chiếu với câu nguồn ngẫu nhiên (*“The train is late” → French*) và ngôn ngữ đích sai (*“I like apples” → Spanish*). *(Bước 1)* Theo công thức, việc trừ đi hai xác suất tương phản (`λ_src = 0,7`, `λ_lang = 0,1`) giúp mô hình xuất ra đúng *“J’aime les pommes”*.

### Slide 09. Kết quả theo nhóm tài nguyên (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ biểu đồ `Table 3` bên trái, rồi bấm `→` hiện 3 dòng tóm tắt bên phải.

**Lời nói** · Khi áp dụng cơ chế giải mã tương phản đó lên `M2M-100` và `SMaLL-100` qua **57 hướng dịch** của `Flores-101`, kết quả phân hóa rất rõ theo mức tài nguyên. *(Bước 1)* Ở đây, `chrF2` đo độ trùng khớp **character n-gram** (`nw = 0`, không dùng word n-gram), và ngưỡng `chrF2 < 10` chỉ là **chỉ báo thô (proxy)** cho các bản dịch lỗi nặng hoặc lạc ngôn ngữ — không phải nhãn ảo giác do người gán. Nhóm ít tài nguyên (`LRL X-branch`) hưởng lợi lớn nhất: tỷ lệ `chrF2 < 10` giảm từ **13,0% xuống 2,0%** và điểm dịch tăng `+3,3 chrF2`, còn lỗi lặp **TNG** giảm 75–92% trên toàn tập. Ngược lại, nhóm giàu tài nguyên vốn đã sạch (`0,0%` lỗi nặng) nên chịu mức phạt đồng loạt lại bị tụt nhẹ `−0,6 chrF2` (`61,3 → 60,7`, Table 1).

### Slide 10. Thử nghiệm bóc tách, LLM & Giới hạn thực tế (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ bảng `Table 5` bên trái, rồi bấm `→` hiện 3 dòng bên phải.

**Lời nói** · Từ sự phân hóa đó, tác giả kiểm tra thêm chi phí tối thiểu và khả năng chạy trên LLM. Ở `Table 5`, chỉ dùng **1 câu tương phản ngẫu nhiên** đã thu được hầu hết mức cải thiện (`+1,34 chrF2`), tăng lên 2–3 câu chỉ thêm `0,1`. *(Bước 1)* Trên LLM (`Figure 2` bên trái), họ thử nghiệm nhánh chống sai ngôn ngữ trên `Llama-2 Chat` cho Anh–Đức và Anh–Pháp, giúp giảm tỷ lệ dịch lạc ngôn ngữ từ **~6–9% xuống 0–2%** khi tăng `λ_lang` tới `0,7`. Nhìn chung, phương pháp này chạy song song cho **mọi câu** nên tốn độ trễ, cần truy cập xác suất token và làm giảm nhẹ câu sạch. *Chuyển ý:* Để khắc phục nhược điểm độ trễ lúc suy luận, bạn Tôn sẽ trình bày **trục 3: Can thiệp lúc huấn luyện** của Tang và cộng sự (2025).

---

## Người 3 · Tối ưu hóa lúc huấn luyện (Tang) & Tổng hợp (Slides 11–15 · ~4,5 phút)
*Gợi ý: Huỳnh Chí Tôn*

### Slide 11. Vì sao cần xây dữ liệu ưu tiên tập trung vào ảo giác?
**Trên màn hình** · Trỏ theo 4 bước từ NewsCrawl đến Scaled CPO.

**Lời nói** · Tiếp nối phần giải mã của bạn Nam, mình trình bày **trục 3: Can thiệp lúc huấn luyện (Training-time)** qua bài báo của Tang và cộng sự (NAACL 2025). Mục tiêu của họ là triệt tiêu ảo giác ngay trong trọng số để không tốn thêm độ trễ khi dịch thật. Vì ảo giác tự nhiên ở LLM mạnh rất hiếm (chỉ `0,13%` trên `ALMA-7B-R`), dữ liệu ưu tiên thông thường không đủ để mô hình học tránh lỗi. Do đó họ xây quy trình 4 bước: dịch 2–10 triệu câu NewsCrawl, lọc lỗi bằng `BLASER 2.0-QE` (`HS ≥ 0,5`), sửa ngoại tuyến tạo 16.612 bộ ba ưu tiên rồi tinh chỉnh bằng Scaled CPO trộn dữ liệu ALMA.

### Slide 12. Bước sửa hậu kỳ & Vai trò của LaBSE (Step 3) (bấm hiệu ứng 1 bước)
**Trên màn hình** · Chỉ bảng `Tables 3 & 14` bên trái, rồi bấm `→` hiện 2 dòng giải thích bên phải.

**Lời nói** · Bước 3 tạo bản sửa sạch bằng cách nào? `Table 3` so sánh các chiến lược trên tập dev chứa lỗi. *(Bước 1)* Nhóm tác giả dùng **Epsilon sampling** (`ε = 0,02`): ở mỗi bước sinh token, chỉ giữ lại các token có xác suất `p ≥ 0,02` rồi mới lấy mẫu 40 ứng viên. Cách lọc đuôi xác suất thấp này vừa chặn bớt token rác, vừa đủ đa dạng để bản dịch sạch xuất hiện trong 40 ứng viên. Sau đó `LaBSE` xếp hạng lại 40 ứng viên theo độ khớp nghĩa với câu nguồn, đạt tỷ lệ sửa **99,6%**, vượt qua COMET và chrF. Lưu ý ở đây `LaBSE` đóng vai trò **xếp hạng lại ứng viên**, khác với việc dùng làm cổng lọc đầu vào.

### Slide 13. Scaled CPO và trộn dữ liệu chất lượng chung (bấm hiệu ứng 3 bước)
**Trên màn hình** · Chỉ hai phương trình (Eq. 7–8) và chú giải ký hiệu, rồi bấm `→` mở lần lượt 3 dòng bên dưới.

**Lời nói** · Bước 4 huấn luyện bằng hàm mất mát Scaled CPO gồm hai phương trình. *(Bước 1)* Trong **Eq. 7**, phần mở rộng `β log[φ(x, y_p) / φ(x, y_d)]` được cộng **trực tiếp vào bên trong hàm sigmoid** của loss ưu tiên `L′_P`, giúp cân trọng số từng cặp theo mức chênh lệch chất lượng giữa bản sạch `y_p` và bản lỗi `y_d`. *(Bước 2)* Sang **Eq. 8**, `L′_P` mới được cộng thêm `L_NLL` để giữ độ trôi chảy trên `y_p` — nếu chỉ dùng `L′_P` đơn lẻ mô hình bị sụp đổ (`3,556% HR`, Table 6). *(Bước 3)* Và nếu chỉ học trên cặp ảo giác (`M_p`), điểm COMET trên WMT'23 bị tụt `1,0` điểm (`81,8 → 80,8`), nên tác giả trộn thêm dữ liệu ưu tiên chung `D_alma` (`M_{p+a}`) để giữ COMET ở `81,6`.

### Slide 14. Giảm 96% ảo giác nhưng chi phí ngoại tuyến rất lớn
**Trên màn hình** · Chỉ tách rõ hai bảng: Kết quả test `Table 4` (trái) và Phép bóc tách trên dev `Table 6` (phải), cùng khung chi phí bên dưới.

**Lời nói** · Ta cần tách rõ hai phép đánh giá trên slide này. Ở bảng trái trên **tập kiểm thử (Table 4)**, `Scaled CPO + ALMA` giảm **96% tỷ lệ ảo giác** (từ `0,127%` xuống `0,005%`) và giữ nguyên COMET `81,6` với độ trễ suy luận bằng 0. Còn ở bảng phải là **phép bóc tách trên tập dev (Table 6)** để so sánh các biến thể hàm mất mát: `L′_CPO` (`0,005%`) vượt trội so với chỉ dùng `SFT` (`0,078%`) hay chỉ dùng preference loss (`3,556%`). Tuy nhiên cái giá ngoại tuyến rất nặng: lọc dữ liệu tốn **~1.150 giờ GPU V100**, huấn luyện cần **8 GPU H100**, phụ thuộc `BLASER 2.0-QE` và mới đánh giá chiều từ tiếng Anh đi.

### Slide 15. Tổng hợp bài học qua 3 phương pháp (bấm hiệu ứng 1 bước)
**Trên màn hình** · Đi qua 3 dòng bảng tổng hợp, rồi bấm `→` hiện khung rút ra cho đồ án.

**Lời nói** · Đặt cả ba nghiên cứu lên cùng một bảng: phát hiện đơn lẻ chưa sửa được lỗi; giải mã tương phản chạy trên mọi câu gây tụt điểm câu sạch; còn CPO vượt quá tài nguyên GPU của nhóm và chưa thử cho Trung–Việt. *(Bước 1)* Từ đây nhóm rút ra giả thuyết sửa có chọn lọc ở bước suy luận, bạn Trọng sẽ trình bày đề xuất cụ thể của nhóm.

---

## Người 4 · Đề xuất đồ án, Kết luận & Tài liệu tham khảo (Slides 16–20 · ~3 phút)
*Gợi ý: Bùi Nguyễn Đức Trọng*

### Slide 16. Thích nghi cho cặp Trung → Việt ở bước suy luận (bấm hiệu ứng 3 bước)
**Trên màn hình** · Khung **Hypothesis** hiện sẵn phía trên; bấm `→` mở lần lượt 3 chặng sơ đồ: (1) Data → Draft → Gate, (2) Clean vs. 4 nhánh sửa A/B/C/★D, (3) Evaluation.

**Lời nói** · Từ các bài học trên, đây là toàn cảnh giả thuyết và quy trình thực nghiệm của nhóm cho cặp Trung → Việt: nếu chỉ gắn cờ các bản nháp nghi ngờ rồi yêu cầu LLM **đối chiếu bản nháp với câu nguồn trước khi viết lại**, liệu 1 lượt sửa có giảm ảo giác tốt hơn dịch lại mù mà không làm hỏng câu sạch? *(Bước 1)* Từ dữ liệu `VLSP 2022`, `Qwen2.5-3B` dịch nháp 1 lượt `y₀`, sau đó đi qua cổng lọc chọn lọc kiểm tra sót chữ Hán hoặc độ lệch `LaBSE < τ`. *(Bước 2)* Câu sạch giữ nguyên `y₀` cho cả 4 nhánh mà không tốn thêm lượt gọi; chỉ các câu bị gắn cờ mới chạy đối chứng 1 lượt sửa giữa A (gốc), B (dịch lại mù), C (sửa thẳng) và **D (đối chiếu nguồn rồi viết lại)**. *(Bước 3)* Cuối cùng cả câu sạch và câu đã sửa đều được đánh giá mù theo 3 trục: tỷ lệ ảo giác, chất lượng dịch và tác dụng phụ. Nhóm lưu ý rõ: dùng `LaBSE` làm cổng lọc đầu vào và khả năng tự kiểm chứng của mô hình 3B là giả thuyết cần kiểm chứng thực nghiệm trên Kaggle 2× T4.

### Slide 17. Bộ dữ liệu VLSP 2022 & Cấu trúc mẫu đánh giá
**Trên màn hình** · Bảng chi tiết 3 tập VLSP 2022 ở trên; 2 khung minh họa cụ thể 1 mẫu gốc (trái) → bản ghi sau khi sinh & gán nhãn (phải) ở dưới.

**Lời nói** · Về dữ liệu, nhóm sử dụng cặp Trung → Việt trong **VLSP 2022** (`ViBidirectionMT-Eval`) với 3 tập chính thức tách biệt: 300.348 câu train (cho ví dụ few-shot hoặc tinh chỉnh `LoRA-SFT / CPO` tùy chọn), 1.000 câu dev để tinh chỉnh ngưỡng `LaBSE τ` và chốt prompt, cùng 1.000 câu test hoàn toàn độc lập để đánh giá A/B/C/D. Như minh họa ở dưới, vì VLSP gốc chỉ cung cấp cặp song ngữ `(source_zh, ref_vi)` chưa có nhãn ảo giác, nên nhóm sẽ cho `Qwen2.5-3B` dịch tạo `final_vi`, ghi lại tín hiệu cổng lọc `gate` và gán nhãn JSON bằng LLM giám khảo để hình thành tập đánh giá hoàn chỉnh.

### Slide 18. Đánh giá thành công: Ảo giác, Chất lượng dịch & Chi phí (bấm hiệu ứng 3 bước)
**Trên màn hình** · Bấm `→` xổ lần lượt 3 hàng từ trên xuống dưới: `Q1` (Giảm ảo giác) → `Q2` (Chất lượng dịch) → `Q3` (Chi phí từng nhánh).

**Lời nói** · Để chứng minh nhánh nào thật sự thắng, nhóm đánh giá theo ba câu hỏi từ trên xuống dưới. *(Bước 1 — Q1)* Nhánh nào giảm ảo giác tốt nhất mà không đẻ thêm lỗi mới, sót chữ Hán hay lỗi fallback? Ta chấm mù hoàn toàn bằng LLM giám khảo đủ mạnh (> 8B, khác họ Qwen, xuất kèm đoạn lỗi + lý do), so lần lượt `A → B → C → D` trên cùng các câu bị gắn cờ. *(Bước 2 — Q2)* Giảm ảo giác có làm tụt chất lượng dịch không? Ta đo `chrF++` và `COMET-22` trên đủ 1.000 câu test để đảm bảo nhánh sửa không cắt bớt nghĩa nguồn. *(Bước 3 — Q3)* Chi phí tính toán từng nhánh ra sao? Trên cùng cấu hình Kaggle 2× T4, nhánh A tốn `N` lượt; B và C tốn `N + K` lượt cho đúng `K` câu bị gắn cờ; còn nhánh đề xuất D cũng chỉ tốn `N + K` lượt cộng thêm 1 dòng soi lỗi ngắn. Cuối cùng, nếu pilot trên dev có tỷ lệ ảo giác dưới 5%, nhóm sẽ bổ sung mô hình yếu hơn hoặc tập câu nhiễu trước khi khóa test.

### Slide 19. Kết luận: Những điều cốt lõi rút ra từ 3 nghiên cứu (bấm hiệu ứng 3 bước)
**Trên màn hình** · Bấm `→` mở từng dòng tổng kết qua 3 trục: Detection → Decoding → Training.

**Lời nói** · Tổng kết lại những gì ba nghiên cứu đã chứng minh và để ngỏ: *(Bước 1)* Về **Detection** (Benkirane, 2024), embedding và LLM lớn giúp gắn cờ lỗi ở nhóm giàu tài nguyên mà không cần bản tham chiếu, nhưng chưa định vị hay sửa được câu lỗi. *(Bước 2)* Về **Decoding** (Sennrich, 2024), giải mã tương phản giảm mạnh lỗi lặp mà không cần train, nhưng áp dụng đồng loạt gây tốn độ trễ và tụt nhẹ điểm câu sạch. *(Bước 3)* Về **Training** (Tang, 2025), Scaled CPO giảm 96% ảo giác với độ trễ test bằng 0, nhưng đẩy toàn bộ chi phí lọc và GPU về khâu ngoại tuyến. Như vậy, giảm ảo giác luôn là bài toán đánh đổi giữa độ phủ phát hiện, độ trễ suy luận và chi phí huấn luyện. Các hướng nâng cấp chi tiết cho đồ án nhóm xin trao đổi thêm ở phần Q&A.

### Slide 20. Tài liệu tham khảo
**Trên màn hình** · Giữ nguyên trang tài liệu tham khảo khi trả lời Q&A.

**Lời nói** · Đây là danh sách đầy đủ các bài báo, mô hình, bộ dữ liệu và độ đo nhóm sử dụng. Cảm ơn thầy và các bạn đã lắng nghe, nhóm mình rất mong nhận được câu hỏi và góp ý ạ.

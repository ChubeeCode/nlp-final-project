# Sườn seminar giảm hallucination trong dịch máy Trung → Việt

**Tên đề tài:** Xây dựng tập đánh giá và giảm hallucination bằng dịch lại có đối chiếu nguồn cho dịch máy Trung → Việt.

**Bố cục:** 15 slide, gồm trang tiêu đề và tài liệu tham khảo. Thời lượng gợi ý 14–15 phút nếu lớp chưa ấn định thời gian. Seminar trình bày thiết kế và kế hoạch thực nghiệm. Những ví dụ minh họa trong sườn được tạo để giải thích bài toán. [Yêu cầu seminar](LM-code_requirements.pdf) · [Báo cáo pipeline chi tiết](bao-cao-pipeline-hallucination-trung-viet.md)

**Mạch dẫn:** Một bản dịch tự thêm thông tin → xác định lỗi → xem các nghiên cứu can thiệp ở đâu → giải thích phương pháp nhóm chọn → dùng cùng một tập câu để kiểm tra hiệu quả.

## Phần I. Cho người nghe thấy vấn đề

### Slide 01. Tiêu đề và câu hỏi mở đầu

**Trên slide:** Tên đề tài, tên nhóm và thành viên, cặp ngôn ngữ Trung → Việt.

**Nói và chuyển:** “Khi bản dịch tiếng Việt đọc rất tự nhiên, làm sao biết mô hình có tự thêm thông tin? Hãy xem một câu ngắn.”

### Slide 02. Một bản dịch trôi chảy đã thêm gì?

**Trên slide:** Đặt ba dòng cạnh nhau để người nghe không biết tiếng Trung vẫn theo được.

| Dòng | Nội dung |
| --- | --- |
| Câu nguồn | `会议推迟到周五。` |
| Nghĩa của câu nguồn | Cuộc họp được hoãn đến thứ Sáu. |
| Bản dịch máy minh họa | Cuộc họp được hoãn đến thứ Sáu **vì mưa lớn**. |

**Nói và chuyển:** Chiếu bản dịch trước, rồi tô đậm “vì mưa lớn”. Giải thích rằng người đọc bản tin có thể tin đây là nguyên nhân thật và truyền đạt nó cho người khác. “Nhóm cần xác định loại lỗi này trước khi thiết kế cách sửa.”

### Slide 03. Phạm vi, đầu vào và đầu ra

**Trên slide:** Câu nguồn tiếng Trung hiện đại → hệ thống dịch → bản dịch tiếng Việt cuối. Dùng lại ví dụ ở slide 02 để phân biệt ba trường hợp.

- **Tự thêm:** “Cuộc họp được hoãn đến thứ Sáu vì mưa lớn.” Gắn nhãn hallucination cho chi tiết thiếu căn cứ.
- **Bỏ sót:** “Cuộc họp được hoãn.” Ghi riêng lỗi mất mốc thời gian.
- **Diễn đạt tương đương:** “Cuộc họp được dời sang thứ Sáu.” Chấp nhận vì giữ nghĩa nguồn.

**Nói và chuyển:** “Nhóm đánh giá ở cấp câu và có thể lưu thêm đoạn sai để phân tích. Khi đã biết lỗi cần tìm là gì, câu tiếp theo là nên can thiệp vào lúc nào.”

## Phần II. Đi từ ba paper đến phương án của nhóm

### Slide 04. Ba paper can thiệp ở đâu?

**Trên slide:** Vẽ trục **huấn luyện → giải mã → sau khi dịch**. Mỗi điểm đặt một paper và một ý chính.

| Paper | Ý tưởng | Điều kiện hoặc giới hạn |
| --- | --- | --- |
| Tang và cộng sự | Tạo cặp bản dịch lỗi–đã sửa và dùng CPO để giảm lỗi qua tinh chỉnh. | Cần thu đủ cặp có chất lượng để huấn luyện. [2] |
| Sennrich và cộng sự | Đổi điểm token trong lúc giải mã để bản dịch phụ thuộc hơn vào đúng nguồn. | Cần truy cập và điều chỉnh điểm token lúc sinh. [3] |
| Benkirane và cộng sự | Dùng LLM hoặc độ tương đồng embedding để phát hiện lỗi trên bản dịch đã sinh. | Phát hiện ở cấp câu và cần một bước sửa để thay đổi đầu ra. [1] |

**Nói và chuyển:** “Nhóm lấy cách gắn cờ từ hướng phát hiện và ý tưởng tạo bản dịch thay thế từ Tang. Trong thời gian của đồ án, cả hai có thể thử ngay trên mô hình có sẵn.”

### Slide 05. Nhóm đề xuất gì và kiểm chứng điều gì?

**Trên slide:** Hai đầu ra dự kiến gồm **tập đánh giá Trung → Việt có nhãn do LLM tạo** và **phương pháp dịch lại có đối chiếu nguồn**. Chốt câu hỏi nghiên cứu ngay trên slide: *Với cùng những câu bị gắn cờ, việc đối chiếu bản dịch cũ với câu nguồn có giảm lỗi tốt hơn dịch lại thông thường và sửa trực tiếp không?*

**Nói và chuyển:** “Thiết kế chính chạy bằng suy luận, phù hợp với 2× T4 và khoảng 2–3 tuần. Muốn so sánh công bằng, trước hết phải chọn cùng nguồn dữ liệu cho các cấu hình.”

## Phần III. Từ VLSP đến bản dịch đã sửa

### Slide 06. VLSP 2022 cho nhóm những gì?

**Trên slide:** ViBidirectionMT-Eval, phần Trung–Việt của VLSP 2022. Chiếu cấu trúc `ID | câu nguồn Trung | bản tham chiếu Việt` bằng một mẫu minh họa. Bảng nhỏ ghi **300.348 train**, **1.000 dev**, **1.000 test**. [4]

**Nói và chuyển:** “Nhóm dùng dev để chốt ngưỡng và prompt, dùng test để so sánh đầu ra. Train dành cho mở rộng nếu tinh chỉnh. Bản dịch tham chiếu giúp đo chất lượng dịch. Để đo hallucination, nhóm còn cần sinh bản dịch máy rồi chấm chính những bản dịch đó.”

### Slide 07. Tập đánh giá được tạo bằng LLM-as-a-judge

**Trên slide:** Sơ đồ **câu nguồn + một bản dịch máy → LLM giám khảo → nhãn + đoạn nghi lỗi + lý do**. Ví dụ: `hallucination` · “vì mưa lớn” · câu nguồn không nêu nguyên nhân. [1], [5]

**Nói:** “Giám khảo đọc câu Trung và từng bản dịch Việt riêng lẻ. Các bản dịch được chấm bằng cùng prompt, cùng tiêu chí và ẩn tên cấu hình. Nhóm chốt prompt trên dev và ưu tiên checkpoint giám khảo khác với mô hình dịch. Hai người đọc Trung–Việt chấm độc lập 30–50 bản dịch để kiểm tra nhãn của LLM.”

**Chuyển:** “Đó là bước chấm để đánh giá. Trong pipeline, LaBSE đảm nhiệm một việc khác: chọn câu nào cần dịch lại.”

### Slide 08. Pipeline xử lý một câu như thế nào?

**Trên slide:** Sơ đồ **câu Trung → mô hình dịch → bản dịch gốc → LaBSE chấm độ gần nghĩa → giữ nguyên hoặc dịch lại → bản dịch cuối**. Tô màu hai điểm **gắn cờ** và **thay bản dịch**. Đặt LLM giám khảo ở ngoài luồng dịch, nhận đầu ra để đánh giá. [1], [6]

**Nói:** “LaBSE biểu diễn hai câu trong cùng không gian vector. Nếu cosine thấp hơn ngưỡng đã chốt trên dev, câu được chọn để sửa. Cosine đo tương đồng toàn câu nên vẫn có thể bỏ sót một chi tiết tự thêm. Hallucination giảm khi lượt sửa tạo được bản dịch tốt hơn và thay bản dịch cũ.”

**Chuyển:** “Vậy mô hình được yêu cầu làm gì khác ở lượt sửa?”

### Slide 09. Phương pháp sửa có đối chiếu nguồn

**Trên slide:** Ba ô nối tiếp **đọc bản dịch cũ → kiểm tra chi tiết trong câu nguồn → viết lại**. Dùng lại đúng ví dụ slide 02.

1. Bản dịch cũ nói “vì mưa lớn”.
2. Đối chiếu cho thấy nguồn chỉ nêu thời điểm hoãn.
3. Bản dịch sửa là “Cuộc họp được hoãn đến thứ Sáu.”

**Nói và chuyển:** “Prompt yêu cầu chú ý người, địa điểm, số liệu, thời gian và nguyên nhân. Đây là ví dụ minh họa cơ chế sửa. Để biết bước đối chiếu có tạo khác biệt trên dữ liệu thật, nhóm so sánh với hai cách khác là dịch lại thông thường và sửa trực tiếp.” [2]

## Phần IV. Từ phương pháp đến bằng chứng

### Slide 10. Bốn cấu hình thực nghiệm A/B/C0/C

**Trên slide:**

| Cấu hình | Xử lý đầu ra |
| --- | --- |
| **A. Dịch gốc** | Trả bản dịch ban đầu cho mọi câu. Đây là baseline. |
| **B. Dịch lại thường** | Với câu bị gắn cờ, dịch lại từ câu Trung gốc. |
| **C0. Sửa trực tiếp** | Với câu bị gắn cờ, dùng câu Trung và bản dịch cũ để viết lại ngay. |
| **C. Dịch lại có đối chiếu** | Với cùng các câu bị gắn cờ, đối chiếu từng chi tiết của bản dịch cũ với câu Trung rồi viết lại. |

**Nói:** “Cả bốn cấu hình xuất phát từ cùng bản dịch gốc. B, C0 và C dùng cùng mô hình và một lượt sinh lại cho mỗi câu gắn cờ. So sánh C với C0 để đo đóng góp của bước đối chiếu, với B để đánh giá cả chiến lược và với A để xem tác động trên đầu ra toàn hệ thống.”

**Chuyển:** “Bây giờ cần tiêu chí để biết bản dịch đã cải thiện, vì một lượt sửa cũng có thể tạo lỗi mới.”

### Slide 11. Nhóm đo điều gì trên test?

**Trên slide:** Hai nhóm chỉ số, kèm mẫu số.

| Câu hỏi | Chỉ số |
| --- | --- |
| Lỗi giảm bao nhiêu? | **Hallucination Rate theo LLM-as-a-judge** = số bản dịch bị gắn nhãn lỗi / số câu có kết quả chấm hợp lệ chung. Kèm số câu **có lỗi → hết lỗi** và **không lỗi → phát sinh lỗi**. |
| Chất lượng dịch chung thay đổi thế nào? | **chrF++** đo độ khớp bề mặt với bản tham chiếu và **COMET** đo chất lượng ngữ nghĩa trên toàn bộ 1.000 câu test. [7], [8] |

**Nói:** “Ưu tiên dùng LLM chấm cả 1.000 câu. Nếu pilot cho thấy vượt ngân sách, nhóm chốt trước một mẫu ngẫu nhiên 200–300 ID, giữ cùng mẫu cho A/B/C0/C và báo số ca giám khảo chưa kết luận được. chrF++ và COMET vẫn chạy trên toàn bộ test. MCC chỉ dùng nếu nhóm phân tích riêng mức độ khớp giữa cờ LaBSE và nhãn giám khảo.”

**Chuyển:** “Điểm số cho thấy mức thay đổi. Xem từng ca cho biết phương pháp sửa được gì và gây thêm lỗi ở đâu.”

### Slide 12. Nhóm sẽ đọc các ca lỗi như thế nào?

**Trên slide:** Bốn ô **C sửa được lỗi mà B và C0 giữ lại**, **cả ba nhánh sửa đều thất bại**, **LaBSE bỏ sót**, **dịch lại làm hỏng câu vốn đúng**. Chuẩn bị mẫu bảng gồm câu nguồn, A/B/C0/C, đoạn nghi lỗi và lý do giám khảo đưa ra.

**Nói:** “Nếu HR giảm mà mất thêm chi tiết nguồn hoặc chrF++ hay COMET giảm, nhóm phải giải thích đánh đổi đó. Các ví dụ trên slide là minh họa cách đọc. Số liệu thực nghiệm sẽ điền sau khi chạy test.”

**Chuyển:** “Phần còn lại là chạy thử, khóa thiết lập và đủ thời gian chấm đầu ra.”

## Phần V. Kế hoạch và kết luận

### Slide 13. Kế hoạch 2–3 tuần trên Kaggle 2× T4

**Trên slide:** Timeline với đầu ra của từng tuần.

- **Tuần 1:** Mở dữ liệu VLSP, thử 50–100 câu dev, đo tốc độ và VRAM, thử rubric giám khảo, khóa prompt và ngưỡng. Nếu HR trên pilot dưới 5%, bổ sung mô hình dịch hoặc tập câu dài/nhiễu trước khi khóa test.
- **Tuần 2:** Chạy A/B/C0/C trên test. Chấm bằng LLM, kiểm tra mẫu nhãn và tổng hợp HR, chrF++ và COMET, viết phân tích lỗi.
- **Tuần 3 nếu có:** Tăng số câu được chấm hoặc kiểm tra độ nhạy với LLM giám khảo thứ hai. LoRA-SFT/CPO là hướng mở rộng nếu đã có đủ cặp từ train và đủ thời gian chạy đối chứng. [2]

**Nói và chuyển:** “Mốc hoàn thành là bảng so sánh A/B/C0/C, tập có nhãn tự động và ví dụ cho từng kiểu lỗi. Quay lại câu họp bị hoãn để chốt điều nhóm muốn kiểm chứng.”

### Slide 14. Trở lại ví dụ mở đầu

**Trên slide:** Đặt **“vì mưa lớn”** trong bản dịch cũ cạnh bản dịch đã bỏ chi tiết này. Bên dưới là câu hỏi: *Trên cùng những câu bị gắn cờ, cách đối chiếu nguồn có sửa được nhiều lỗi hơn mà vẫn giữ chất lượng dịch không?*

**Nói:** “Một ví dụ cho thấy lỗi và cách sửa. Đồ án sẽ kiểm tra hiệu quả của cách sửa đó trên cùng tập câu, bằng cùng một giám khảo cho cả bốn cấu hình.”

### Slide 15. Tài liệu tham khảo

1. [Benkirane và cộng sự, 2024. Machine Translation Hallucination Detection for Low and High Resource Languages using Large Language Models.](machine-translation-hallucination-detection.pdf)
2. [Tang, Chatterjee và Garg, 2025. Mitigating Hallucinated Translations in Large Language Models with Hallucination-focused Preference Optimization.](mitigating-hallucinated-translation-in-llms.pdf)
3. [Sennrich, Vamvas và Mohammadshahi, 2024. Mitigating Hallucinations and Off-target Machine Translation with Source-Contrastive and Language-Contrastive Decoding.](2024.eacl-short.4.pdf)
4. [VLSP 2022 / ViBidirectionMT-Eval, dataset card.](https://huggingface.co/datasets/VLSP2023-MT/ViBidirectionMT-Eval)
5. [Chatterjee và cộng sự, 2026. HAT: Hallucination Annotation for Translation.](https://aclanthology.org/2026.acl-long.721/)
6. [Feng và cộng sự, 2022. Language-agnostic BERT Sentence Embedding.](https://aclanthology.org/2022.acl-long.62/)
7. [Popović, 2017. chrF++: words helping character n-grams.](https://aclanthology.org/W17-4770/)
8. [Rei và cộng sự, 2022. COMET-22.](https://aclanthology.org/2022.wmt-1.52/)

Ghi nguồn trực tiếp trên slide có hình, bảng hoặc số liệu lấy từ paper. Nếu cần rút thời lượng, nói gọn phần tổng quan ở slide 04 và kế hoạch ở slide 13. Dành phần lớn thời gian cho **slide 07–12**, nơi người nghe cần phân biệt bộ gắn cờ, bước sửa và giám khảo.

[1]: https://aclanthology.org/2024.findings-emnlp.564/
[2]: https://aclanthology.org/2025.naacl-long.175/
[3]: https://aclanthology.org/2024.eacl-short.4/
[4]: https://huggingface.co/datasets/VLSP2023-MT/ViBidirectionMT-Eval
[5]: https://aclanthology.org/2026.acl-long.721/
[6]: https://aclanthology.org/2022.acl-long.62/
[7]: https://aclanthology.org/W17-4770/
[8]: https://aclanthology.org/2022.wmt-1.52/

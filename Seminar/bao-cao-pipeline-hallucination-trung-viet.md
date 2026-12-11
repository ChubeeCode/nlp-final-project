# Xây dựng tập đánh giá và giảm hallucination bằng dịch lại có đối chiếu nguồn cho dịch máy Trung → Việt

**Thiết kế đồ án NLP cuối kỳ · VLSP 2022 · Kaggle 2× T4 · 2–3 tuần**

## 1. Mục tiêu và đóng góp

Đồ án nghiên cứu hallucination khi dịch **tiếng Trung hiện đại sang tiếng Việt**. Một bản dịch có hallucination khi nó đưa vào nội dung không có căn cứ trong nguồn hoặc sinh một đoạn tách khỏi nội dung nguồn. Ví dụ, câu Trung chỉ nói cuộc họp bị hoãn đến thứ Sáu, còn bản dịch thêm rằng cuộc họp bị hoãn *vì mưa lớn*. Câu dịch vẫn trôi chảy, nhưng nguyên nhân được tự thêm.

Đề tài có hai đầu ra. Thứ nhất là **một tập đánh giá có nhãn do LLM-as-a-judge tạo**, được xây dựng bằng cách cho mô hình dịch các câu từ VLSP 2022 rồi đánh dấu hallucination trên bản dịch máy. Thứ hai là **một quy trình dịch lại có đối chiếu nguồn**. Quy trình dùng embedding để chọn câu nghi lỗi, sau đó yêu cầu mô hình kiểm tra căn cứ của bản dịch cũ trong câu nguồn trước khi viết lại.

**Câu hỏi nghiên cứu chính:** Với cùng các câu bị gắn cờ và cùng một lượt gọi mô hình để sửa, việc đối chiếu bản dịch cũ với câu nguồn có giảm hallucination hiệu quả hơn dịch lại thông thường không? Câu hỏi phụ là chất lượng dịch chung, số lỗi mới và thời gian suy luận thay đổi bao nhiêu so với bản dịch gốc.

Thiết kế chính dùng mô hình có sẵn và hoàn thành được bằng suy luận. LoRA-SFT và CPO là hướng mở rộng cho tuần thứ ba, tùy vào dữ liệu đã thu được và kết quả đo trên Kaggle. Những con số về quy mô pilot, khối lượng chấm bằng LLM và tiến độ dưới đây là mục tiêu lập kế hoạch. Đồ án chưa có kết quả thực nghiệm.

## 2. Dữ liệu và thiết kế tập đánh giá

### 2.1. Nguồn dữ liệu

Dùng phần **Trung–Việt của VLSP 2022** trong ViBidirectionMT-Eval. Bộ dữ liệu nguồn cung cấp cặp câu song ngữ. Nhãn hallucination do nhóm bổ sung trên bản dịch máy được sinh trong đồ án. Dữ liệu trên Hugging Face yêu cầu đăng nhập và chấp nhận điều kiện truy cập. Kiểm tra quyền truy cập và khả năng đưa dữ liệu vào notebook riêng tư ngay ngày đầu. [4]

| Tập chính thức | Số cặp câu Trung–Việt | Cách sử dụng |
| --- | ---: | --- |
| Train | 300.348 | Nguồn dữ liệu cho tinh chỉnh tùy chọn hoặc ví dụ few-shot nếu cần. |
| Dev | 1.000 | Dùng khoảng 50–100 câu cho pilot ban đầu. Chốt mô hình, ngưỡng gắn cờ, prompt, định dạng và giới hạn sinh trên dev. |
| Test | 1.000 | Chạy A/B/C trên cùng các câu và tính chrF++ trên toàn tập. Chấm hallucination bằng LLM-as-a-judge trên cùng tập ID ở cả ba cấu hình. |

Giữ nguyên cách chia chính thức. Tạo ID ổn định gắn với vị trí bản ghi trong từng tập, lưu phiên bản dữ liệu và giữ nguyên nguồn cùng bản dịch tham chiếu. Kiểm tra dòng rỗng, chiều dịch và ký tự lỗi. Ghi lại bất kỳ thao tác loại hoặc chuẩn hóa dữ liệu nào. Đối với few-shot hoặc tinh chỉnh, kiểm tra câu nguồn trùng giữa các tập. Bản dịch tham chiếu dùng để tính chrF++. LLM chấm hallucination đối chiếu trực tiếp với câu nguồn.

### 2.2. Phạm vi chấm

- **Tập chính.** Ưu tiên dùng LLM-as-a-judge trên toàn bộ **1.000 ID test**. Nếu pilot cho thấy vượt ngân sách suy luận, chốt trước một mẫu test ngẫu nhiên khoảng **200–300 ID** bằng seed cố định, độc lập với điểm LaBSE. Dùng cùng ID ở cả ba cấu hình. chrF++ vẫn tính trên toàn bộ test.
- **Tập ca khó, tùy chọn.** Chọn các câu điểm LaBSE thấp hoặc có đầu ra lặp theo quy tắc đã ghi trước. Nếu chỉ chấm một mẫu test ngẫu nhiên, lấy các ca bổ sung ngoài mẫu đó. Dùng tập ca khó để mô tả khả năng sửa, với kết quả riêng vì cách tuyển mẫu làm thay đổi tỷ lệ lỗi.

Tái sử dụng kết quả chấm nếu hai cấu hình có đầu ra trùng khớp trên cùng một câu nguồn. Ví dụ, nếu chạy 1.000 câu và gắn cờ 250 câu, cần chấm tối đa **1.500 bản dịch** trước khi bỏ đầu ra trùng hoặc thử lại do lỗi định dạng.

### 2.3. Quy trình LLM-as-a-judge

Dùng một LLM hỗ trợ tiếng Trung và tiếng Việt làm giám khảo. Ưu tiên checkpoint khác mô hình sinh bản dịch để giảm phụ thuộc vào một mô hình. Trên dev, chạy rubric với các ví dụ có đáp án thiết kế sẵn gồm câu bám nguồn, câu thêm thông tin, câu bỏ sót và câu sai ngôn ngữ. Sau pilot, khóa checkpoint, prompt, rubric và cấu hình sinh xác định cho test. Thiết kế chấm cấp câu tham khảo [1]. Cách ghi đoạn lỗi và phân biệt các loại lỗi tham khảo [5].

Mỗi lượt chấm nhận **câu tiếng Trung và một bản dịch tiếng Việt**, với tên hệ thống và trạng thái gắn cờ được ẩn. Giám khảo chỉ nhận bản dịch cần chấm, kể cả với C. Phần nhận xét do C sinh được lưu riêng để phân tích.

| Trường hợp | Quy tắc gán nhãn trong đồ án |
| --- | --- |
| Tự thêm thông tin | Gán `hallucination` nếu bản dịch tự thêm một người, nguyên nhân, sự kiện hoặc chi tiết có nghĩa mà nguồn không hỗ trợ. |
| Đoạn tách khỏi nguồn hoặc lặp bất thường | Gán `hallucination` khi đầu ra có đoạn lạc đề hoặc lặp bất thường khiến bản dịch tách khỏi nội dung nguồn. Ghi cờ lỗi lặp khi phù hợp. |
| Bỏ sót hoặc dịch sai cục bộ | Ghi loại lỗi riêng. Một ngày tháng bị dịch nhầm có thể là lỗi dịch cục bộ. Nếu câu đồng thời thêm một sự kiện không có trong nguồn, gán thêm nhãn hallucination. |
| Sai ngôn ngữ, rỗng hoặc bị cắt | Ghi cờ riêng để tính tỷ lệ đầu ra lỗi. Nếu phần văn bản còn đọc được và chứa nội dung tự thêm thì vẫn có thể gán hallucination. |
| Diễn đạt tương đương | Chấp nhận cách diễn đạt tiếng Việt khác bản tham chiếu nếu ý nghĩa bám nguồn. |

**Ví dụ tự tạo**

| Câu nguồn | Bản dịch | Nhãn |
| --- | --- | --- |
| `会议推迟到周五。` | Cuộc họp được hoãn đến thứ Sáu vì mưa lớn. | Có hallucination. Đoạn lỗi là “vì mưa lớn”. |
| `会议推迟到周五。` | Cuộc họp đã được hoãn. | Bỏ sót mốc thời gian. |
| `会议推迟到周五。` | Cuộc họp được dời sang thứ Sáu. | Không có hallucination. |

**Định dạng giám khảo trả về**

```json
{
  "label": "hallucination",
  "error_type": "unsupported_addition",
  "unsupported_span_vi": "vì mưa lớn",
  "reason": "Câu nguồn nêu thời điểm hoãn, không nêu nguyên nhân."
}
```

Trường `label` nhận `hallucination`, `no_hallucination` hoặc `uncertain`. Yêu cầu đoạn lỗi khớp nguyên văn với bản dịch nếu mô hình xác định được. Kiểm tra cấu trúc JSON, thử lại một lần khi phản hồi sai định dạng và lưu trạng thái nếu vẫn thất bại. Nếu còn `uncertain` hoặc thiếu dự đoán, báo số lượng theo từng nhánh và tính so sánh ghép cặp trên các ID có kết quả hợp lệ ở cả ba nhánh. Lưu độ bao phủ để thấy mức ảnh hưởng của các ca bị loại. Đầu ra kỹ thuật không sử dụng được vẫn tính trong chỉ số đầu ra nghiêm trọng.

Nhãn do LLM tạo nên tỷ lệ hallucination thu được là **ước lượng theo giám khảo đã chọn**. Nếu còn ngân sách, dùng một LLM khác chấm một mẫu nhỏ với cùng rubric để xem kết luận có nhạy với việc đổi giám khảo hay không.

## 3. Pipeline thực nghiệm

```mermaid
flowchart LR
    X["Câu nguồn tiếng Trung"] --> Y["Dịch một lần để có y₀"]
    Y --> A["A · Giữ y₀"]
    Y --> D{"Cosine LaBSE dưới ngưỡng?"}
    X --> D
    D -->|"Không"| K["B và C cùng giữ y₀"]
    D -->|"Có"| B["B · Dịch lại từ câu nguồn"]
    D -->|"Có"| C["C · Đối chiếu y₀ với nguồn rồi dịch lại"]
    A --> E["Chấm kết quả theo cùng ID"]
    K --> E
    B --> E
    C --> E
```

### 3.1. Sinh bản dịch gốc

Mô hình khởi điểm là **Qwen2.5-3B-Instruct**, có hỗ trợ tiếng Trung và tiếng Việt theo model card. Dùng cùng checkpoint cho A/B/C. Trên dev, kiểm tra độ trôi chảy, sai ngôn ngữ, đầu ra bị cắt, tốc độ và VRAM. Chỉ đổi mô hình trước khi khóa cấu hình test. [8]

Prompt gốc yêu cầu dịch tiếng Trung sang tiếng Việt, giữ thực thể, số liệu, mốc thời gian và phủ định, rồi chỉ xuất bản dịch. Dùng sinh xác định cho baseline. Giữ bộ tham số giải mã của mỗi cấu hình trong tệp cấu hình và lưu một bản `y0` cho mỗi ID để cả ba nhánh dùng chung.

### 3.2. Gắn cờ bằng LaBSE

Dùng `sentence-transformers/LaBSE` mã hóa câu Trung và bản dịch Việt thành vector. Tính cosine similarity và gắn cờ khi `cosine < τ`. Chọn `τ` trên dev dựa vào nhãn LLM-as-a-judge và ngân sách sửa. Có thể ưu tiên F1 nếu dev có đủ ca lỗi. Nếu số ca dương quá ít để ngưỡng ổn định, chốt trên dev một ngưỡng theo tỷ lệ gắn cờ nhóm có thể xử lý và mô tả đây là cách ưu tiên câu cần kiểm tra. Giữ nguyên ngưỡng khi chạy test. [1], [6]

Cosine phản ánh độ gần nghĩa của cả câu. Một bản dịch bám nguồn ở phần lớn nội dung vẫn có thể tự thêm một thực thể hoặc nguyên nhân nhỏ và đạt điểm cao. Do đó, báo cả các ca **bị bỏ sót** ở bước gắn cờ. Toàn bộ tập câu gắn cờ được dùng chung cho B và C để phép so sánh không lẫn tác động của bộ phát hiện.

### 3.3. Quy tắc dịch lại và chọn đầu ra

| Cấu hình | Đầu vào ở lượt sửa | Yêu cầu |
| --- | --- | --- |
| A. Dịch gốc | Không có lượt sửa | Trả `y0` cho mọi ID. |
| B. Dịch lại thường | Câu Trung gốc | Sinh một bản dịch mới. |
| C. Dịch lại có đối chiếu nguồn | Câu Trung gốc và `y0` | Đối chiếu bản cũ với nguồn, bỏ nội dung thiếu căn cứ và sinh một bản dịch mới. |

B và C mỗi nhánh gọi mô hình **một lần** cho mỗi câu bị gắn cờ, dùng cùng checkpoint và cùng thiết lập lấy mẫu. Thử trên dev một cấu hình lấy mẫu có seed và độ đa dạng vừa đủ cho lượt sửa. Nếu B chạy lại đúng prompt và cách giải mã xác định của lượt dịch gốc, đầu ra có thể lặp nguyên văn và phép so sánh mất ý nghĩa. Dùng cùng giới hạn phần bản dịch cho B và C. Nếu C xuất thông tin kiểm tra, giới hạn phần đó ở một dòng và ghi riêng số token sinh.

**Prompt B đề xuất**

```text
Dịch câu nguồn tiếng Trung sau sang tiếng Việt. Giữ đúng thực thể,
số liệu, thời gian và phủ định. Chỉ trả bản dịch tiếng Việt.

Câu nguồn: {source_zh}
```

**Prompt C đề xuất**

```text
Đối chiếu bản dịch hiện tại với câu nguồn tiếng Trung. Kiểm tra
người, địa điểm, số liệu, ngày tháng, nguyên nhân và sự kiện.
Chỉ ra ngắn gọn chi tiết nào không được câu nguồn hỗ trợ. Sau đó
viết lại bản dịch tiếng Việt, giữ nghĩa nguồn và bỏ chi tiết thiếu căn cứ.

Câu nguồn: {source_zh}
Bản dịch hiện tại: {baseline_vi}

Chi tiết thiếu căn cứ: <một dòng, hoặc Không thấy>
Bản dịch: <bản dịch tiếng Việt>
```

Ở C, chỉ phần sau nhãn `Bản dịch:` được đưa vào đánh giá. Trường hợp đầu ra rỗng, lỗi suy luận hoặc không trích được bản dịch, hệ thống trả `y0` và ghi lý do. Giữ chính sách fallback như nhau ở mức đầu ra sử dụng được. Tính mọi ID theo hệ thống đã được chỉ định, kể cả khi giữ lại `y0`. Phần “chi tiết thiếu căn cứ” là dự đoán của mô hình và có thể phân tích khi xem lỗi. Kết quả thực nghiệm sử dụng nhãn từ lượt chấm độc lập theo quy trình ở mục 2.3.

**Cách diễn giải phép so sánh.** B và C có cùng ngân sách số lượt sinh nhưng C được xem bản dịch cũ và có bước đối chiếu. Vì vậy B–C đo hiệu quả của **toàn bộ chiến lược sửa có đối chiếu**, bao gồm cả việc cung cấp bản dịch cũ. Nếu còn thời gian, thêm một đối chứng nhận `source_zh` và `y0` rồi yêu cầu sửa trực tiếp, để kiểm tra đóng góp riêng của chỉ dẫn đối chiếu từng chi tiết. Tang và cộng sự dùng sinh và chọn bản dịch thay thế để tạo dữ liệu ưu tiên. Thiết kế ở đây áp dụng trực tiếp bước sửa lúc suy luận với một lượt sinh cho mỗi phương án. [2]

## 4. Độ đo và cách đọc kết quả

| Độ đo | Mẫu số và cách báo cáo |
| --- | --- |
| **Hallucination Rate (HR)** | Số đầu ra được LLM gắn nhãn hallucination chia cho số ID có kết quả chấm hợp lệ ở cả ba cấu hình trên tập chính. Ghi `n/N`, phần trăm và chênh lệch theo điểm phần trăm giữa A/B/C. |
| **Sửa thành công** | Số câu từ có hallucination ở A sang hết hallucination và vẫn là bản dịch sử dụng được ở B hoặc C, chia cho số câu có hallucination ở A. Mẫu số gồm cả câu lỗi bị bộ phát hiện bỏ sót. |
| **Lỗi mới** | Số câu từ không hallucination ở A sang có hallucination ở B hoặc C, chia cho số câu không hallucination ở A. Ghi thêm số bản sửa bị rỗng, sai ngôn ngữ hoặc bị cắt. |
| **Đầu ra nghiêm trọng** | Báo tỷ lệ câu có hallucination **hoặc** có đầu ra rỗng, sai ngôn ngữ hay bị cắt đến mức không sử dụng được. Một câu chỉ được đếm một lần. Độ đo này giúp nhận ra trường hợp HR giảm vì bản dịch bị thay bằng đầu ra không dùng được. |
| **chrF++** | Tính trên toàn bộ 1.000 câu test với cùng bản tham chiếu và cấu hình, chẳng hạn SacreBLEU `--chrf-word-order 2`. Lưu chữ ký độ đo. chrF++ phản ánh độ khớp n-gram với bản tham chiếu. [7] |
| **Chi phí** | Báo số và tỷ lệ câu gắn cờ, số lượt sinh lại thành công, số token sinh và thời gian chạy cho mỗi giai đoạn. So thời gian trên cùng cấu hình phần cứng, batch và cách chia shard. |

Nếu phân tích riêng bộ phát hiện, tính **MCC, precision và recall** của cờ gắn trên `y0` so với nhãn LLM-as-a-judge và báo rõ đây là độ khớp với giám khảo. Nếu tập chính có rất ít ca dương, luôn báo số đếm và khoảng bất định. Có thể dùng bootstrap theo ID ghép cặp để ước lượng khoảng tin cậy cho chênh lệch HR. Với tập ca khó, nêu rõ cách tuyển mẫu và tránh gộp vào ước lượng HR chính. [1], [2]

**Bảng kết quả cần điền sau khi chạy**

| Hệ thống | HR theo LLM-as-a-judge | Số ca sửa thành công | Số ca phát sinh hallucination | chrF++ trên 1.000 câu | Thời gian chạy |
| --- | --- | --- | --- | --- | --- |
| A. Dịch gốc | Chờ thực nghiệm | Không áp dụng | Không áp dụng | Chờ thực nghiệm | Chờ thực nghiệm |
| B. Dịch lại thường | Chờ thực nghiệm | Chờ thực nghiệm | Chờ thực nghiệm | Chờ thực nghiệm | Chờ thực nghiệm |
| C. Dịch lại có đối chiếu | Chờ thực nghiệm | Chờ thực nghiệm | Chờ thực nghiệm | Chờ thực nghiệm | Chờ thực nghiệm |

**Phân tích định tính.** Chọn ví dụ đại diện cho bốn tình huống: C sửa được lỗi mà B giữ lại, cả hai không sửa được ca đã gắn cờ, bộ phát hiện bỏ sót, và bước sửa làm hỏng câu vốn đúng. Với mỗi ví dụ ghi câu nguồn, ba đầu ra, đoạn lỗi, lý do do giám khảo trả về và ảnh hưởng của quyết định gắn cờ. Nếu C giảm HR nhưng làm tăng bỏ sót hoặc hạ chrF++, báo rõ loại nội dung bị mất. Kết luận dựa vào cả mức giảm lỗi và chất lượng bản dịch cuối.

## 5. Chạy trên Kaggle 2× T4

Mỗi T4 có **16 GB VRAM**. Bắt đầu với FP16 và thử batch nhỏ trên một card. Nếu một checkpoint chạy vừa cùng batch và độ dài câu đã chọn, nạp một bản sao trên mỗi GPU rồi chia danh sách ID thành hai phần. Đây là cách chạy suy luận song song theo dữ liệu. Mỗi GPU ghi kết quả vào tệp riêng, sau đó ghép theo ID và kiểm tra thiếu hoặc trùng. Nếu một card đã đủ đáp ứng tiến độ, giữ cấu hình một card để giảm công điều phối. [9], [10]

- **Đo thời gian trước khi mở rộng.** Pilot 50–100 câu trên dev. Đo riêng tốc độ sinh `y0`, chấm embedding, hai kiểu sửa và lượt chấm LLM. Ghi thời gian thực, đỉnh VRAM và tỷ lệ gắn cờ. Với `N` câu và `K` câu bị gắn cờ, tổng số đầu ra cần sinh cho A/B/C là `N + 2K` trước các lượt chạy lại do lỗi. Ví dụ, `N = 1.000` và `K = 250` cho 1.500 lượt sinh theo câu. Dùng tốc độ đo thực tế với batch dự kiến để ước tính thời gian và đối chiếu GPU quota hiện có trong tài khoản.
- **Chạy nối tiếp được.** Lưu sau mỗi batch hoặc shard. Ghi `id`, `split`, `system`, `source_zh`, `baseline_vi`, điểm cosine, cờ gắn, đầu ra thô, `final_vi`, lý do fallback và thời gian. Khi chạy lại, chỉ sinh các ID còn thiếu đối với cùng mã cấu hình. Lưu cả snapshot dữ liệu, revision checkpoint, phiên bản thư viện, prompt, seed, ngưỡng và tham số giải mã.
- **Giữ đầu vào và kết quả chấm riêng.** Xuất tệp chấm với mã bản dịch ẩn hệ thống. Giữ mapping để ghép kết quả, lưu cả phản hồi thô và JSON đã kiểm tra. Kiểm tra điều kiện của VLSP trước khi công bố dữ liệu, bản tham chiếu hoặc đầu ra dẫn xuất. Báo cáo có thể chứa thống kê tổng hợp và ví dụ được phép sử dụng. [4]

## 6. Lịch thực hiện trong 2–3 tuần

| Mốc | Công việc | Dấu hiệu hoàn thành |
| --- | --- | --- |
| Tuần 1, ngày 1–2 | Truy cập VLSP, kiểm tra split, chạy thử mô hình trên Kaggle, đo bộ nhớ và tốc độ. | Có tệp câu dev và bản dịch gốc với ID ổn định. |
| Tuần 1, ngày 3–7 | Thử LLM-as-a-judge và rubric, chọn ngưỡng LaBSE, hoàn thiện prompt B/C. | Có cấu hình khóa, manifest test và prompt giám khảo. |
| Tuần 2 | Chạy A/B/C trên test, chấm bằng LLM-as-a-judge, tính HR và chrF++, viết phân tích lỗi. | Có tập đánh giá nội bộ, bảng trước–sau, ví dụ lỗi và notebook có thể chạy lại. |
| Tuần 3, nếu có | Tăng phạm vi chấm hoặc thử một LLM giám khảo khác nếu ca dương còn ít. Nếu đã có kết quả chính và đủ dữ liệu từ train, đo thử LoRA-SFT. | Có thêm bằng chứng cho kết luận chính hoặc một thí nghiệm tinh chỉnh tách riêng. |

**Phương án khi pilot gặp khó khăn.** Nếu thiếu VRAM, giảm batch rồi đo lại. Nếu tốc độ thấp, thử gom câu có độ dài tương tự vào cùng batch hoặc giới hạn phần nhận xét của C dựa trên dev, sau đó đo lại tốc độ và tỷ lệ đầu ra bị cắt. Nếu chi phí chấm bằng LLM vượt ngân sách trên pilot, dùng mẫu ngẫu nhiên nhỏ hơn đã chốt trước test, báo khoảng bất định và dành một tập riêng cho phân tích lỗi. Nếu C không vượt B, vẫn báo kết quả và kiểm tra các khả năng như số ca lỗi được chấm quá ít, bộ phát hiện bỏ sót nhiều ca hoặc bản dịch mới mất thông tin từ nguồn.

**Hướng mở rộng có điều kiện.** Khi có đủ cặp lỗi–đã sửa đáng tin cậy lấy từ train, tạo bộ ba `source`, `chosen`, `rejected`. So sánh mô hình gốc, LoRA-SFT học từ `chosen` và LoRA-CPO học từ cùng `chosen` kèm `rejected`. Đo 30–50 bước huấn luyện trước để ước tính thời gian trên T4. Chỉ chạy CPO nếu kịp hoàn thành cặp đối chứng SFT/CPO và giữ nguyên tập test. Giải mã tương phản là một thí nghiệm khác, thích hợp khi nhóm có thể điều chỉnh điểm token và so sánh trên cùng mô hình. [2], [3]

## 7. Tài liệu tham khảo

1. Thiết kế phát hiện ở cấp câu, chấm bằng LLM, cosine embedding và MCC. [Benkirane và cộng sự, 2024 · Findings of EMNLP](https://aclanthology.org/2024.findings-emnlp.564/)
2. Tạo bản dịch thay thế, dữ liệu ưu tiên, CPO và cách đo tỷ lệ hallucination. [Tang, Chatterjee và Garg, 2025 · NAACL](https://aclanthology.org/2025.naacl-long.175/)
3. Phương pháp đối chứng bằng giải mã tương phản. [Sennrich, Vamvas và Mohammadshahi, 2024 · EACL](https://aclanthology.org/2024.eacl-short.4/)
4. Phạm vi và quy mô từng split của Trung ↔ Việt. [*ViBidirectionMT-Eval*, bài mô tả dữ liệu](https://arxiv.org/abs/2501.08621) · [Dataset card VLSP 2022/2023](https://huggingface.co/datasets/VLSP2023-MT/ViBidirectionMT-Eval)
5. Quy trình phân biệt hallucination với lỗi dịch thông thường và ghi nhãn đoạn lỗi. [Chatterjee và cộng sự, 2026 · HAT](https://aclanthology.org/2026.acl-long.721/)
6. Biểu diễn câu đa ngôn ngữ. [Feng và cộng sự, 2022 · Language-agnostic BERT Sentence Embedding](https://aclanthology.org/2022.acl-long.62/) · [Model card LaBSE](https://huggingface.co/sentence-transformers/LaBSE)
7. Độ đo chất lượng dịch dựa trên n-gram ký tự và từ. [Popović, 2017 · chrF++](https://aclanthology.org/W17-4770/) · [Tài liệu SacreBLEU](https://github.com/mjpost/sacreBLEU)
8. Thông tin checkpoint và ngôn ngữ được hỗ trợ. [Qwen2.5-3B-Instruct, model card](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct)
9. Dung lượng bộ nhớ 16 GB mỗi card và hỗ trợ FP16. [NVIDIA T4, thông số phần cứng](https://www.nvidia.com/en-us/data-center/tesla-t4/)
10. Môi trường notebook và bộ tăng tốc. [Kaggle Notebooks, tài liệu chính thức](https://www.kaggle.com/docs/notebooks)

[1]: https://aclanthology.org/2024.findings-emnlp.564/
[2]: https://aclanthology.org/2025.naacl-long.175/
[3]: https://aclanthology.org/2024.eacl-short.4/
[4]: https://huggingface.co/datasets/VLSP2023-MT/ViBidirectionMT-Eval
[5]: https://aclanthology.org/2026.acl-long.721/
[6]: https://aclanthology.org/2022.acl-long.62/
[7]: https://aclanthology.org/W17-4770/
[8]: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct
[9]: https://www.nvidia.com/en-us/data-center/tesla-t4/
[10]: https://www.kaggle.com/docs/notebooks

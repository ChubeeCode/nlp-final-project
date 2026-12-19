# Experiment Results & Lessons Learned (`Zh → Vi`)

Tài liệu lưu trữ toàn bộ kết quả thực nghiệm và bài học kỹ thuật của nhóm cho bài toán phát hiện và giảm ảo giác dịch máy Trung → Việt (`Zh → Vi`) bằng `Qwen/Qwen2.5-3B-Instruct` trên tập `VLSP 2022` (`ViBidirectionMT-Eval`).

---

## 1. Thiết lập chung
- **Model:** `Qwen/Qwen2.5-3B-Instruct` (FP16, greedy decoding `do_sample=False`, `seed=42`)
- **Dataset:** `VLSP2023-MT/ViBidirectionMT-Eval` (`VLSP2022/Dev/dev2022.{zh,vi}.txt` và `VLSP2022/Test/public test/test.vi-zh.2022.{zh,vi}`)
- **Hardware:** Kaggle 2× NVIDIA T4 (16 GB FP16 each)
- **Selective Gate:** Gắn cờ nếu câu dịch nháp `y_a` chứa ký tự Hán (`[\u4e00-\u9fff]`) **HOẶC** `LaBSE(src, y_a) < 0.70`.
- **File số liệu gốc đi kèm:**
  - `summary_test_abcd.json` (Nhánh A / B / C / D)
  - `summary_cd_v1_ablation.json` (Ablation sai cấu hình: `λ_src=0.7, λ_lang=0.5`)
  - `summary_cd_v2_sec5.json` (Chuẩn Sennrich et al., 2024 §5 & App. E: `λ_lang=0.3`)

---

## 2. Kết quả Pilot Tuần 1 (`VLSP 2022 dev`, `n = 100`)
- **`chrF++`:** `42.97`
- **Han leakage:** `29/100` (`29.0%`)
- **`LaBSE < 0.70`:** `8/100` (`8.0%`)
- **Total flagged:** `34/100` (`34.0%`) → Vượt xa ngưỡng *hard gate* `5%`, giữ nguyên `Qwen2.5-3B-Instruct` và `VLSP 2022`.
- **Phát hiện quan trọng:** Nhiều câu rò chữ Hán nặng vẫn đạt điểm `LaBSE` rất cao (ví dụ `LaBSE = 0.9422` cho *"muốn 杀了她"*, `0.9096` cho *"Người 朝鲜 gọi ông 将军 là 白马"*), vì embedding đa ngôn ngữ hiểu nghĩa chữ Hán gốc. Ngược lại, câu dịch sai không sót chữ Hán (*"là thiep siêu dễ"*) được `LaBSE = 0.6905` bắt trúng → **Cổng lai (Regex + LaBSE) là bắt buộc**.

---

## 3. Kết quả chính trên `VLSP 2022 test` (`N = 1,000`, `K = 415` câu bị gắn cờ = `41.5%`)

| Nhánh | `chrF++` (↑) | `COMET-22` (↑) | `Han leakage %` (↓) | `LaBSE < 0.70 %` (↓) | `LaBSE mean` (↑) | LLM calls (quy đổi) | Thời gian (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **A · Baseline (1-pass)** | 43.63 | 83.95 | 35.9% | 7.6% | 0.8139 | 1,000 | 309.9 |
| **B · Blind Retranslation** | 44.71 | 84.58 | 29.0% | 4.7% | 0.8155 | 1,415 | 445.7 |
| **C · Direct Edit (no src)** | 44.27 | 84.59 | 27.8% | 8.6% | 0.8051 | 1,415 | 451.8 |
| **D · Source-Guided (Đề xuất)** | 44.80 | **85.01** | **24.4%** | 7.1% | 0.8098 | 1,415 | 596.9 |
| **F · Selective Lang-CD** *(Sennrich §5, `λ_lang=0.3`)* | **44.94** | 84.78 | 30.1% | **4.5%** | **0.8169** | 1,830 | 710.0* |
| *Ablation · CD quá tay (`λ_src=0.7, λ_lang=0.5`)* | *36.58* | *71.66* | *39.3%* | *10.2%* | *0.7894* | *2,245* | *3,600.2 (CD only)* |

*\*`710.0s` = `309.9s` (Nhánh A) + `400.1s` (Selective Lang-CD trên 415 câu).*

### Kết luận từ bảng số liệu
1. **Nhánh D (`Source-Guided Revision`)** đạt **`COMET-22` cao nhất (`85.01`, `+1.06` so với Baseline)** và **giảm rò chữ Hán mạnh nhất (`35.9% → 24.4%`)** mà không cần truy cập token logits hay chạy 2 nhánh song song.
2. **Nhánh F (`Selective Lang-CD`, Sennrich §5)** đạt **`chrF++` cao nhất (`44.94`)** và **độ khớp `LaBSE` tốt nhất (`0.8169`, chỉ `4.5% < 0.70`)**, nhưng vẫn còn `30.1%` rò chữ Hán và tốn chi phí gấp đôi trên các câu bị gắn cờ.
3. **Nhánh C (`Direct Edit`, không nhìn câu nguồn)** tuy giảm rò chữ Hán (`27.8%`) nhưng làm tăng tỷ lệ lệch nghĩa `LaBSE < 0.70` từ `7.6% → 8.6%` (`LaBSE mean` tụt xuống `0.8051`).
4. **Negative Result đáng giá:** Áp dụng nguyên cấu hình encoder–decoder của Sennrich (`λ_src = 0.7`) cùng `λ_lang = 0.5` (tổng phạt `1.2 > 1.0`) lên `Qwen2.5-3B` làm vỡ subword tiếng Việt (`COMET-22` sụp xuống `71.66`, xuất hiện token rác như `meeting`, `sapi`, `Ｚờ`).

---

## 4. Ví dụ lỗi tiêu biểu (`results_test.jsonl`)
- **Câu `[5]` (Nhánh D vượt trội):** Bản nháp A sót `复苏经济`, Nhánh B dịch bịa thành *"Rà soát lại kinh tế sớm"*, còn **Nhánh D** sửa đúng *"Để sớm phục hồi kinh tế"*.
- **Câu `[9]` (Nhánh D sửa triệt để, A/C/LCD đều kẹt chữ Hán):** `A`, `C`, và `LCD` đều sót *"vấn đề在于如何有效落实。"*, còn **Nhánh D** sửa trọn vẹn *"vấn đề nằm ở việc làm thế nào để thực hiện một cách hiệu quả."*
- **Câu `[8]` (Lỗi còn sót khi rò chữ Hán dài):** Nhánh B và LCD bịa địa danh (`前江省` Tiền Giang → **`Quảng Trị`**); Nhánh D khi thấy bản nháp quá nhiều chữ Hán đã tự chuyển sang viết chẩn đoán bằng tiếng Trung (`诊断：...`) và giữ nguyên chữ Hán.

---

## 5. Bài học kỹ thuật cho người chạy sau
1. **Dữ liệu `VLSP 2022` trên Hugging Face:** Gọi `load_dataset("VLSP2023-MT/ViBidirectionMT-Eval")` mặc định sẽ tải nhầm cặp **Lào–Việt** (`test_lo.txt`). Phải tải trực tiếp qua `hf_hub_download` với đúng đường dẫn file trong [data.py](../src/data.py) — hoàn toàn công khai, **không cần `HF_TOKEN`**. (`facebook/flores` thì bị gated.)
2. **Xung đột thư viện trên Kaggle (Python 3.13 + `transformers 5.x`):**
   - **Không** chạy `pip install unbabel-comet` trực tiếp vì nó hạ `numpy` xuống `1.26.4` và `protobuf` xuống `4.x`, làm hỏng `transformers`/`tensorflow`. Hãy dùng:
     ```bash
     pip install -q sacrebleu entmax jsonargparse && pip install -q --no-deps unbabel-comet
     ```
   - `unbabel-comet 2.2.7` mong `XLMRoberta` trả 3 phần tử nhưng `transformers 5.x` trả 2 phần tử → đã vá bằng compatibility shim trong `load_comet22()` ở [metrics.py](../src/metrics.py).
   - Đặt `os.environ.setdefault("USE_TF", "0")` ở đầu script để tránh `transformers` kéo theo `tensorflow`.
3. **Chống mất dữ liệu GPU:** Luôn **lưu `results_<split>.jsonl` ngay sau khi sinh xong bản dịch** (trước khi nạp `COMET-22`), giải phóng VRAM LLM bằng `del model; gc.collect(); torch.cuda.empty_cache()`, và luôn có cờ `--from-results` để chấm điểm lại mà không phải dịch lại.
4. **Không gắn cứng token rỗng:** Dùng `(hf_token or os.environ.get("HF_TOKEN") or "").strip() or None` để tránh gửi `Authorization: Bearer ` rỗng gây lỗi 401.
5. **Chấm mù thật sự:** Không để trường `"branch"` trong `judge_blind_<split>.jsonl`; tách riêng ra `judge_key_<split>.json`.
6. **Chạy pilot/smoke test trước:** Luôn chạy `experiments/tests/test_utils.py` và smoke test `--n 5` trước khi chạy `N = 1,000` (hoặc chạy ngầm trên Kaggle).
7. **Không dùng `device_map="auto"` cho `Qwen2.5-3B` trên 2× T4:** Model ~6 GB FP16 nằm gọn trên 1 GPU T4 (`{"": 0}`); chia qua 2 GPU chỉ làm chậm thêm do PCIe. Kết hợp batching (`batch_size=16`, left-padding) giảm thời gian chạy xuống ~5–10 phút/nhánh.
8. **Không cấm cứng token Hán trong Nhánh D:** Dòng chẩn đoán của Nhánh D cần trích cụm chữ Hán gốc; cấm cứng token CJK trong Nhánh D sẽ làm hỏng bước tự kiểm tra.
9. **Bám sát paper gốc khi benchmark:** Với LLM, Sennrich et al. (EACL 2024, §5 & App. E) **chỉ dùng Language-Contrastive Decoding (`Eq. 2`)** với `λ_lang ∈ [0.1, 0.7]`, không bật `λ_src = 0.7`.

---

## 6. Việc cần làm tiếp theo
1. Chấm mù `judge_blind_test.jsonl` (100 câu bị gắn cờ) bằng LLM giám khảo khác họ + 2 thành viên kiểm chéo (~30–50 câu) để lấy **Hallucination Rate (HR)** chính thức.
2. Viết báo cáo cuối kỳ **ACL Short Paper (4 trang tiếng Anh)** sử dụng bảng kết quả mục 3, ca lỗi `[5]/[8]/[9]` mục 4 và bài học ablation `λ_src=0.7`.

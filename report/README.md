# Final Report (ACL Short Paper — 4 pages, English)

Thư mục báo cáo cuối kỳ bám sát đầy đủ **9 mục bắt buộc** trong `seminar/docs/LM-code_requirements.pdf`:

- **[main.tex](main.tex):** Toàn văn báo cáo 4 trang tiếng Anh theo cấu trúc chuẩn ACL Short Paper:
  1. Introduction *(+ Abstract)*
  2. Problem Definition
  3. Related Work
  4. Method
  5. Experimental Setup
  6. Results and Analysis *(bảng chính A/B/C/D/F + negative ablation + phân tích lỗi `#5`, `#8`, `#9`)*
  7. Conclusion and Future Work
  8. Summarization of the Proposed Method
  9. Data, Source Code, and Notebook
- **[references.bib](references.bib):** Trích dẫn BibTeX chuẩn ACL Anthology.

## Cách biên dịch ra PDF trên Overleaf
1. Tải template chính thức [ACL Pub Template (Overleaf)](https://www.overleaf.com/latex/templates/association-for-computational-linguistics-acl-conference/jvxskxpnznfj) hoặc đặt file `acl.sty` cạnh `main.tex`.
2. Bỏ chú thích dòng `\usepackage[review]{acl}` (và comment `\usepackage[margin=1in]{geometry}`) ở đầu `main.tex`.
3. Điền **Google Drive link** vào mục **9. Data, Source Code, and Notebook** trước khi nộp.
4. *(Nếu máy/Overleaf dùng `pdflatex` không hỗ trợ chữ Hán trực tiếp trong `.tex`, dùng **XeLaTeX** kèm `xeCJK` hoặc chuyển ví dụ chữ Hán sang ảnh/bảng SVG.)*

## Checklist trước khi nộp
- [ ] Điền link Google Drive (chứa code + data + notebooks).
- [ ] (Khuyến nghị) Bổ sung cột **LLM-as-a-Judge HR%** và kiểm chéo thủ công 30–50 câu từ `judge_blind_test.jsonl`.
- [ ] Kiểm tra đúng giới hạn **tối đa 4 trang nội dung** (không tính References).

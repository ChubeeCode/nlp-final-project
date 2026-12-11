# Mitigating hallucinations in Chinese → Vietnamese LLM translation

**Seminar outline and speaker script** · 20 slides · ~14–15 minutes · 4 speakers (~3.5 minutes each)

- **Presenters:** Nguyễn Chánh Chương · Phạm Hữu Nam · Huỳnh Chí Tôn · Bùi Nguyễn Đức Trọng
- **Course:** CS418 Natural Language Processing, University of Science, VNU-HCM
- **Files:** Open [slides-hallucination-trung-viet.html](slides-hallucination-trung-viet.html) alongside this script. Full experimental details are in [bao-cao-pipeline-hallucination-trung-viet.md](bao-cao-pipeline-hallucination-trung-viet.md).

---

## Speaker 1 · Problem & Taxonomy (Slides 01–04 · ~3 min)
*Suggested speaker: Nguyễn Chánh Chương*

### Slide 01. Mitigating hallucinations in Chinese → Vietnamese translation
**On screen** · Title, group members, core references, and the cover example.

**Say** · Hello everyone. Today our group presents our seminar on mitigating hallucinations in Chinese-to-Vietnamese machine translation with large language models. Our talk builds on three core papers — Benkirane et al. (EMNLP 2024), Sennrich et al. (EACL 2024), and Tang et al. (NAACL 2025) — and concludes with our experimental plan for the final project.

### Slide 02. Why do MT hallucinations break user trust?
**On screen** · Compare the two tables: fluent Zh→Vi addition (left) and real En→Zh ALMA-7B-R repetition loop (right).

**Say** · Machine translation hallucinations are dangerous because they break faithfulness in two very different ways. On the left, the Chinese sentence “会议推迟到周五。” says only that the meeting was postponed until Friday. A fluent Vietnamese translation adds “vì mưa lớn” — because of heavy rain — a cause that never existed in the source. In news, contracts, or business communication, a reader has no clue that detail was fabricated. On the right is a real LLM failure reported by Tang et al. (2025, Appendix J, Table 24): ALMA-7B-R collapses into repeating the Chinese word for “answer” dozens of times.

### Slide 03. What is sentence-level hallucination mitigation?
**On screen** · Trace the top Input → MT + Mitigation → Output diagram, then the 3-row definition table and out-of-scope note.

**Say** · Our task takes one modern Chinese sentence as input and produces one faithful Vietnamese translation as output. Following Benkirane et al. (2024, §2.2–2.3) and HAT (Chatterjee et al., 2026), a hallucination introduces content unrelated to or unsupported by the source, or collapses into detached repetition. We track omissions separately so a repair method cannot cheat by deleting valid facts, and we accept faithful Vietnamese paraphrases that preserve the source meaning. Document-level context, Vietnamese-to-Chinese translation, and purely stylistic edits are outside our scope.

### Slide 04. What dimensions define MT hallucinations?
**On screen** · Walk top-to-bottom down the taxonomy tree: Severity → Detachment → Oscillatory loops → Zh→Vi Script Risk.

**Say** · Prior work categorizes MT hallucinations along three useful axes. First, HalOmi grades severity from No, Small (1–2 words), Partial (3 or more words), up to Full hallucination. Second, HalloMTBench (2026) separates source detachment — drifting from the source facts — from instruction detachment — breaking formatting or language rules. Third, for Chinese-to-Vietnamese specifically, models can leak untranslated Han characters or copy source spans directly into Vietnamese. *Handover:* With these failure modes defined, where in the translation pipeline does the literature intervene? I’ll hand over to Speaker 2.

---

## Speaker 2 · Literature Review (Slides 05–10 · ~5 min)
*Suggested speaker: Phạm Hữu Nam*

### Slide 05. Where can we intervene against hallucinations?
**On screen** · Trace the 3-branch literature tree: After translation → During decoding → During training.

**Say** · Recent research intervenes at three distinct stages. Benkirane et al. (2024) intervene after translation to detect hallucinations using LLMs or cross-lingual embeddings. Sennrich et al. (2024) intervene during decoding by rescoring token probabilities. Tang et al. (2025) intervene during training using preference optimization. Each stage represents a different trade-off between training compute and test-time latency.

### Slide 06. How LLMs & embeddings perform on Chinese (HalOmi)
**On screen** · Point to the detection pipeline (left), then the EN→ZH / ZH→EN MCC bar chart from Figure 15 (right).

**Say** · Benkirane et al. (EMNLP 2024 Findings) evaluate eight zero-shot LLMs and four sentence embeddings — SONAR, OpenAI text-embedding-3-large, Cohere Embed v3, and Mistral-embed — across 16 translation directions on HalOmi (2,558 test sentences). On Chinese, their findings are striking: in English-to-Chinese, Llama3-70B and OpenAI embeddings both reach 0.78 MCC, more than double BLASER-QE at 0.31; in Chinese-to-English, SONAR leads at 0.65 MCC. Two caveats directly shape our project: first, they had to exclude Llama3-8B because an 8B model struggled to understand the detection task (§2.3, footnote 2); second, high-resource directions are heavily imbalanced — 79 to 94 percent clean — and detection alone does not fix the translation.

### Slide 07. Source- & Language-Contrastive Decoding
**On screen** · Walk through the contrastive input diagram (left), then the M2M-100 defect-reduction bar chart from Tables 3–4 (right).

**Say** · Sennrich et al. (EACL 2024) modify the decoding objective without retraining or external models. At every token step, they subtract the probability of that token under a random source sentence (source-contrastive, weighted by λ_src = 0.7) and under a wrong language indicator (language-contrastive, λ_lang = 0.1). Across 57 Flores-101 directions on M2M-100 and SMaLL-100, this cuts severe errors (chrF2 below 10) by 67 to 83 percent and oscillatory loops by 75 to 92 percent. However, running contrastive passes on every sentence adds parallel decoding cost and slightly degrades already-clean high-resource pairs — M2M-100 drops from 61.3 to 60.7 chrF2 (Table 1, §8) — and their LLM proof of concept (§5) only tested language-contrastive decoding on Llama-2 for English-to-German and French.

### Slide 08. Hallucination-focused Preference Optimization (CPO)
**On screen** · Trace the 4-step pipeline (top), emphasizing Step 3 (99.6% MR) and the Table 4 & 6 comparison table (bottom).

**Say** · Tang et al. (NAACL 2025) target LLM hallucinations at training time on ALMA-7B-R. First, they translate millions of NewsCrawl sentences and flag hallucinations using BLASER 2.0-QE (HS ≥ 0.5). Second, they repair flagged sentences offline: testing multiple strategies in Table 3, epsilon sampling (n = 40) with LaBSE re-ranking achieves a 99.6 percent average mitigation rate. Third, they fine-tune with Scaled Contrastive Preference Optimization mixed with general quality data, cutting hallucination rate by 96 percent (from 0.127% to 0.005%) while preserving WMT’23 COMET at 81.6 and outperforming SFT alone (Table 6). The catch is compute: Appendix B reports about 1,150 V100 GPU hours for offline mining plus 8 H100 GPUs for training, and only English-to-X directions were tested.

### Slide 09. Why span-level rationale beats bare binary labels
**On screen** · Compare HAT (left) with Benkirane et al. lessons (right).

**Say** · For evaluation, two lessons stand out. HAT (Chatterjee et al., ACL 2026) shows why annotation must separate true hallucinations from ordinary translation errors and mark the exact unsupported span. Combined with Benkirane et al.’s warning about class imbalance and weak 8B judges, a bare 0-or-1 label is too opaque. Asking our judge for a structured label, unsupported span, and short rationale lets bilingual readers audit whether the judge actually caught the real error.

### Slide 10. Comparing approaches and locating our gap
**On screen** · Walk down the four rows of the table, landing on the highlighted bottom row.

**Say** · Putting all three papers side by side clarifies our research gap. Detection alone does not repair; uniform contrastive decoding hurts clean high-resource translations; and CPO requires compute far beyond student Kaggle GPUs and has not been tested on Chinese-to-Vietnamese. *Handover:* So how do we design a selective, training-free pipeline that fits Kaggle 2× T4? Speaker 3 will present our project design.

---

## Speaker 3 · Data & Proposed Method (Slides 11–14 · ~3.5 min)
*Suggested speaker: Huỳnh Chí Tôn*

### Slide 11. Does checking the source improve inference-time revision?
**On screen** · Read the central question and point to the two concrete outputs.

**Say** · Our central research question is: given the exact same flagged sentences and one repair generation per sentence, does asking the model to verify its draft against the Chinese source reduce hallucinations better than blind retranslation or direct rewriting? Our project delivers two outputs: a Chinese-to-Vietnamese hallucination evaluation set labeled by an independent LLM judge with human cross-checking, and a selective source-guided revision pipeline runnable on Kaggle 2× T4 via inference alone.

### Slide 12. Chinese–Vietnamese splits in VLSP 2022 (ViBidirectionMT-Eval)
**On screen** · Point to the official split table, then the amber box covering limitations and the FLORES-200 backup.

**Say** · We use the Chinese-to-Vietnamese splits of VLSP 2022 from ViBidirectionMT-Eval: 300,348 train, 1,000 dev, and 1,000 test pairs, keeping official splits and stable sentence IDs. Using Vietnamese data directly addresses a practical, under-studied language pair. We explicitly account for two dataset limitations: first, VLSP has no pre-existing hallucination labels, so we generate drafts and label them; second, it is gated on Hugging Face — if access is not approved by Day 2, we switch immediately to open FLORES-200 (`zho_Hans → vie_Latn`, 997 dev and 1,012 test pairs) so our schedule never stalls.

### Slide 13. Selective hybrid detection and source-guided revision
**On screen** · Trace the full-width architecture diagram: Baseline draft → Hybrid Gate (dashed passthrough vs. flagged path) → B / C / D → Eval.

**Say** · Here is our unified pipeline. First, Qwen2.5-3B-Instruct in FP16 generates one deterministic draft `y0` per Chinese sentence. Second, our hybrid gate flags a draft if either a CJK regex detects leaked Han characters or LaBSE cosine similarity falls below a cutoff frozen on dev — motivated by LaBSE’s strong alignment performance in Tang et al. (Table 3). Unflagged sentences keep `y0` across all four systems. Flagged sentences enter three competing repair branches — B, C, and D — before blinded evaluation.

### Slide 14. Four systems, one baseline, clean ablation
**On screen** · Walk down the A / B / C / D comparison table, highlighting C vs. D as the ablation.

**Say** · Our experiment compares four systems on the exact same checkpoint, drafts, and flagged IDs. System A keeps `y0` using deterministic decoding. System B retranslates the Chinese source using fixed-seed sampling — sampling is necessary because re-running A’s exact prompt deterministically would just repeat `y0`. System C is our ablation control: it sees both `source_zh` and `y0` and rewrites directly without a claim check. System D lists unsupported entities, dates, or causes against `source_zh` before rewriting. We test deterministic decoding for C and D on dev first so that D versus C cleanly isolates the explicit checking step. Any parse failure falls back to `y0` and is logged. *Handover:* Next, Speaker 4 will explain how we evaluate, analyze, and execute this plan.

---

## Speaker 4 · Evaluation, Analysis, Timeline & Future Work (Slides 15–20 · ~3.5 min)
*Suggested speaker: Bùi Nguyễn Đức Trọng*

### Slide 15. Independent LLM judge with human cross-check
**On screen** · Walk through the four rows: Judge selection, Blinded JSON output, Human validation (Cohen’s κ), and Sample budget.

**Say** · To avoid self-preference bias and the small-model weakness noted by Benkirane et al., we choose a capable LLM judge from a different model family than Qwen2.5 and freeze its prompt and JSON rubric on dev. The judge sees only the Chinese source and one Vietnamese translation — never the system name or flag status — and outputs a label, error type, unsupported span, and reason. Two Chinese–Vietnamese readers independently label 30 to 50 blinded outputs; we report Cohen’s kappa (to handle class imbalance) and agreement with the judge. We aim to judge all 1,000 test IDs, falling back to 200–300 preselected random IDs only if the dev pilot exceeds budget.

### Slide 16. How will we evaluate faithfulness, quality, and cost?
**On screen** · Walk down the three metric rows: Hallucination & safety, Translation quality, and Detector & runtime.

**Say** · We evaluate along three dimensions. First, faithfulness and safety: hallucination rate with raw counts `n/N`, successful repairs, newly introduced errors, CJK leakage rate, and unusable or fallback rate. Second, overall translation quality on all 1,000 test sentences using both chrF++ (character and word overlap) and COMET-22 (semantic adequacy, so valid Vietnamese paraphrases are not penalized). Third, detector MCC, precision, recall, token usage, and wall-clock runtime on T4.

### Slide 17. Quantitative comparison and four error cases
**On screen** · Point to the 4-row error analysis table.

**Say** · Beyond paired tables with bootstrap confidence intervals and raw counts, we will inspect four representative error cases: Case 1 where D removes an unsupported span that B and C leave in; Case 2 where a flagged hallucination survives all repairs; Case 3 where our hybrid gate misses a subtle hallucination; and Case 4 where revision harms a clean draft by dropping a date or entity. Inspecting source, all four outputs, and judge rationales shows whether the bottleneck lies in detection or revision.

### Slide 18. Roadmap and Week-1 hard gate
**On screen** · Walk down Week 1 (with the 5% HR gate), Week 2, and Week 3.

**Say** · Our 2-to-3-week roadmap fits comfortably on Kaggle T4 GPUs — Qwen2.5-3B-Instruct in FP16 plus LaBSE use under 9 GB of a 16 GB card. In Week 1, we verify VLSP or switch to FLORES-200 by Day 2, run a 50–100 sentence dev pilot, and enforce a hard gate: if the baseline hallucination rate is below 5 percent, we immediately add a weaker model like Qwen2.5-1.5B or NLLB-200, or a parallel long-sentence subset, so our test comparison has enough error cases. Week 2 runs systems A through D, judging, human cross-checking, and error analysis. Week 3 checks judge robustness and finalizes our 4-page English ACL Short Paper.

### Slide 19. Which observed errors should guide the next step?
**On screen** · Read the three `error pattern → next experiment` rows.

**Say** · Looking ahead, our future work is directly tied to what error analysis reveals. If the hybrid gate misses subtle additions, we will upgrade to reference-free QE such as COMETKiwi or multilingual NLI. If inference-time revision still leaves residual errors, we can mine preference pairs from VLSP train for LoRA-SFT or CPO following Tang et al., or test selective contrastive decoding following Sennrich et al. Finally, context-dependent errors point toward document-level Chinese-to-Vietnamese translation.

### Slide 20. Papers, models, datasets, and metrics
**On screen** · Leave the two-column references visible during Q&A.

**Say** · Here are the full references for the papers, models, datasets, and metrics behind our seminar. Thank you for listening — we are happy to take your questions.

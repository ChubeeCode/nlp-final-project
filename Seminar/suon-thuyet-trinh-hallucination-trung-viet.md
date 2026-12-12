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

### Slide 03. What is hallucination in machine translation?
**On screen** · Trace the top diagram: Source sentence → LLM Translator → Desired faithful output vs. Undesired hallucination, then the 3-row table and project scope note.

**Say** · Machine translation turns a sentence from a source language into a fluent and faithful sentence in a target language. Unlike traditional translation models trained strictly on parallel sentences, LLMs predict fluent text — which makes them prone to adding plausible-sounding facts that are not in the source. This is a general problem across language pairs. For our project’s scope, we focus on sentence-level Modern Chinese-to-Vietnamese translation, aiming to eliminate unsupported additions like the one in red. Following Benkirane et al. (2024, §2.2–2.3) and HAT (Chatterjee et al., 2026), we track omissions separately so a system cannot avoid hallucinations by deleting valid facts, and we accept faithful paraphrases. Document-level context, Vietnamese-to-Chinese translation, and purely stylistic edits are outside our scope.

### Slide 04. What dimensions define MT hallucinations?
**On screen** · Walk top-to-bottom down the taxonomy tree: Severity → Detachment → Oscillatory loops → Zh→Vi Script Risk.

**Say** · Prior work categorizes MT hallucinations along three useful axes. First, HalOmi grades severity from No, Small (1–2 words), Partial (3 or more words), up to Full hallucination. Second, HalloMTBench (2026) separates source detachment — drifting from the source facts — from instruction detachment — breaking formatting or language rules. Third, for Chinese-to-Vietnamese specifically, models can leak untranslated Han characters or copy source spans directly into Vietnamese. *Handover:* With these failure modes defined, where in the translation pipeline does the literature intervene? I’ll hand over to Speaker 2.

---

## Speaker 2 · Literature Review (Slides 05–11 · ~5 min)
*Suggested speaker: Phạm Hữu Nam*

### Slide 05. Where can we intervene against hallucinations?
**On screen** · Trace the 3-branch literature tree: After translation → During decoding → During training.

**Say** · Recent research intervenes at three distinct stages. Benkirane et al. (2024) intervene after translation to detect hallucinations using LLMs or cross-lingual embeddings. Sennrich et al. (2024) intervene during decoding by rescoring token probabilities. Tang et al. (2025) intervene during training using preference optimization. Each stage represents a different trade-off between training compute and test-time latency.

### Slide 06. Three detection architectures compared on HalOmi
**On screen** · Reveal each detection track from top to bottom: (1) BLASER 2.0-QE SOTA, (2) Cross-lingual Embeddings, (3) Zero-shot LLMs.

**Say** · Before comparing scores, let’s see the three detection architectures tested by Benkirane et al. (EMNLP 2024 Findings). All three take a source sentence and a translation without needing a reference. First, the previous SOTA is BLASER 2.0-QE, which scores translation quality directly. Second, four cross-lingual embedding models — SONAR, OpenAI text-embedding-3-large, Cohere Embed v3, and Mistral-embed — encode source and translation separately and flag pairs whose cosine similarity falls below one threshold tuned on DE↔EN (301 pairs). Third, eight zero-shot LLMs are prompted directly for a binary verdict at temperature 0 — though Llama3-8B had to be excluded because an 8B model failed to understand the task (§2.3, footnote 2).

### Slide 07. Detection across High- & Low-Resource pairs (HalOmi)
**On screen** · Show the original Figure 2 chart at the top (contrasting HRLs on the left vs. LRLs on the right), then reveal the 3-row summary below.

**Say** · Here are the results across 16 HalOmi directions (2,558 test sentences). As Figure 2 shows at a glance, the two high-resource clusters on the left are much higher than all four low-resource clusters on the right. On high-resource pairs, Llama3-70B averages 0.63 MCC versus 0.46 for BLASER-QE; on Chinese specifically (Figure 15), Llama3-70B and OpenAI embeddings reach 0.78 MCC on EN→ZH while SONAR leads ZH→EN at 0.65. On low-resource pairs, all detectors drop below 0.35, with Claude Sonnet leading LLMs and Claude Opus reaching 0.28 on ES↔YO versus 0.11 for BLASER-QE. Crucially, detection alone still leaves errors unfixed.

### Slide 08. Source- & Language-Contrastive Decoding
**On screen** · Walk through the contrastive input diagram (left), then reveal the resource-group comparison chart from Tables 1 & 3 (right).

**Say** · Sennrich et al. (EACL 2024) modify the decoding objective without retraining or external models, subtracting token probabilities under a random source sentence (λ_src = 0.7) and a wrong language indicator (λ_lang = 0.1). Across 57 Flores-101 directions on M2M-100, the chart shows why resource level matters: low-resource X-branch pairs get the biggest gains, cutting severe errors (chrF2 below 10) from 13.0% to 2.0% and gaining +3.3 chrF2, while oscillatory loops drop 92% overall. By contrast, high-resource pairs already have 0.0% severe errors and actually drop −0.6 chrF2 (61.3 to 60.7, Table 1) under a uniform penalty. Their LLM proof of concept (§5) only tested language-contrastive decoding on Llama-2 En→De/Fr.

### Slide 09. Hallucination-focused Preference Optimization (CPO)
**On screen** · Trace the 4-step pipeline (top), emphasizing Step 3 (99.6% MR) and the Table 4 & 6 comparison table (bottom).

**Say** · Tang et al. (NAACL 2025) target LLM hallucinations at training time on ALMA-7B-R. First, they translate millions of NewsCrawl sentences and flag hallucinations using BLASER 2.0-QE (HS ≥ 0.5). Second, they repair flagged sentences offline: testing multiple strategies in Table 3, epsilon sampling (n = 40) with LaBSE re-ranking achieves a 99.6 percent average mitigation rate. Third, they fine-tune with Scaled Contrastive Preference Optimization mixed with general quality data, cutting hallucination rate by 96 percent (from 0.127% to 0.005%) while preserving WMT’23 COMET at 81.6 and outperforming SFT alone (Table 6). The catch is compute: Appendix B reports about 1,150 V100 GPU hours for offline mining plus 8 H100 GPUs for training, and only English-to-X directions were tested.

### Slide 10. Why span-level rationale beats bare binary labels
**On screen** · Compare HAT (left) with Benkirane et al. lessons (right).

**Say** · For evaluation, two lessons stand out. HAT (Chatterjee et al., ACL 2026) shows why annotation must separate true hallucinations from ordinary translation errors and mark the exact unsupported span. Combined with Benkirane et al.’s warning about class imbalance and weak 8B judges, a bare 0-or-1 label is too opaque. Asking our judge for a structured label, unsupported span, and short rationale lets bilingual readers audit whether the judge actually caught the real error.

### Slide 11. Comparing approaches and locating our gap
**On screen** · Walk down the four rows of the table, landing on the highlighted bottom row.

**Say** · Putting all three papers side by side clarifies our research gap. Detection alone does not repair; uniform contrastive decoding hurts clean high-resource translations; and CPO requires compute far beyond student Kaggle GPUs and has not been tested on Chinese-to-Vietnamese. *Handover:* What we need is a general, training-free detect-and-verify framework that we can adapt to Chinese-to-Vietnamese on Kaggle 2× T4. Speaker 3 will present our project design.

---

## Speaker 3 · Data & Proposed Method (Slides 12–15 · ~3.5 min)
*Suggested speaker: Huỳnh Chí Tôn*

### Slide 12. Adapting a general framework to Zh → Vi
**On screen** · Read the central question and contrast the General core (left) with the Zh→Vi adaptation (right).

**Say** · Our central research question is general: given the same flagged sentences and one repair generation per sentence, does asking the model to verify its draft against the source reduce hallucinations better than blind retranslation or direct rewriting? The core pipeline — multilingual LaBSE filtering, source-guided revision, and blinded evaluation — is language-agnostic. To adapt it to Chinese-to-Vietnamese, we add a Han-character leakage check, evaluate on VLSP 2022, and deliver a Zh-to-Vi hallucination evaluation set runnable on Kaggle 2× T4.

### Slide 13. Chinese–Vietnamese splits in VLSP 2022 (ViBidirectionMT-Eval)
**On screen** · Point to the official split table, then the amber box covering limitations and the FLORES-200 backup.

**Say** · We use the Chinese-to-Vietnamese splits of VLSP 2022 from ViBidirectionMT-Eval: 300,348 train, 1,000 dev, and 1,000 test pairs, keeping official splits and stable sentence IDs. Using Vietnamese data directly addresses a practical, under-studied language pair. We explicitly account for two dataset limitations: first, VLSP has no pre-existing hallucination labels, so we generate drafts and label them; second, it is gated on Hugging Face — if access is not approved by Day 2, we switch immediately to open FLORES-200 (`zho_Hans → vie_Latn`, 997 dev and 1,012 test pairs) so our schedule never stalls.

### Slide 14. Selective hybrid detection and source-guided revision
**On screen** · Trace the full-width architecture diagram: Baseline draft → Hybrid Gate (dashed passthrough vs. flagged path) → B / C / D → Eval.

**Say** · Here is our unified pipeline. First, Qwen2.5-3B-Instruct in FP16 generates one deterministic draft `y0` per Chinese sentence. Second, our hybrid gate flags a draft if either a CJK regex detects leaked Han characters or LaBSE cosine similarity falls below a cutoff frozen on dev — motivated by LaBSE’s strong alignment performance in Tang et al. (Table 3). Unflagged sentences keep `y0` across all four systems. Flagged sentences enter three competing repair branches — B, C, and D — before blinded evaluation.

### Slide 15. Four systems, one baseline, clean ablation
**On screen** · Walk down the A / B / C / D comparison table, highlighting C vs. D as the ablation.

**Say** · Our experiment compares four systems on the exact same checkpoint, drafts, and flagged IDs. System A keeps `y0` using deterministic decoding. System B retranslates the Chinese source using fixed-seed sampling — sampling is necessary because re-running A’s exact prompt deterministically would just repeat `y0`. System C is our ablation control: it sees both `source_zh` and `y0` and rewrites directly without a claim check. System D lists unsupported entities, dates, or causes against `source_zh` before rewriting. We test deterministic decoding for C and D on dev first so that D versus C cleanly isolates the explicit checking step. Any parse failure falls back to `y0` and is logged. *Handover:* Next, Speaker 4 will explain how we evaluate, analyze, and execute this plan.

---

## Speaker 4 · Evaluation, Analysis & Future Work (Slides 16–20 · ~3.5 min)
*Suggested speaker: Bùi Nguyễn Đức Trọng*

### Slide 16. Independent LLM judge with human cross-check
**On screen** · Walk through the four rows: Judge selection, Blinded JSON output, Human validation (Cohen’s κ), and Sample budget.

**Say** · To avoid self-preference bias and the small-model weakness noted by Benkirane et al., we choose a capable LLM judge from a different model family than Qwen2.5 and freeze its prompt and JSON rubric on dev. The judge sees only the Chinese source and one Vietnamese translation — never the system name or flag status — and outputs a label, error type, unsupported span, and reason. Two Chinese–Vietnamese readers independently label 30 to 50 blinded outputs; we report Cohen’s kappa (to handle class imbalance) and agreement with the judge. We aim to judge all 1,000 test IDs, falling back to 200–300 preselected random IDs only if the dev pilot exceeds budget.

### Slide 17. How will we evaluate faithfulness, quality, and cost?
**On screen** · Walk down the three metric rows: Hallucination & safety, Translation quality, and Detector & runtime.

**Say** · We evaluate along three dimensions. First, faithfulness and safety: hallucination rate with raw counts `n/N`, successful repairs, newly introduced errors, CJK leakage rate, and unusable or fallback rate. Second, overall translation quality on all 1,000 test sentences using both chrF++ (character and word overlap) and COMET-22 (semantic adequacy, so valid Vietnamese paraphrases are not penalized). Third, detector MCC, precision, recall, token usage, and wall-clock runtime on T4.

### Slide 18. Quantitative comparison and four error cases
**On screen** · Point to the 4-row error analysis table and the dev pilot gate note at the bottom.

**Say** · Beyond paired tables with bootstrap confidence intervals and raw counts, we will inspect four representative error cases: Case 1 where D removes an unsupported span that B and C leave in; Case 2 where a flagged hallucination survives all repairs; Case 3 where our hybrid gate misses a subtle hallucination; and Case 4 where revision harms a clean draft by dropping a date or entity. Note also our dev pilot safeguard: if baseline hallucination rate on 50–100 dev sentences is below 5 percent, we immediately add a weaker model like Qwen2.5-1.5B or NLLB-200, or a noisy subset, before locking test.

### Slide 19. Which observed errors should guide the next step?
**On screen** · Read the three `error pattern → next experiment` rows.

**Say** · Looking ahead, our future work is directly tied to what error analysis reveals. If the hybrid gate misses subtle additions, we will upgrade to reference-free QE such as COMETKiwi or multilingual NLI. If inference-time revision still leaves residual errors, we can mine preference pairs from VLSP train for LoRA-SFT or CPO following Tang et al., or test selective contrastive decoding following Sennrich et al. Finally, because our core framework is language-agnostic, we can extend it to document-level MT and other language pairs such as English–Vietnamese or Japanese–Vietnamese by swapping the script check.

### Slide 20. Papers, models, datasets, and metrics
**On screen** · Leave the two-column references visible during Q&A.

**Say** · Here are the full references for the papers, models, datasets, and metrics behind our seminar. Thank you for listening — we are happy to take your questions.

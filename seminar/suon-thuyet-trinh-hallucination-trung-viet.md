# Mitigating Hallucinations in LLM Translation

**Seminar outline and speaker script (Flow 2)** · 20 slides · ~15 minutes · 4 speakers

- **Presenters:** Nguyễn Chánh Chương · Phạm Hữu Nam · Huỳnh Chí Tôn · Bùi Nguyễn Đức Trọng
- **Course:** CS418 Natural Language Processing, University of Science, VNU-HCM
- **Files:** Open [slides-hallucination-trung-viet.html](slides-hallucination-trung-viet.html) alongside this script. Full experimental details are in [bao-cao-pipeline-hallucination-trung-viet.md](docs/bao-cao-pipeline-hallucination-trung-viet.md).

---

## Speaker 1 · Problem, Taxonomy & Literature Map (Slides 01–04 · ~2 min)
*Suggested speaker: Nguyễn Chánh Chương*

### Slide 01. Mitigating Hallucinations in LLM Translation
**On screen** · Title, group members, course, and the 3-stage roadmap.

**Say** · Hello everyone. Today our group presents our seminar on mitigating hallucinations in large language model machine translation, moving from general methods to our planned adaptation for Chinese-to-Vietnamese. We organize the talk around three intervention stages — detection, decoding-time mitigation, and training-time preference optimization — before introducing our project proposal.

### Slide 02. What is hallucination in LLM machine translation?
**On screen** · Compare the Zh→Vi boundary table (left) with the real ALMA-7B-R repetition failure from Table 24 (right).

**Say** · Unlike traditional translation models trained strictly on parallel sentences, LLMs are trained to generate fluent text — which makes them prone to adding plausible-sounding details not in the source, or collapsing into repetition. On the left, adding “vì mưa lớn” to a sentence that only gives the day is a hallucination; dropping “Friday” is an omission; and rephrasing the same meaning is a faithful paraphrase. On the right is a real failure from Tang et al. (2025, Table 24), where ALMA-7B-R repeats the Chinese word for “answer” dozens of times.

### Slide 03. Which hallucination types do methods target? (4 steps)
**On screen** · Reveal each branch of the taxonomy tree top-to-bottom.

**Say** · Prior work categorizes MT hallucinations along four dimensions needed to understand the methods ahead. *(Step 1)* HalOmi grades severity from No, Small (1–2 words), Partial, up to Full hallucination (Dale et al., 2023). *(Step 2)* HalloMTBench separates source detachment — inventing facts — from instruction detachment — breaking prompt or language rules (Zhang et al., 2026). *(Step 3)* Raunak et al. (2021) measure oscillatory n-gram loops. *(Step 4)* And Sennrich et al. (2024) address off-target translations and copied source script.

### Slide 04. Where can we intervene against hallucinations? (3 steps)
**On screen** · Reveal the three intervention points: Detection → Decoding → Training.

**Say** · Across the literature, methods intervene at three stages. *(Step 1)* Benkirane et al. (2024) detect hallucinations after translation without a reference. *(Step 2)* Sennrich et al. (2024) rescore tokens during decoding. *(Step 3)* Tang et al. (2025) mine errors offline and fine-tune models with preference optimization. *Handover:* Speaker 2 will start with Detection.

---

## Speaker 2 · Detection & Decoding-time Mitigation (Slides 05–10 · ~5.5 min)
*Suggested speaker: Phạm Hữu Nam*

### Slide 05. HalOmi benchmark: data, binary labels, and MCC (3 steps)
**On screen** · Reveal each row: What is HalOmi → Binary setup → Why MCC.

**Say** · First, let’s introduce the benchmark before looking at scores. *(Step 1)* HalOmi (Dale et al., 2023) is a human-annotated hallucination benchmark. Benkirane et al. (2024) filter it to natural translations without synthetic perturbations, keeping a DE↔EN dev set of 301 pairs and 16 test directions totaling 2,558 pairs across 8 high-resource and 8 low-resource directions. *(Step 2)* Because individual severity classes are sparse, they merge Small, Partial, and Full into binary Hallucination vs. No Hallucination. *(Step 3)* Since high-resource directions are 79 to 94 percent clean, accuracy would be misleading, so they evaluate using Matthews Correlation Coefficient (MCC).

### Slide 06. Three reference-free detector architectures (3 steps)
**On screen** · Reveal the three detector tracks top-to-bottom.

**Say** · Benkirane et al. compare three reference-free architectures on `(source, translation)` pairs. *(Step 1)* The previous SOTA is BLASER 2.0-QE, which scores translation quality continuously. *(Step 2)* Second, four cross-lingual embeddings — SONAR, OpenAI text-embedding-3-large, Cohere Embed v3, and Mistral-embed — encode source and translation separately and flag pairs below a cosine threshold tuned on DE↔EN. *(Step 3)* Third, eight zero-shot LLMs are prompted directly for a binary verdict — noting that Llama3-8B was excluded because an 8B model struggled to understand the task (§2.3, footnote 2).

### Slide 07. Detection across High- & Low-Resource pairs (HalOmi) (1 step)
**On screen** · Point to Figure 2 at the top, then reveal the 3-row summary below.

**Say** · Figure 2 shows the results at a glance: the two high-resource clusters on the left are much higher than all four low-resource clusters on the right. *(Step 1)* On HRLs, Llama3-70B averages 0.63 MCC versus 0.46 for BLASER-QE, and on Chinese specifically (Figure 15), Llama3-70B and OpenAI embeddings hit 0.78 on EN→ZH while SONAR leads ZH→EN at 0.65. On LRLs, all detectors fall below 0.35, with Claude Sonnet leading LLMs. Crucially, sentence-level binary detection does not locate spans or fix faulty translations.

### Slide 08. Source- & Language-Contrastive Decoding (1 step)
**On screen** · Trace the diagram from the 3 inputs to the contrastive score, then reveal Eq. 1–2.

**Say** · So how do we mitigate errors directly during decoding? Sennrich et al. (EACL 2024) keep the model unchanged and penalize tokens that remain probable under two contrastive inputs: a random source sentence `X′` (weight 0.7) and a wrong target language indicator `l_y′` (weight 0.1). *(Step 1)* By subtracting these contrastive probabilities from the true input probability at each token step, detached hallucinations and off-target outputs are suppressed.

### Slide 09. Large gains on low-resource pairs, trade-off on high-resource (1 step)
**On screen** · Point to the Table 3 chart on the left, then reveal the 3 summary rows on the right.

**Say** · Evaluating M2M-100 and SMaLL-100 across 57 Flores-101 directions reveals a sharp resource split. *(Step 1)* Low-resource X-branch pairs see the largest gains, cutting severe errors (chrF2 below 10) from 13.0% to 2.0% and gaining +3.3 chrF2, while oscillatory loops drop 75 to 92 percent overall. However, high-resource pairs already have 0.0% severe errors and lose −0.6 chrF2 (61.3 to 60.7, Table 1) under a uniform penalty.

### Slide 10. Ablation, LLM proof of concept, and practical limits (1 step)
**On screen** · Point to Table 5 on the left, then reveal the right-hand notes.

**Say** · Table 5 shows that a single random contrastive sentence captures almost the entire gain (+1.34 chrF2), with 2 or 3 inputs adding only +0.1. *(Step 1)* On LLMs (§5), they only tested language-contrastive decoding on Llama-2 for English-to-German and French. Overall, contrastive decoding runs parallel passes on every sentence, requires token-logit access, slightly hurts clean high-resource drafts, and remains untested on Chinese-to-Vietnamese. *Handover:* Next, Speaker 3 will cover training-time preference optimization in Tang et al. (2025).

---

## Speaker 3 · Training-time Mitigation & Synthesis (Slides 11–15 · ~4.5 min)
*Suggested speaker: Huỳnh Chí Tôn*

### Slide 11. Why build hallucination-focused preference data?
**On screen** · Trace the 4-step pipeline from NewsCrawl to Scaled CPO.

**Say** · Tang et al. (NAACL 2025) intervene during training so the model avoids hallucinations in a single pass at test time. Because natural hallucinations in strong LLMs are rare — only 0.13% in ALMA-7B-R — standard preference datasets barely cover them. Their pipeline translates 2M to 10M NewsCrawl sentences, flags hallucinations using BLASER 2.0-QE (HS ≥ 0.5), repairs them offline to create 16,612 preference triplets, and fine-tunes ALMA-7B-R with Scaled CPO mixed with general quality data.

### Slide 12. How Tang et al. generate clean candidates (Step 3) (1 step)
**On screen** · Point to the Table 3/14 comparison on the left, then reveal the two explanation rows on the right.

**Say** · How does Step 3 repair flagged drafts offline? Table 3 compares sampling and selection strategies on the hallucinated dev set. *(Step 1)* Sampling 40 candidates with epsilon sampling (ε = 0.02) works because hallucinations vary across samples, giving clean translations room to appear. LaBSE then re-ranks those 40 candidates against the source, reaching a 99.6 percent mitigation rate — beating COMET and chrF utilities. Note that here LaBSE acts as a post-generation candidate re-ranker, not an input gate.

### Slide 13. Scaled CPO and mixing general quality data (3 steps)
**On screen** · Point to the loss formula, then reveal the three explanation rows.

**Say** · Step 4 trains on these preference triplets using Scaled CPO. *(Step 1)* The preference term `L′_P` pushes the model away from faulty `y_d` toward clean `y_p`, scaled by the actual quality gap. *(Step 2)* The NLL term `L_NLL` anchors fluency on `y_p` — Table 6 shows that `L′_P` alone collapses to 3.556% HR. *(Step 3)* Finally, training only on hallucination pairs drops WMT’23 COMET by 1.0 point (81.8 to 80.8), so mixing in general ALMA preference pairs recovers COMET to 81.6.

### Slide 14. 96% hallucination reduction, but heavy offline compute
**On screen** · Walk down the Table 4 & 6 comparison table.

**Say** · On test sets, Scaled CPO cuts hallucination rate by 96 percent — from 0.127% down to 0.005%, outperforming SFT alone (0.078%) while keeping COMET at 81.6 and adding zero test-time latency. However, Appendix B and the Limitations section show the cost: mining rare hallucinations took about 1,150 V100 GPU hours, training used 8 H100 GPUs, the pipeline depends on BLASER 2.0-QE, and only English-to-X pairs were evaluated.

### Slide 15. What we learn across detection, decoding, and training (1 step)
**On screen** · Walk down the 3-row synthesis table, then reveal the bottom takeaway box.

**Say** · Comparing all three papers clarifies the trade-off. Detection alone leaves errors unfixed; uniform contrastive decoding hurts clean high-resource drafts; and CPO requires compute far beyond student Kaggle GPUs. *(Step 1)* This brings us to our group’s inference-time hypothesis, which Speaker 4 will present next.

---

## Speaker 4 · Project Proposal, Takeaways & References (Slides 16–20 · ~3 min)
*Suggested speaker: Bùi Nguyễn Đức Trọng*

### Slide 16. Adapting lessons to Chinese → Vietnamese at inference
**On screen** · Distinguish published facts (row 1) from our group’s hypothesis (row 2) and open unknowns (row 3).

**Say** · Drawing directly on these lessons, our project asks one focused question: on Chinese-to-Vietnamese, if we selectively flag only suspicious drafts — via embedding mismatch or untranslated Han characters — and ask the LLM to verify the draft against the source before rewriting, can a single repair call reduce hallucinations better than blind retranslation? Importantly, Tang et al. used LaBSE as a re-ranker; whether LaBSE works as an input gate and whether a 3B LLM can self-verify on Zh→Vi are hypotheses we still need to test.

### Slide 17. Why VLSP 2022 (ViBidirectionMT-Eval) fits our question
**On screen** · Point to the official splits table and the limitations/backup box.

**Say** · To test this question, we need modern Chinese sources paired with Vietnamese references and clean dev/test splits to tune thresholds without leakage. VLSP 2022 (`ViBidirectionMT-Eval`) fits with 300,348 train, 1,000 dev, and 1,000 test pairs. Two caveats: VLSP contains bilingual pairs, not hallucination labels — so we generate drafts and add labels — and Hugging Face access is gated, so if unapproved by Day 2 we switch to open FLORES-200 (`zho_Hans → vie_Latn`).

### Slide 18. What we will test and how we judge success
**On screen** · Walk through Scope & baselines, Success criteria, and Auditability.

**Say** · We evaluate sentence-level Zh→Vi inference on `Qwen2.5-3B-Instruct` on Kaggle 2× T4, comparing a 1-pass baseline against retranslation, direct rewriting, and source-guided revision on identical flagged IDs. Success means lower hallucination rate (tracking omissions, new errors, and Han leakage) without hurting `chrF++` or `COMET-22`. Following HAT (Chatterjee et al., 2026) and Benkirane’s 8B warning, we use a capable different-family LLM judge outputting span and rationale, cross-checked by two bilingual readers. If our dev pilot shows baseline HR below 5%, we add a weaker model or noisy subset before locking test.

### Slide 19. Key takeaways and error-driven next steps (3 steps)
**On screen** · Reveal each `lesson → next step` row.

**Say** · In conclusion, each paper points to a clear next step depending on what our held-out errors show: *(Step 1)* upgrading the gate to reference-free QE like COMETKiwi if embeddings miss subtle additions; *(Step 2)* applying contrastive decoding selectively on flagged sentences; or *(Step 3)* mining VLSP train pairs for LoRA-SFT or CPO if inference revision leaves residual errors.

### Slide 20. References
**On screen** · Leave the two-column references visible during Q&A.

**Say** · Here are the full references for the papers, models, datasets, and metrics behind our seminar. Thank you — we are happy to take your questions.

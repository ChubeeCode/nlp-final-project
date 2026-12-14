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

**Say** · First, let’s define what hallucination means in LLM-based translation. Unlike traditional translation models trained strictly on parallel sentences, LLMs are trained to generate fluent text — which makes them prone to adding plausible-sounding details not in the source, or collapsing into repetition. On the left, adding “vì mưa lớn” to a sentence that only gives the day is a hallucination; dropping “Friday” is an omission; and rephrasing the same meaning is a faithful paraphrase. On the right is a real failure from Tang et al. (2025, Table 24), where ALMA-7B-R repeats the Chinese word for “answer” dozens of times.

### Slide 03. Which hallucination types do methods target? (4 steps)
**On screen** · Reveal each branch of the taxonomy tree top-to-bottom.

**Say** · Building on those examples, prior work categorizes MT hallucinations along four dimensions so detectors and mitigators target the right failure mode. *(Step 1)* HalOmi grades severity from No, Word-level (1–2 words), Partial, up to Full hallucination (Dale et al., 2023). *(Step 2)* HalloMTBench separates source detachment — inventing facts — from instruction detachment — breaking prompt or language rules (Zhang et al., 2026). *(Step 3)* Raunak et al. (2021) measure oscillatory n-gram loops via the **TNG** (*Top N-Gram*) metric. *(Step 4)* And Sennrich et al. (2024) address off-target translations and copied source script.

### Slide 04. Where can we intervene against hallucinations? (4 steps)
**On screen** · Reveal the four branches: Detection → Decoding → Training → Other avenues (...).

**Say** · Once we know the error types, the next question is where in the pipeline we can intervene. This seminar focuses on three core tracks. *(Step 1)* Post-MT detection in Benkirane et al. (2024). *(Step 2)* Decoding-time rescoring in Sennrich et al. (2024). *(Step 3)* Training-time preference optimization in Tang et al. (2025). *(Step 4)* Beyond these three, other avenues include data filtering, prompting or RAG, and MBR decoding. *Handover:* Speaker 2 will now walk through Track 1 (Detection) and Track 2 (Decoding-time mitigation).

---

## Speaker 2 · Detection & Decoding-time Mitigation (Slides 05–10 · ~5.5 min)
*Suggested speaker: Phạm Hữu Nam*

### Slide 05. Detection setup on HalOmi: subset, binary labels, MCC (3 steps)
**On screen** · Reveal each row: HalOmi subset → Binary setup → Why MCC.

**Say** · I’ll start with **Track 1: Post-MT Detection**, covered by Benkirane et al. (EMNLP 2024 Findings). Before comparing detector scores, we need to see how their paper adapts the **HalOmi** benchmark (Dale et al., 2023) for evaluation. *(Step 1)* From HalOmi’s 18 directions (2,865 pairs), Benkirane et al. filter to natural translations without synthetic perturbations, keeping a DE↔EN dev set (301 pairs) and 16 test directions (2,558 pairs). *(Step 2)* Because individual severity classes are sparse, they merge Word-level (called Small in Benkirane), Partial, and Full into binary Hallucination vs. No Hallucination. *(Step 3)* Since high-resource directions are 79 to 94 percent clean, accuracy would be misleading, so they evaluate detectors with Matthews Correlation Coefficient (MCC).

### Slide 06. Three reference-free detector architectures (3 steps)
**On screen** · Reveal the three detector tracks top-to-bottom.

**Say** · Using that binary setup and MCC metric, Benkirane et al. compare three reference-free architectures on `(source, translation)` pairs. *(Step 1)* The previous SOTA is BLASER 2.0-QE, which scores translation quality continuously. *(Step 2)* Second, four cross-lingual embeddings — SONAR, OpenAI text-embedding-3-large, Cohere Embed v3, and Mistral-embed — encode source and translation separately: when a translation hallucinates, its meaning drifts from the source and cosine similarity drops below threshold `τ`. Crucially, they tune `τ` once on the DE↔EN dev set (`n = 301`) and transfer that single threshold zero-shot to all 16 test directions. *(Step 3)* Third, eight zero-shot LLMs are prompted directly for a binary verdict — noting that Llama3-8B was excluded because an 8B model struggled to follow the task reliably.

### Slide 07. Detection across High- & Low-Resource pairs (HalOmi) (1 step)
**On screen** · Point to Figure 2 at the top, then reveal the 3-row summary below.

**Say** · So how do those three architectures perform? Figure 2 shows the results at a glance: the two high-resource clusters on the left are much higher than all four low-resource clusters on the right. *(Step 1)* On HRLs, Llama3-70B averages 0.63 MCC versus 0.46 for BLASER-QE, and on Chinese specifically (Figure 15), Llama3-70B and OpenAI embeddings hit 0.78 on EN→ZH while SONAR leads ZH→EN at 0.65. On LRLs, all detectors fall below 0.35, with Claude Sonnet leading LLMs. Crucially, sentence-level detection only flags outputs — it neither locates spans nor fixes faulty translations.

### Slide 08. Source- & Language-Contrastive Decoding (1 step)
**On screen** · Trace the diagram from the 3 inputs to the contrastive score, then reveal Eq. 1–2.

**Say** · Because post-MT detection only flags errors without fixing them, we move to **Track 2: Decoding-time mitigation** in Sennrich et al. (EACL 2024). Keeping model weights unchanged, at each token step they penalize tokens that remain probable under a random source sentence `X′` (weight 0.7) and a wrong target language indicator `l_y′` (weight 0.1). *(Step 1)* Subtracting these contrastive probabilities directly suppresses detached hallucinations and off-target outputs during generation.

### Slide 09. Large gains on low-resource pairs, trade-off on high-resource (1 step)
**On screen** · Point to the Table 3 chart on the left, then reveal the 3 summary rows on the right.

**Say** · Applying this contrastive formula to M2M-100 and SMaLL-100 across 57 Flores-101 directions reveals a sharp resource split. *(Step 1)* Here, `chrF2` measures character–word overlap against the reference, and `chrF2 < 10` flags severely broken translations. Low-resource X-branch pairs see the largest gains, cutting severe errors from 13.0% to 2.0% and gaining +3.3 chrF2, while **TNG** oscillatory loops drop 75 to 92 percent overall. However, high-resource pairs already have 0.0% severe errors and lose −0.6 chrF2 (61.3 to 60.7, Table 1) under a uniform penalty.

### Slide 10. Ablation, LLM proof of concept, and practical limits (1 step)
**On screen** · Point to Table 5 on the left, then reveal the right-hand notes.

**Say** · Following that resource split, the authors check minimal compute and LLM applicability. Table 5 shows that a single random contrastive sentence captures almost the entire gain (+1.34 chrF2), with 2 or 3 inputs adding only +0.1. *(Step 1)* On LLMs, they only tested language-contrastive decoding on Llama-2 for English-to-German and French. Overall, contrastive decoding runs parallel passes on every sentence, requires token-logit access, and slightly hurts clean high-resource drafts. *Handover:* To avoid inference-time latency, Speaker 3 will now cover **Track 3: Training-time optimization** in Tang et al. (2025).

---

## Speaker 3 · Training-time Mitigation & Synthesis (Slides 11–15 · ~4.5 min)
*Suggested speaker: Huỳnh Chí Tôn*

### Slide 11. Why build hallucination-focused preference data?
**On screen** · Trace the 4-step pipeline from NewsCrawl to Scaled CPO.

**Say** · Building on Nam’s decoding section, I’ll present **Track 3: Training-time mitigation** from Tang et al. (NAACL 2025), which bakes hallucination avoidance into the weights for zero test-time latency. Because natural hallucinations in strong LLMs are rare — only 0.13% in ALMA-7B-R — standard preference datasets barely cover them. Their 4-step pipeline translates 2M to 10M NewsCrawl sentences, flags hallucinations using BLASER 2.0-QE (HS ≥ 0.5), repairs them offline to create 16,612 preference triplets, and fine-tunes ALMA-7B-R with Scaled CPO mixed with general quality data.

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

### Slide 16. Adapting lessons to Chinese → Vietnamese at inference (3 steps)
**On screen** · Hypothesis banner is visible first; reveal the pipeline in 3 steps: (1) Data → Draft → Gate, (2) Clean vs. A/B/C/★D 1-call repair, (3) Evaluation.

**Say** · Drawing directly on these lessons, here is our group’s hypothesis and end-to-end experimental blueprint for Chinese-to-Vietnamese: if we selectively flag suspicious drafts and prompt the LLM to **verify against the source before rewriting**, can one repair call cut hallucinations better than blind retranslation without hurting clean outputs? *(Step 1)* From `VLSP 2022`, `Qwen2.5-3B` generates a 1-pass draft `y₀`, which passes through a selective gate checking for untranslated Han characters or `LaBSE` drift below `τ`. *(Step 2)* Clean drafts keep `y₀` untouched at zero extra cost, while flagged drafts enter a 1-call comparison across A (baseline), B (blind retranslation), C (direct edit), and **D (source-guided revision)**. *(Step 3)* Finally, all outputs go through blind evaluation on hallucination rate, translation quality, and side effects. Crucially, whether `LaBSE` works as an input gate and whether a 3B LLM can self-verify on `Zh → Vi` remain open hypotheses to test on Kaggle 2× T4.

### Slide 17. Dataset: VLSP 2022 (Zh → Vi) & Evaluation Schema
**On screen** · Official VLSP 2022 splits and roles table on top; two side-by-side schema cards showing a raw VLSP pair (left) vs. our annotated evaluation record (right) below.

**Say** · For data, we use the Chinese-to-Vietnamese splits of **VLSP 2022** (`ViBidirectionMT-Eval`): 300,348 train pairs for few-shot examples or optional `LoRA-SFT / CPO`, 1,000 dev pairs to tune the `LaBSE` threshold `τ` and lock prompts, and 1,000 held-out test pairs to evaluate A, B, C, and D. As shown below, raw VLSP pairs only give `(source_zh, ref_vi)` without hallucination labels, so we generate `Qwen2.5-3B` outputs, log the gate signal, and attach blind LLM judge JSON labels to construct our evaluation dataset.

### Slide 18. How we judge success: Hallucination, Quality, and Cost (3 steps)
**On screen** · Press `→` to reveal the three rows top-to-bottom: `Q1` (Hallucination cut) → `Q2` (MT quality) → `Q3` (Per-branch compute cost).

**Say** · To judge which branch truly wins, we evaluate three questions top-to-bottom. *(Step 1 — Q1)* Which branch cuts hallucinations best without introducing new errors, Han leakage, or fallbacks? We run fully automated blind evaluation with a capable different-family LLM judge (>8B, outputting span and reason), isolating `A → B → C → D` on identical flagged IDs. *(Step 2 — Q2)* Does cutting hallucinations hurt translation quality? We score `chrF++` and `COMET-22` across all 1,000 test pairs to verify repairs don’t drop source meaning. *(Step 3 — Q3)* What is the compute cost per branch on identical Kaggle 2× T4 hardware? Baseline A costs `N` calls; B and C cost `N + K` calls; and our proposed branch D costs `N + K` calls plus one short verification line. Finally, if our dev pilot shows baseline HR below 5%, we add a weaker model or noisy subset before locking test.

### Slide 19. Key takeaways and error-driven next steps (3 steps)
**On screen** · Reveal each `lesson → next step` row.

**Say** · In conclusion, each paper points to a clear next step depending on what our held-out errors show: *(Step 1)* upgrading the gate to reference-free QE like COMETKiwi if embeddings miss subtle additions; *(Step 2)* applying contrastive decoding selectively on flagged sentences; or *(Step 3)* mining VLSP train pairs for LoRA-SFT or CPO if inference revision leaves residual errors.

### Slide 20. References
**On screen** · Leave the two-column references visible during Q&A.

**Say** · Here are the full references for the papers, models, datasets, and metrics behind our seminar. Thank you — we are happy to take your questions.

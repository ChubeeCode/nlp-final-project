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

**Say** · Look at the example on the left. The source says the meeting was moved to Friday. The translation adds “because of heavy rain.” The source gives no reason, so that extra detail is a hallucination. Leaving out Friday is an omission. Saying “rescheduled for Friday” keeps the same meaning. Now look at the example on the right. The model gets stuck and repeats the same word. So these errors can show up in different ways.

### Slide 03. Which hallucination types do methods target? (4 steps)
**On screen** · Reveal each branch of the taxonomy tree top-to-bottom.

**Say** · Researchers look at these errors in four ways.

*(Step 1)* HalOmi asks how much of the sentence is affected, from no error to a few words or even the whole sentence.

*(Step 2)* HalloMTBench checks whether the output moves away from the source or breaks the instructions.

*(Step 3)* TNG helps spot words or phrases that repeat much more often than they do in the source.

*(Step 4)* We can also check if the model answers in the wrong language or copies text from the source.

### Slide 04. Where can we intervene against hallucinations? (4 steps)
**On screen** · Reveal the four branches: Detection → Decoding → Training → Other avenues (...).

**Say** · So when can we deal with these errors?

*(Step 1)* Benkirane and colleagues check for errors after the model translates.

*(Step 2)* Sennrich and colleagues change how the model chooses the next word or part of a word while it translates.

*(Step 3)* Tang and colleagues use pairs of bad and corrected translations to train the model to prefer the better one.

*(Step 4)* There are other options, like changing the prompt. We’ll focus on these three today.

**Handoff to Nam** · Nam will take us through the first two approaches, starting with how to find errors in a translation that’s already been written.

---

## Speaker 2 · Detection & Decoding-time Mitigation (Slides 05–10 · ~5.5 min)
*Suggested speaker: Phạm Hữu Nam*

### Slide 05. Detection setup on HalOmi: subset, binary labels, MCC (3 steps)
**On screen** · Reveal each row: HalOmi subset → Binary setup → Why MCC.

**Say** · I’ll start with our first track — **Post-MT Hallucination Detection**. In practice, we have no reference translation and cannot audit every output manually, so we need an automatic gate to flag suspicious drafts. Benkirane et al. (EMNLP 2024 Findings) act as an **empirical benchmark** evaluating how well LLMs and multilingual embeddings perform compared to the previous SOTA, **BLASER 2.0-QE**. *(Step 1)* To run that comparison, they use **HalOmi** (Dale et al., 2023) — 18 translation directions across high- and low-resource languages totaling 2,865 human-annotated `(source, translation)` pairs. They filter out synthetic perturbations to keep natural translations, using 301 DE↔EN pairs as dev and the other 16 directions (2,558 pairs) as test. *(Step 2)* Because individual severity classes are sparse, they merge Word-level (called Small in Benkirane), Partial, and Full into binary `1` (Hallucination) vs. `0` (Clean). *(Step 3)* Since high-resource directions are 79 to 94 percent clean, raw accuracy would be misleading, so they evaluate with Matthews Correlation Coefficient (MCC).

### Slide 06. Three reference-free detector architectures (3 steps)
**On screen** · Reveal the three detector tracks top-to-bottom.

**Say** · Using that binary setup and MCC metric, Benkirane et al. compare three reference-free architectures on `(source, translation)` pairs. *(Step 1)* The previous SOTA is BLASER 2.0-QE, which scores translation quality continuously. *(Step 2)* Second, four cross-lingual embeddings — SONAR, OpenAI text-embedding-3-large, Cohere Embed v3, and Mistral-embed — encode source and translation separately: when a translation hallucinates, its meaning drifts from the source and cosine similarity drops below threshold `τ`. Crucially, they tune `τ` once on the DE↔EN dev set (`n = 301`) and transfer that single threshold zero-shot to all 16 test directions. *(Step 3)* Third, eight zero-shot LLMs (`GPT-4/4o`, `Claude`, `Llama3-70B`, etc.) are prompted directly for a binary `0/1` verdict without threshold tuning.

### Slide 07. Detection across High- & Low-Resource pairs (HalOmi) (1 step)
**On screen** · Point to Figure 2 at the top, then reveal the 3-row summary below.

**Say** · So how do those three architectures perform? Figure 2 shows the results at a glance: the two high-resource clusters on the left are much higher than all four low-resource clusters on the right. *(Step 1)* On HRLs, Llama3-70B averages 0.63 MCC versus 0.46 for BLASER-QE, and multilingual embeddings like GPT emb and SONAR also beat BLASER-QE. On LRLs, every detector drops below 0.40: BLASER-QE still leads on English-centric pairs (`EN↔LRL`), but drops to 0.17 and 0.06 on non-English `ES↔LRL`, trailing Claude Sonnet and GPT4o. Crucially, sentence-level detection only flags outputs — it neither locates spans nor fixes faulty translations.

### Slide 08. Source- & Language-Contrastive Decoding (1 step)
**On screen** · Trace the diagram from the 3 inputs to the contrastive score, then reveal Eq. 1–2.

**Say** · Because post-MT detection only flags errors without fixing them, we move to **Track 2: Decoding-time mitigation** in Sennrich et al. (EACL 2024). Keeping model weights unchanged, at each token step they penalize tokens that remain probable under a random source sentence `X′` (weight 0.7) and a wrong target language indicator `l_y′` (weight 0.1). *(Step 1)* Subtracting these contrastive probabilities directly suppresses detached hallucinations and off-target outputs during generation.

### Slide 09. Large gains on low-resource pairs, trade-off on high-resource (1 step)
**On screen** · Point to the Table 3 chart on the left, then reveal the 3 summary rows on the right.

**Say** · Applying this contrastive formula to M2M-100 and SMaLL-100 across 57 Flores-101 directions reveals a sharp resource split. *(Step 1)* Here, `chrF2` measures character n-gram overlap (`nw = 0`, no word n-grams), and `chrF2 < 10` is a rough automatic proxy for severe defects or off-target outputs — not a human hallucination label. Low-resource X-branch pairs see the largest gains, cutting `chrF2 < 10` from 13.0% to 2.0% and gaining +3.3 chrF2, while **TNG** oscillatory loops drop 75 to 92 percent overall. However, high-resource pairs already have 0.0% severe defects and lose −0.6 chrF2 (61.3 to 60.7, Table 1) under a uniform penalty.

### Slide 10. Ablation, LLM proof of concept, and practical limits (1 step)
**On screen** · Point to Table 5 on the left, then reveal the right-hand notes.

**Say** · Following that resource split, the authors check minimal compute and LLM applicability. Table 5 shows that a single random contrastive sentence captures almost the entire gain (+1.34 chrF2), with 2 or 3 inputs adding only +0.1. *(Step 1)* On LLMs (Figure 2, bottom-left), they tested language-contrastive decoding on Llama-2 Chat for English-to-German and French, cutting off-target rates from **~6–9% down to 0–2%** up to `λ_lang = 0.7`. Overall, contrastive decoding runs parallel passes on every sentence, requires token-logit access, and slightly hurts clean high-resource drafts. *Handover:* To avoid inference-time latency, Speaker 3 will now cover **Track 3: Training-time optimization** in Tang et al. (2025).

---

## Speaker 3 · Training-time Mitigation & Synthesis (Slides 11–15 · ~4.5 min)
*Suggested speaker: Huỳnh Chí Tôn*

### Slide 11. Why build hallucination-focused preference data?
**On screen** · Trace the 4-step pipeline from NewsCrawl to Scaled CPO.

**Say** · Building on Nam’s decoding section, I’ll present **Track 3: Training-time mitigation** from Tang et al. (NAACL 2025), which bakes hallucination avoidance into the weights for zero test-time latency. Because natural hallucinations in strong LLMs are rare — only 0.13% in ALMA-7B-R — standard preference datasets barely cover them. Their 4-step pipeline translates 2M to 10M NewsCrawl sentences, flags hallucinations using BLASER 2.0-QE (HS ≥ 0.5), repairs them offline to create 16,612 preference triplets, and fine-tunes ALMA-7B-R with Scaled CPO mixed with general quality data.

### Slide 12. How Tang et al. generate clean candidates (Step 3) (1 step)
**On screen** · Point to the Table 3/14 comparison on the left, then reveal the two explanation rows on the right.

**Say** · How does Step 3 repair flagged drafts offline? Table 3 compares sampling and selection strategies on the hallucinated dev set. *(Step 1)* In **epsilon sampling** (ε = 0.02), at each token step the sampler keeps only tokens with probability `p ≥ 0.02` before drawing 40 candidates — pruning low-probability noise while preserving enough diversity for clean translations to appear. LaBSE then re-ranks those 40 candidates against the source, reaching a 99.6 percent mitigation rate and beating COMET and chrF utilities. Note that here LaBSE acts as a post-generation candidate re-ranker, not an input gate.

### Slide 13. Scaled CPO and mixing general quality data (3 steps)
**On screen** · Point to Eq. 7 and Eq. 8 plus symbol key, then reveal the three explanation rows.

**Say** · Step 4 trains on these preference triplets using Scaled CPO, defined in Equations 7 and 8. *(Step 1)* In Equation 7, the quality ratio `β log[φ(x, y_p) / φ(x, y_d)]` is added **inside the sigmoid** of the preference term `L′_P`, scaling each pair by the severity gap between clean `y_p` and faulty `y_d`. *(Step 2)* Equation 8 then adds `L_NLL` to anchor fluency on `y_p` — Table 6 shows that `L′_P` alone collapses to 3.556% HR. *(Step 3)* Finally, training only on hallucination pairs drops WMT’23 COMET by 1.0 point (81.8 to 80.8), so mixing in general ALMA preference pairs recovers COMET to 81.6.

### Slide 14. 96% hallucination reduction, but heavy offline compute
**On screen** · Point separately to the test table (Table 4, left) and dev ablation table (Table 6, right), then the compute box below.

**Say** · Let’s separate the test evaluation from the dev loss ablation on this slide. On the **test set (Table 4, left)**, Scaled CPO + ALMA cuts hallucination rate by 96 percent — from 0.127% down to 0.005% — while keeping COMET at 81.6 with zero test-time latency. On the **dev set (Table 6, right)**, the loss ablation shows full `L′_CPO` (0.005%) outperforming NLL/SFT alone (0.078%) and preference-only `L′_P` (3.556%). However, the offline cost is heavy: mining took about 1,150 V100 GPU hours, training used 8 H100 GPUs, the pipeline depends on BLASER 2.0-QE, and only English-to-X pairs were evaluated.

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

### Slide 19. What the three papers establish—and leave open (3 steps)
**On screen** · Reveal each track summary: Detection → Decoding → Training.

**Say** · To conclude, here is what the three papers establish and leave open: *(Step 1)* **Detection** (Benkirane, 2024) shows embeddings and large LLMs can flag HRL errors without references, but cannot localize spans or repair outputs. *(Step 2)* **Decoding** (Sennrich, 2024) cuts loops and severe defects without training, but runs on every input and slightly hurts clean HRLs. *(Step 3)* **Training** (Tang, 2025) achieves a 96% HR drop with zero test-time latency, but shifts heavy mining and GPU cost offline. Overall, mitigating hallucinations trades off detection coverage, inference latency, and offline training cost — and we can discuss future Zh→Vi project extensions during Q&A.

### Slide 20. References
**On screen** · Leave the two-column references visible during Q&A.

**Say** · Here are the full references for the papers, models, datasets, and metrics behind our seminar. Thank you — we are happy to take your questions.

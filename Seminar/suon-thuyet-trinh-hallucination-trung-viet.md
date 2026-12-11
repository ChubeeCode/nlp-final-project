# Reducing hallucinations in Chinese-to-Vietnamese translation

**Seminar outline and speaker script** · 18 slides · 14–15 minutes at a measured pace, including pauses for the examples and diagrams.

Open the [HTML slide deck](slides-hallucination-trung-viet.html) alongside this script. The [pipeline report](bao-cao-pipeline-hallucination-trung-viet.md) contains the full experimental design. Read the **Say** paragraphs aloud and use the other lines as presenter cues.

## Problem and research question

### Slide 01. Reducing hallucinations

**On screen** · The Chinese source and an English gloss of a flawed translation.

**Say** · A translation can be fluent enough to trust and still give the reader a fact that was never in the source. Imagine this sentence in a news update. If you read that a meeting was postponed because of heavy rain, you might repeat the reason as a fact. Our project looks at this problem in Chinese-to-Vietnamese translation. We plan to build an evaluation set and test whether asking a translation model to check its draft against the source helps it remove unsupported details.

### Slide 02. What did the translation add?

**On screen** · Pause after pointing to the highlighted Vietnamese phrase.

**Say** · The Chinese sentence, “会议推迟到周五。”, says that the meeting was postponed until Friday. The Vietnamese draft reads “Cuộc họp được hoãn đến thứ Sáu vì mưa lớn.” The highlighted phrase means “because of heavy rain.” The source provides the new day and leaves the reason unspecified. Notice that the draft gets the meeting and the timing right. That is what makes the extra detail easy to miss. We will use this same sentence to show what counts as an error and how the system is supposed to revise it.

### Slide 03. Which errors count?

**On screen** · Point to each row as you explain the label.

**Say** · The input is one sentence in modern Chinese and the output is one Vietnamese translation. We call an output a hallucination when it adds unsupported content or drifts away from the source. If the translation says only that the meeting was postponed, it has dropped Friday, so we record an omission. A Vietnamese sentence that expresses the same meaning in different words is a faithful paraphrase. These distinctions matter later. A revision that removes the false cause and also drops Friday has changed one kind of error into another.

### Slide 04. Where can we intervene?

**On screen** · Move from training to decoding to post-translation detection.

**Say** · These three papers intervene at different points. Tang and colleagues build preference pairs from faulty and corrected translations and use them to fine-tune a model. That takes suitable pairs and training time. Sennrich and colleagues intervene during decoding by rescoring tokens to favor output grounded in the source. That requires access to the model’s token scores. Benkirane and colleagues detect hallucinations after a translation has been generated, using LLMs or sentence embeddings. We start from post-translation detection and add a revision step for the sentences that it flags.

### Slide 05. Does checking the source improve revision?

**On screen** · Introduce the two project outputs.

**Say** · Our first output is a Chinese-to-Vietnamese evaluation set with hallucination labels from an LLM judge. Our second is a revision method that asks the translator to verify details in its draft before rewriting. The experiment compares that method with two alternatives on the same flagged sentences. One translates the source again, and the other rewrites the existing draft directly. Each revision gets one model call. This setup lets us ask what the explicit checking step adds. The main experiment uses existing checkpoints and runs through inference on Kaggle with two T4 GPUs.

## Data, detection, and revision

### Slide 06. VLSP 2022

**On screen** · Point to the source–reference pair, then the official splits.

**Say** · We use the Chinese-to-Vietnamese portion of VLSP 2022 from ViBidirectionMT-Eval. Each record pairs a Chinese source with a Vietnamese reference. We keep the official train, development, and test splits, and assign a stable ID to each sentence so that we can match outputs across systems. The development set is where we set the prompts and thresholds. The held-out test set is where we compare systems. The training split is available for optional fine-tuning. The references help us score translation quality, while the hallucination judge checks each generated translation directly against its source.

### Slide 07. What does the judge label?

**On screen** · Follow the arrow from the judge’s input to its verdict.

**Say** · The judge receives a Chinese source and one Vietnamese output. In our meeting example, it should mark the output as a hallucination, identify “vì mưa lớn” as the unsupported span, and explain that the source gives no cause for the delay. We ask for a structured response so we can check the label and keep the reason for analysis. The available labels are hallucination, no hallucination, and uncertain. The label summarizes the sentence, while the span and reason help us see whether the judge caught the detail we care about.

### Slide 08. Which translations get revised?

**On screen** · Trace the pipeline through both branches.

**Say** · We start with Qwen2.5-3B-Instruct and generate one Vietnamese draft for each Chinese sentence. LaBSE then compares the draft with its source. A sentence below the cutoff is eligible for revision. A sentence that clears the cutoff keeps the draft across all four systems. During evaluation, the LLM judge also sees retained drafts for the selected test IDs. That matters because a clean-looking batch of revisions could still leave many hallucinations untouched. Including retained drafts gives us a way to measure missed errors in the final outputs.

### Slide 09. How the LaBSE filter works

**On screen** · Distinguish the development cutoff from the judge’s label.

**Say** · LaBSE represents the Chinese source and the Vietnamese draft as vectors in the same space. We calculate their cosine similarity and flag the draft if its score falls below a cutoff selected on development data. We freeze that cutoff before test. This gives us a practical way to decide where to spend a second model call. Its limitation is visible in the example. A sentence can agree with the source on the meeting and the date while adding one unsupported reason. The overlap can keep the similarity high enough for the draft to pass.

### Slide 10. Check the source, then rewrite

**On screen** · Walk through the draft, the claim check, and the corrected Vietnamese sentence.

**Say** · For a flagged sentence, the source-guided prompt gives the model the Chinese sentence and its first Vietnamese draft. It asks the model to check details such as people, places, numbers, dates, and causes, identify anything unsupported, and then rewrite the translation. Here, the check should find that Friday is supported and heavy rain is unsupported. The revised sentence keeps Friday and drops the cause. We save the model’s short explanation for error analysis and give the judge only the final translation and the original source. This example illustrates the intended behavior.

### Slide 11. Four systems, one baseline

**On screen** · Point to C0 and C together when explaining the control.

**Say** · System A keeps the first draft for every sentence. B retranslates flagged sentences from the original Chinese. C zero sees the source and the draft, then rewrites it directly. C sees those same inputs and checks the draft’s claims before rewriting. B, C zero, and C share the same flagged IDs and each gets one generation per flagged sentence. If a revision fails to produce a usable translation, we keep the original and record the failure. Comparing C with B tests the full strategy. Comparing C with C zero shows what the explicit checking step adds to direct revision.

## Evaluation and roadmap

### Slide 12. Keep the judge consistent

**On screen** · Show the shared judging protocol and the human cross-check.

**Say** · We choose the judge, prompt, and rubric on development data and prefer a different checkpoint from the translator. We hide system names and flag status. Two Chinese–Vietnamese readers independently cross-check a sample of 30 to 50 translations, resolve disagreements, and compare their agreed labels with the judge’s. We aim to judge all one thousand test sentences. If the pilot shows that judging exceeds the budget, we select the same 200 to 300 random test IDs for all systems, independently of LaBSE scores. We report uncertain cases and compare IDs with valid judgments across all four systems.

### Slide 13. Fewer errors, faithful translations?

**On screen** · Contrast the judging sample with the full test set used for translation-quality metrics.

**Say** · For each system, the hallucination rate is the number of outputs labeled as hallucinations divided by the number of test IDs with valid judgments across all four systems. We also count successful repairs and newly introduced hallucinations. For overall translation quality, chrF plus plus measures overlap with the Vietnamese reference at the character and word level. COMET adds a measure of semantic quality. We compute both on all one thousand test sentences, even if we use the smaller judging sample. Together, these measures let us check whether a lower hallucination rate comes with a loss in translation quality.

### Slide 14. What would count as a win?

**On screen** · Point first to C versus B and C0, then to C versus A.

**Say** · We would look for a lower hallucination rate in C than in both retranslation and direct revision. We also compare C with the original draft to see whether the improvement carries through to the final output. A promising result would combine fewer hallucinations with stable chrF plus plus and COMET scores and few newly introduced errors. We will report the counts behind the rates. If only a handful of drafts contain errors, a large percentage change can come from a few sentences. The numbers and the examples together will tell us how much confidence to place in the comparison.

### Slide 15. Examine the individual cases

**On screen** · Move through the four examples the team will look for.

**Say** · We plan to examine four kinds of cases. First, a hallucination that C fixes and both alternatives leave in. Second, an error that survives every revision. Third, a faulty draft that LaBSE fails to flag. Fourth, a faithful draft that revision makes worse. For each case, we will inspect the Chinese source, all four Vietnamese outputs, the flagged span, and the judge’s reasoning. These cases help explain where an error entered the pipeline. If a revised sentence loses a date or changes a number, the examples will make that loss visible alongside the scores.

### Slide 16. A two-to-three-week plan

**On screen** · Walk through the three milestones from left to right.

**Say** · In week one, we verify the VLSP splits, measure runtime and GPU memory on Kaggle, and pilot on 50 to 100 development sentences. We tune the LaBSE cutoff, test the judging rubric, and finalize the three revision prompts. If the pilot hallucination rate is below five percent, we add a second translation model or a separately defined set of long or noisy sentences before locking the test settings.

In week two, we run all four systems, judge their outputs, cross-check a sample, and report hallucination rate, chrF plus plus, COMET, and representative errors.

If week three is available, we can judge more outputs or try a second judge. With the main results and enough training data in hand, we can pilot LoRA-SFT. Preference tuning with CPO is a further extension if time allows for a matched comparison.

### Slide 17. Can we remove the error and keep the meaning?

**On screen** · Return to the corrected meeting sentence.

**Say** · Let’s return to the meeting. The corrected Vietnamese sentence still says that it was postponed until Friday. The invented cause is gone. This is the behavior we want to test across many sentences. The four systems give us a way to ask whether the explicit check improves on ordinary retranslation and direct rewriting, and the evaluation will show whether that improvement comes at a cost to translation quality. The sentence on screen is an illustration. The held-out experiment will tell us how often the method can produce this kind of repair.

### Slide 18. References

**On screen** · Leave the references visible for questions.

**Say** · These are the sources behind the project. The first three papers cover detection, preference tuning, and decoding. The remaining references document the data, annotation approach, sentence embeddings, and translation metrics. Thank you. We’re happy to take questions.

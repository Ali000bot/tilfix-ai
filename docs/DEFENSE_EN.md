# TilFix AI defense script

Approximate speaking time is six minutes. Open the demo and executed notebook before presenting.

## 1. Project

TilFix AI is a single-token spelling corrector for messages that switch between Kazakh and Russian. A student might type “Ертен универге барам, потом митинг болады.” The goal is to restore “Ертең” and preserve the Russian wording. We tested whether a word language model improves on a strong edit-based frequency ranker.

## 2. Main finding

On naturally occurring errors, the contextual system put the correct word first at 67.2% of annotated positions. Levenshtein achieved 26.9%, and the frequency ranker achieved 67.2%. The paired context-versus-frequency interval runs from -2.4 to +2.6 percentage points. The large gain over the basic edit-distance system is clear on this sample. The incremental effect of word context remains uncertain.

## 3. Data

Leipzig Kazakh Wikipedia and the Kazakh and Russian UD treebanks provide most of the text. KRCS contributes mixed originals and separate translations. Our dictionary has 141,003 forms from 62,994 training rows and a small documented seed list. We split by document or paired record before injecting errors. The natural evaluation has 119 manually labeled occurrences in 38 original KRCS messages. Their translations are held out. The synthetic test has 650 errors and a near-equal allocation of Kazakh, Russian and constructed mixed inputs.

## 4. System

All rankers receive the same candidates. Levenshtein orders them by edit count and then alphabetically. The second ranker adds a transpose-aware distance, a Kazakh folding prior and log word frequency. The third uses a trained character trigram model. The fourth uses smoothed word n-grams with weak language and stem features. The detector protects valid-looking forms and technical spans. Low-margin proposals stay available for review.

## 5. Evaluation

At known synthetic error positions, context scored 79.5% Top-1 and 84.6% Top-3. The natural results were 67.2% and 68.9%. Applied accuracy on natural errors was 53.8%. This metric includes both detection and the decision to apply. Natural annotation is partial, so we measure detection precision and overcorrection using the synthetic inputs and their clean donors.

## 6. Ablation

Removing word trigrams or character scores yields small changes. The context-versus-frequency interval on synthetic inputs runs from -0.2 to +2.9 percentage points. This is a weak basis for attributing a gain to context. We distinguish improvement over Levenshtein from improvement over an edit-based frequency system.

## 7. Failures

The candidate pool covers 68.9% of natural targets. Several errors involve productive mixed forms such as “барабаннын” to “барабанның.” An absent word limits every ranker. The input “тур” can be valid in Russian, so the detector tends to keep it. The written audit explains more than twenty examples across multiple failure modes.

## 8. Demonstration

I will paste mixed text and select Check spelling. I will open alternatives on a marked word, accept one and ignore another. Then I will compare automatic output against Levenshtein. I can check a new sentence from the audience and show how URLs and identifiers remain in place.

## 9. Conclusion

An edit-based system with training frequencies is a strong reference point. The next study should expand the natural annotation and test morphology and false positives with fully reviewed messages before increasing model complexity.

## Likely questions

**Why two test sets?** Natural examples reveal errors actually observed in sampled mixed messages. Synthetic data supplies controlled categories, known labels and reproducible negative cases.

**Why is candidate recall the same across models?** The pool is shared. The rankers differ in order. A gold form missing from the pool limits every version.

**How did you prevent leakage?** We split the clean corpus by documents and parallel records, then deduplicated by normalized fingerprint. Natural originals and translations are held out together. Validation and synthetic test also avoid duplicated typo–gold pairs. Near duplicates could still survive.

**Are the observations independent?** Multiple errors can occur in one message. Paired confidence intervals resample messages as clusters.

**How do you handle Kazakh suffixes on Russian words?** We use conservative suffix rules and a stem-retention signal. Full morphological generation is outside the fit, so rare inflected borrowings remain a failure mode.

**How do you know the model preserves style?** It uses token substitutions, a small conversational keep list and manual review. Synthetic overcorrection is measured. Natural messages require complete labels before precision can be estimated.

**Why show oracle and live accuracy?** Oracle ranking isolates candidate generation and order. Live output also depends on detecting the typo and applying or abstaining.

**Is the rank score a probability?** Its scale depends on the ranker. The score gap is a validation-tuned decision rule and the interface avoids presenting it as a probability.

**Where is XLM-R?** An optional experiment reranks a fixed shortlist with a masked model. It is unmeasured here. All displayed numbers come from the CPU systems evaluated on the two benchmarks.

**How does Track D apply?** The project includes its word dictionary, edit-distance baseline, trained language models, common held-out targets, Top‑1 and Top‑3, and error analysis. Extending the track from one language to code-switching remains subject to instructor approval.

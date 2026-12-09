"""Generate results-dependent written defense materials."""
import csv
import json
from pathlib import Path

docs = Path("docs")
summary = json.loads(Path("results/summary.json").read_text())
models = {(r["set"], r["model"]): r for r in summary["models"]}
natural = models["natural_krcs", "context"]
syn = models["synthetic", "context"]
ci = {(r["set"], r["contrast"]): r for r in csv.DictReader(open("results/bootstrap.csv"))}


def pc(value):
    return f"{100*value:.1f}%"


def band(dataset):
    row = ci[dataset, "context minus frequency"]
    return f'{100*float(row["cluster_ci_low"]):+.1f} to {100*float(row["cluster_ci_high"]):+.1f} percentage points'


interpretations = {
    "стойт": "The correct Russian verb is in the shortlist, but other local verb forms compete.",
    "Кадымгы": "The vowel ы in place of і survives the folding map and puts the known target beyond the radius.",
    "койсаныз": "The conditional honorific form is absent. A stem-and-suffix generator could propose it.",
    "ким": "A short form is attested. Nearby Kazakh tokens could justify reviewing the possible real-word error.",
    "айьып": "The repair competes with neighboring Kazakh forms such as алып or айып.",
    "жибериниздерші": "The long polite-plural imperative is missing. Folded lookup retrieves only attested forms.",
    "Маразилникке": "Several stem edits coincide with a Kazakh dative ending. The complete form is absent.",
    "халадилникке": "The Russian stem is misspelled and inflected. The full gold form is outside the vocabulary.",
    "барабаннын": "The Russian-derived stem with the Kazakh genitive is absent. Russian inflection is a competing search result.",
    "кірп": "A vowel insertion is enough to recover the converb, but close stem-related forms remain.",
    "жусаныз": "The second-person polite conditional is missing even though other words with similar endings are retrievable.",
    "Вытяжкамнын": "A Russian loan has possessive and genitive morphology together. Surface-form coverage is too sparse.",
    "тур": "The input is also an ordinary Russian noun. The live dictionary check preserves it.",
    "Жууга": "The declined Kazakh infinitive is absent. Russian words can be closer within the shared alphabet.",
    "жок": "The oracle can retrieve жоқ, while the live detector preserves the observed attested form.",
    "кредитиниз": "The Russian stem takes a Kazakh possessive ending. The annotated full form is missing.",
    "аи": "The two-character input fails the length gate. Relaxing the gate would expose many real short words to correction.",
    "саиын": "Several short, common neighboring words compete by similar distance.",
    "просрочкага": "The borrowing needs a Kazakh dative that is absent from the surface dictionary.",
    "киргиниз": "The missing polite optative cannot compete with unrelated Russian near neighbors.",
    "бузылганын": "The gold form combines a participial ending with possession and accusative marking.",
    "каламасаныз": "The negative conditional polite form is absent, beyond what frequency reranking can repair.",
    "Ен": "This short initial token falls below the live minimum length.",
    "умыткан": "The gold participle is missing, leaving forms such as the unrelated Russian убытках.",
    "жоксыз": "A missing polite-person form is replaced by a similar Kazakh form with a different meaning.",
    "оранвп": "The desired converb is absent even though candidates with nearby Kazakh stems occur.",
    "малынвп": "The full converb is missing while several same-ending forms are retrievable.",
    "ковта": "The Russian noun competes with other one-edit strings near the same score.",
    "көмектесіңіздерш": "The final vowel is easily inserted but the long polite plural gold form is absent.",
    "Акшасы": "The gold possessive form is missing despite several short nearby Kazakh words.",
    "мактайсындар": "The second-person plural verb is absent, so restoring letters through the lookup index cannot work.",
    "паракша": "The rule for қ is available but the gold form is missing. A near word may change meaning.",
    "фудбрлка": "Several typing changes hit a Russian noun absent from the training dictionary.",
    "подарокка": "A Russian stem takes Kazakh dative morphology. The learned vocabulary lacks подарокқа.",
}
failures = list(csv.DictReader(open("results/natural_failures.csv")))
cases = []
seen = set()
for row in failures:
    name = row["observed"]
    if name in interpretations and name not in seen:
        cases.append(f'| {row["id"]} | {name} → {row["gold"]} | {row["oracle_candidates"].replace(" | ", ", ") or "–"} | {row["applied"] or "kept"} | {row["diagnosis"]}. {interpretations[name]} |')
        seen.add(name)
assert len(cases) >= 20
counts = ", ".join(f"{n} {kind.lower()}" for kind,n in summary["failure_modes"].items())
analysis = f"""# Natural error analysis

The validation-selected model is **{summary['selected_by_validation']}**. Its automatic correction missed **{len(failures)} of {summary['natural_examples']}** annotated natural target positions. The failure counts are {counts}. The complete audit is in results/natural_failures.csv. The KRCS record identifies the original message in data/raw/KRCS.csv. The word “kept” covers an abstention or a missed detection at that span.

| KRCS record | Observed → gold | Oracle shortlist | Applied | Diagnosis |
|---|---|---|---|---|
""" + "\n".join(cases) + f"""

The table discusses {len(cases)} distinct observed forms. The summary counts target positions and retains recurrence across messages. Missing candidates call for lexicon or morphology work. Missed detections call for better evidence when a valid word could be erroneous. The partial annotations cannot establish a false-positive rate over unjudged natural tokens.
"""
(docs/"ERROR_ANALYSIS.md").write_text(analysis, encoding="utf-8")

script = f"""# TilFix AI defense script

Approximate speaking time is six minutes. Open the demo and executed notebook before presenting.

## 1. Project

TilFix AI is a single-token spelling corrector for messages that switch between Kazakh and Russian. A student might type “Ертен универге барам, потом митинг болады.” The goal is to restore “Ертең” and preserve the Russian wording. We tested whether a word language model improves on a strong edit-based frequency ranker.

## 2. Main finding

On naturally occurring errors, the contextual system put the correct word first at {pc(natural['top1'])} of annotated positions. Levenshtein achieved {pc(models['natural_krcs','baseline']['top1'])}, and the frequency ranker achieved {pc(models['natural_krcs','frequency']['top1'])}. The paired context-versus-frequency interval runs from {band('natural_krcs')}. The large gain over the basic edit-distance system is clear on this sample. The incremental effect of word context remains uncertain.

## 3. Data

Leipzig Kazakh Wikipedia and the Kazakh and Russian UD treebanks provide most of the text. KRCS contributes mixed originals and separate translations. Our dictionary has {summary['vocabulary']:,} forms from {summary['split_counts']['train']:,} training rows and a small documented seed list. We split by document or paired record before injecting errors. The natural evaluation has 119 manually labeled occurrences in 38 original KRCS messages. Their translations are held out. The synthetic test has 650 errors and a near-equal allocation of Kazakh, Russian and constructed mixed inputs.

## 4. System

All rankers receive the same candidates. Levenshtein orders them by edit count and then alphabetically. The second ranker adds a transpose-aware distance, a Kazakh folding prior and log word frequency. The third uses a trained character trigram model. The fourth uses smoothed word n-grams with weak language and stem features. The detector protects valid-looking forms and technical spans. Low-margin proposals stay available for review.

## 5. Evaluation

At known synthetic error positions, context scored {pc(syn['top1'])} Top-1 and {pc(syn['top3'])} Top-3. The natural results were {pc(natural['top1'])} and {pc(natural['top3'])}. Applied accuracy on natural errors was {pc(natural['applied_correct'])}. This metric includes both detection and the decision to apply. Natural annotation is partial, so we measure detection precision and overcorrection using the synthetic inputs and their clean donors.

## 6. Ablation

Removing word trigrams or character scores yields small changes. The context-versus-frequency interval on synthetic inputs runs from {band('synthetic')}. This is a weak basis for attributing a gain to context. We distinguish improvement over Levenshtein from improvement over an edit-based frequency system.

## 7. Failures

The candidate pool covers {pc(natural['has_gold'])} of natural targets. Several errors involve productive mixed forms such as “барабаннын” to “барабанның.” An absent word limits every ranker. The input “тур” can be valid in Russian, so the detector tends to keep it. The written audit explains more than twenty examples across multiple failure modes.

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
"""
(docs/"DEFENSE_EN.md").write_text(script, encoding="utf-8")

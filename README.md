# TilFix AI

Context-aware single-token spelling correction for Kazakh–Russian code-switching. INF 376 Natural Language Processing, Track D.

**Research question**  
Does word context improve spelling correction over edit distance and a strong frequency baseline while preserving mixed-language usage?

## Run the demo

Use Python 3.11–3.14. From the extracted tilfix-ai directory:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open [the editor](http://127.0.0.1:8000) or [the OpenAPI documentation](http://127.0.0.1:8000/docs). The archive includes the compiled React client and learned n-gram counts. All spelling requests run locally. Node is needed only to rebuild or develop the frontend. With Node 20.19+ and pnpm, run `pnpm install --frozen-lockfile` and `pnpm build` in frontend/. For hot reload, keep Uvicorn running and launch `pnpm dev` in a second terminal.

Use **Input** to edit, **Check spelling** to analyze, and **Review** to accept or ignore alternatives. Copy uses only accepted corrections. **Compare** shows the automatic preview from both engines. **Benchmark** gives held-out results. Language tags include an ambiguous label for shared words and a Latin-script label for English-like tokens.

### Genitive and dative endings on Russian stems

The **Case endings** example demonstrates `банкқа → банкке` and `клубдын → клубтың`. When the Russian stem is attested and the observed ending identifies the case, the engine can generate a form missing from the whole-word dictionary. The engine keeps correctly inflected forms. Whole words already in the dictionary and protected tokens retain their normal handling.

The original model benchmark is kept for reproducibility. The new **Genitive and dative morphology** table in **Benchmark** compares the same context checkpoint before and after enabling case generation. Reproduce the comparison with `python -m scripts.compare_loan_morphology`. See [the case morphology report](docs/LOAN_MORPHOLOGY_RU.md) for counts, sources and limitations.

## Reproduce

```sh
python -m scripts.collect --check
python -m scripts.experiment
python -m scripts.figures
python -m pytest -q
python -m jupyter notebook
```

Open Final_Project.ipynb and choose **Restart Kernel and Run All**. It verifies the included raw resources, retrains and evaluates by default, and includes saved outputs. In Colab, upload and unzip the whole ZIP, open the notebook and set the working directory to the extracted tilfix-ai directory. The first cell installs RapidFuzz if it is missing. The stage notebooks reuse the saved artifacts. To restore missing corpus files, run `python -m scripts.collect`, which checks upstream payloads against the digests in data/source_sha256.json.

## Experiment

- The four main systems share one vocabulary and candidate pool. Retrieval uses optimal string alignment up to a length-dependent radius and exact folded Kazakh-letter matches. Levenshtein ranks the same pool with alphabetical tie-breaking. Frequency uses OSA, a folding prior and training counts. Character and context models add character trigram and interpolated word n-gram scores.
- A document, article or KRCS record and translations forms a split group. Folded normalized fingerprints enforce exact cross-split deduplication before noise injection. Annotated natural examples and their translations are held out. Near duplicates across data sources remain possible.
- The 650 synthetic examples use a near-equal allocation of Kazakh, Russian and constructed mixed text. Mixing concatenates held-out clauses within the same split. Controlled corruptions cover folding, substitution, deletion, character duplication, transposition, approximate vowel harmony and substitutions into another attested word.
- The natural set contains 119 judged error positions in 38 original KRCS messages. It is a single-pass annotation of naturally occurring typos. Unmarked tokens are unjudged. Precision, overcorrection and sentence exact match are available for the synthetic evaluation.
- Oracle Top‑1/Top‑3 receive known error locations. Live Top‑K also requires the app to flag the token. Applied accuracy requires automatic replacement with the gold form. Candidate Recall measures gold presence in the shared pool. The overcorrection denominator counts all token spans on unperturbed synthetic donors.
- Rank weights and score margins are tuned on validation. The primary ranker is selected by validation Top‑1, then Top‑3, then implementation order. Ablations hold rank weights fixed and refit only the decision margin. Paired intervals use 2,000 sentence-cluster bootstrap samples.
- Runtime measures in-process analysis on a sequential stream of unique input texts with a fresh cache at the start of each dataset/model. Startup and HTTP overhead are excluded.

See [data and literature](docs/SOURCES.md), [architecture in Russian](docs/ARCHITECTURE_RU.md), and the [annotated failure analysis](docs/ERROR_ANALYSIS.md). Generated tables in results/ include category and domain breakdowns, predictions and paired differences. Data includes raw inputs, split manifests, train text, natural annotations, and the independent CSV benchmarks.

## Optional transformer experiment

Install requirements-transformer.txt and run `python -m scripts.transformer --device cuda` on a suitable machine. The script reranks the contextual model's shortlist using length-normalized masked subword log probabilities. It chooses the mixing weight on validation and writes oracle metrics for the same two test sets. The external checkpoint requires network access or a local model cache. No XLM-R scores are claimed in the submitted results.

## Scope

The spell checker covers single Cyrillic tokens. Grammar, splitting/merging words, and English correction fall outside the benchmark. Punctuation, spacing and protected spans are retained. The detector's preference for preserving attested forms and names leaves many real-word errors unresolved. Language and morphology features are heuristic. The mixed training corpus falls below the 2,000-message target. Third-party data and derived artifacts retain their respective terms.

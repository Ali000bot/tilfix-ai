# Corpus sources and related work

## Used in the experiment

| Corpus | Verified snapshot and quality | Terms and attribution |
|---|---|---|
| Kazakh–Russian Code-Switching Corpus | 619 records, pinned commit 9f4fea488bd85490c23ba33ebecc9362d901a21e. Original social-media text plus Kazakh and Russian translations. Some originals are short or noisy. A manually labeled subset is held out with translations. Training originals supply context only. | CC BY-SA 4.0. Borisov, Kozhirbayev and Malykh. [Data and license](https://github.com/madrugado/KRCS/tree/9f4fea488bd85490c23ba33ebecc9362d901a21e), [NAACL SRW 2025](https://aclanthology.org/2025.naacl-srw.7/). |
| Leipzig Kazakh Wikipedia | Official 2021 30K archive, verified by digest. Offers broad surface-form coverage with names, headings and some noise. Archive source URLs are retained in the split manifests. | Leipzig Corpora Collection. Preserve the archive attribution and treat the compilation as CC BY-NC 4.0 per the terms record. Wikimedia text has its own attribution and share-alike terms. [Kazakh catalog](https://cls.wortschatz-leipzig.de/en?corpusLanguage=kaz), [archive](https://downloads.wortschatz-leipzig.de/corpora/kaz_wikipedia_2021_30K.tar.gz), [terms record](https://sprogteknologi.dk/dataset/leipzig-corpora-collection), [Wikimedia terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use). |
| UD Kazakh KTB | r2.17 test CoNLL-U file, resplit here by document. Morphological annotations and proper names from edited Kazakh across fiction, news, Wikipedia and other sources. | CC BY-SA 4.0. Makazhanov, Washington and Tyers. [Corpus and references](https://universaldependencies.org/treebanks/kk_ktb/index.html), [release](https://github.com/UniversalDependencies/UD_Kazakh-KTB/tree/r2.17). |
| UD Russian SynTagRus | r2.17 original train files a, b and c. Edited nonfiction, news and fiction with a document ID and morphological annotations. Strong formal Russian coverage with a register mismatch for chats. | CC BY-NC-SA 4.0. IPI RAS and the UD contributors including Droganova, Lyashevskaya and Zeman. [Corpus and references](https://universaldependencies.org/treebanks/ru_syntagrus/index.html), [release](https://github.com/UniversalDependencies/UD_Russian-SynTagRus/tree/r2.17). |

The TSV adds project annotations over KRCS. Generated data contains filtered corpus text, perturbed copies, or derived labels. The noncommercial and share-alike terms on individual sources apply where relevant. The bundle is intended for noncommercial coursework and research.

## Alternatives assessed

- **KazParC.** 371,902 entries in the human-curated raw configuration. The authors state CC BY 4.0. The official download is gated. Parallel translations offer additional coverage, while a separate configuration contains machine-generated pairs. [Paper](https://arxiv.org/abs/2403.19399), [dataset card](https://huggingface.co/datasets/issai/kazparc).
- **Til-GEC-v2.** The clean config lists 1,018,673 Kazakh pairs and Apache 2.0. The files are gated and errors are described as mostly rule-generated. [Dataset card](https://huggingface.co/datasets/TilQazyna/Til-GEC-v2).
- **RUSpellRU.** SAGE lists 2,000 train and 2,008 test Russian social-media pairs with manual corrections. The redistribution terms for the individual data files were not established here. [Dataset documentation](https://sage-documentation-main.readthedocs.io/en/latest/rst/datasets/RUSpellRU.html).
- **Apertium Kazakh.** The public GPL analyzer and generator includes continuation lexicons. Its usable surface-form count depends on paradigm expansion and was not measured. [Repository and license](https://github.com/apertium/apertium-kaz), [analyzer description](https://wiki.apertium.org/wiki/Apertium-kaz).
- **Russian Hunspell.** The assessed MPL 2.0 release 1.0.8 reports 575,475 dictionary entries with rules and a separate 2.36M form list. It was excluded to control dictionary provenance. [Release documentation](https://github.com/Goudron/ru-spelling-dictionary).

## Research context

- Mussiraliyeva et al. use edit-based retrieval and Kazakh morphology in a noisy-channel spelling system. Their work motivates analyzing vocabulary coverage separately. [Development of an error correction algorithm for Kazakh language](https://bm.kaznu.kz/index.php/kaznu/en/article/view/1484).
- The KazRoBERTa study considers masked-model reranking and synthetic Kazakh rules. It explicitly identifies code-switching and informal errors as gaps. [Context-aware KazRoBERTa study](https://pmc.ncbi.nlm.nih.gov/articles/PMC13672556/).
- KRCS is a machine translation corpus. The translations may replace borrowings and rewrite punctuation, so TilFix separately annotates spelling in original messages. [Borisov et al., NAACL SRW 2025](https://aclanthology.org/2025.naacl-srw.7/).
- Russian evidence documents the importance of rare forms, morphology and real-word errors in spelling correction. [Sorokin et al., RANLP 2021](https://aclanthology.org/2021.ranlp-1.136/).
- XLM-R provides multilingual masked word representations. The paper's transfer metrics do not measure spelling accuracy for this task. [Conneau et al., ACL 2020](https://aclanthology.org/2020.acl-main.747/).

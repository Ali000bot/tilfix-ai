# Natural error analysis

The validation-selected model is **context**. Its automatic correction missed **55 of 119** annotated natural target positions. The failure counts are 5 abstention, 1 outside retrieval radius, 36 vocabulary gap, 13 detection miss. The complete audit is in results/natural_failures.csv. The KRCS record identifies the original message in data/raw/KRCS.csv. The word “kept” covers an abstention or a missed detection at that span.

| KRCS record | Observed → gold | Oracle shortlist | Applied | Diagnosis |
|---|---|---|---|---|
| krcs/1 | стойт → стоит | стоит, стоят, стой | kept | Abstention. The correct Russian verb is in the shortlist, but other local verb forms compete. |
| krcs/3 | Кадымгы → Кәдімгі | – | kept | Outside retrieval radius. The vowel ы in place of і survives the folding map and puts the known target beyond the radius. |
| krcs/3 | койсаныз → қойсаңыз | – | kept | Vocabulary gap. The conditional honorific form is absent. A stem-and-suffix generator could propose it. |
| krcs/5 | ким → кім | ним, км, кім | kept | Detection miss. A short form is attested. Nearby Kazakh tokens could justify reviewing the possible real-word error. |
| krcs/5 | айьып → айтып | айтып, алып, айып | kept | Abstention. The repair competes with neighboring Kazakh forms such as алып or айып. |
| krcs/5 | жибериниздерші → жіберіңіздерші | – | kept | Vocabulary gap. The long polite-plural imperative is missing. Folded lookup retrieves only attested forms. |
| krcs/6 | Маразилникке → Морозильникке | – | kept | Vocabulary gap. Several stem edits coincide with a Kazakh dative ending. The complete form is absent. |
| krcs/9 | халадилникке → холодильникке | – | kept | Vocabulary gap. The Russian stem is misspelled and inflected. The full gold form is outside the vocabulary. |
| krcs/10 | барабаннын → барабанның | барабаны | барабаны | Vocabulary gap. The Russian-derived stem with the Kazakh genitive is absent. Russian inflection is a competing search result. |
| krcs/10 | кірп → кіріп | кіріп, кіре, кіру | kept | Abstention. A vowel insertion is enough to recover the converb, but close stem-related forms remain. |
| krcs/12 | жусаныз → жусаңыз | жасаңыз, жусан | kept | Vocabulary gap. The second-person polite conditional is missing even though other words with similar endings are retrievable. |
| krcs/17 | Вытяжкамнын → Вытяжкамның | – | kept | Vocabulary gap. A Russian loan has possessive and genitive morphology together. Surface-form coverage is too sparse. |
| krcs/17 | тур → тұр | тұр, түр, тут | kept | Detection miss. The input is also an ordinary Russian noun. The live dictionary check preserves it. |
| krcs/17 | Жууга → Жууға | друга, круга, жауға | kept | Vocabulary gap. The declined Kazakh infinitive is absent. Russian words can be closer within the shared alphabet. |
| krcs/18 | жок → жоқ | жоқ, жол, сок | kept | Detection miss. The oracle can retrieve жоқ, while the live detector preserves the observed attested form. |
| krcs/20 | кредитиниз → кредитіңіз | – | kept | Vocabulary gap. The Russian stem takes a Kazakh possessive ending. The annotated full form is missing. |
| krcs/20 | аи → ай | ал, ли, ай | kept | Detection miss. The two-character input fails the length gate. Relaxing the gate would expose many real short words to correction. |
| krcs/20 | саиын → сайын | сайын, санын, сарын | kept | Abstention. Several short, common neighboring words compete by similar distance. |
| krcs/20 | просрочкага → просрочкаға | – | kept | Vocabulary gap. The borrowing needs a Kazakh dative that is absent from the surface dictionary. |
| krcs/20 | киргиниз → кіргіңіз | киргизии, виргиния, киргиз | kept | Vocabulary gap. The missing polite optative cannot compete with unrelated Russian near neighbors. |
| krcs/20 | бузылганын → бұзылғанын | – | kept | Vocabulary gap. The gold form combines a participial ending with possession and accusative marking. |
| krcs/20 | каламасаныз → қаламасаңыз | – | kept | Vocabulary gap. The negative conditional polite form is absent, beyond what frequency reranking can repair. |
| krcs/20 | Ен → Ең | ең, не, мен | kept | Detection miss. This short initial token falls below the live minimum length. |
| krcs/22 | умыткан → ұмытқан | убытках | убытках | Vocabulary gap. The gold participle is missing, leaving forms such as the unrelated Russian убытках. |
| krcs/22 | жоксыз → жоқсыз | жолсыз, жоқсын, жансыз | жолсыз | Vocabulary gap. A missing polite-person form is replaced by a similar Kazakh form with a different meaning. |
| krcs/23 | оранвп → оранып | орап, оралып, орава | kept | Vocabulary gap. The desired converb is absent even though candidates with nearby Kazakh stems occur. |
| krcs/23 | малынвп → малынып | малын, салынып, алынып | kept | Vocabulary gap. The full converb is missing while several same-ending forms are retrievable. |
| krcs/31 | ковта → кофта | кофта, коста, квота | kept | Abstention. The Russian noun competes with other one-edit strings near the same score. |
| krcs/31 | көмектесіңіздерш → көмектесіңіздерші | – | kept | Vocabulary gap. The final vowel is easily inserted but the long polite plural gold form is absent. |
| krcs/32 | Акшасы → Ақшасы | ағасы, анасы, арнасы | kept | Vocabulary gap. The gold possessive form is missing despite several short nearby Kazakh words. |
| krcs/32 | мактайсындар → мақтайсыңдар | – | kept | Vocabulary gap. The second-person plural verb is absent, so restoring letters through the lookup index cannot work. |
| krcs/44 | паракша → парақша | қараша, парсыша, парка | қараша | Vocabulary gap. The rule for қ is available but the gold form is missing. A near word may change meaning. |
| krcs/46 | фудбрлка → футболка | – | kept | Vocabulary gap. Several typing changes hit a Russian noun absent from the training dictionary. |
| krcs/46 | подарокка → подарокқа | подарка, подарок | kept | Vocabulary gap. A Russian stem takes Kazakh dative morphology. The learned vocabulary lacks подарокқа. |

The table discusses 34 distinct observed forms. The summary counts target positions and retains recurrence across messages. Missing candidates call for lexicon or morphology work. Missed detections call for better evidence when a valid word could be erroneous. The partial annotations cannot establish a false-positive rate over unjudged natural tokens.

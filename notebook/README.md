# notebooks

run them in order, each one reads what the one before it saved.

```
00_extraction           dblp.xml.gz          ->  data/raw/dblp_2015_2025_raw.parquet  (optional, the zip already has it)
01_preprocessing        raw parquet          ->  data/processed/tx_author.pkl + tx_author_year.pkl
02_modeling             tx_author.pkl        ->  task 4-6 (saves nothing)
03_temporal             tx_author_year.pkl   ->  part E (saves nothing)
04_additional_analysis  both pkl files       ->  extra analysis (saves nothing)
```

`datamining.ipynb` is not part of this, see the bottom.

## 00_extraction.ipynb

makes the raw parquet from the dblp xml dump. only needed if you want to re-extract.

1. downloads `dblp.xml.gz` (~1.1 gb) and `dblp.dtd` from https://dblp.org/xml/ into `data/dblp/`, skips files that are already there
2. reads the xml one record at a time with `lxml.iterparse` so the whole file never sits in ram. the dtd is loaded so entities like `&uuml;` become real characters
3. keeps only `inproceedings` from 2015-2025, with 10 columns: key, mdate, authors, title, pages, year, venue (from booktitle), doi, crossref, url
4. saves to `data/raw/dblp_2015_2025_raw.parquet`, but never overwrites an existing file, so the analysis stays on the 13-14 nov 2026 snapshot

the daily dump keeps changing, so a fresh extract gives slightly different counts.

## 01_preprocessing.ipynb (task 1-3)

**task 1, preprocessing**
- plots publication types across all of dblp: conference & workshop papers are the biggest type (3,996,214, 45.1%)
- loads the parquet: 2,004,019 records
- drops 190 records with no venue, 2,255 with no authors (front matter like "Preface"), and 615 duplicates (same title + authors + venue + year) -> 2,000,959 papers
- author names: nfkc, lowercase, trimmed. the dblp number suffix (`wei wang 0001`) is kept, that's how dblp tells people with the same name apart
- venue names: removes volume numbers and years, merges synonyms (`nips` -> `neurips`), folds workshops/tracks into the parent conference. 8,903 -> 4,478 venues
- year check: `year` vs the event year in the toc url, 99.9% match. the rest stays as is and goes in the limitations
- final stats: 2,000,959 papers, 1,819,240 unique authors, 4,478 venues, then a list of data limitations (2025 incomplete, some venues still split, etc)

**task 2, conference popularity**
- top 10 by papers: neurips (25,523), cvpr (22,776), icassp (21,606), ...
- top 10 by unique authors: neurips (57,823), cvpr (47,638), aaai (46,316), ...
- compares both rankings: aaai goes 6 -> 3, chi drops 8 -> 15, iccv is only in the author top 10
- yearly trend: biggest drop in 2020 (-8.9%, covid), biggest jump in 2023 (+13.1%), 2025 is lower because dblp doesn't have all of 2025 yet

**task 3, transactions**
- explodes papers into (author, venue, year) rows: 7,881,218 rows
- builds 2 transaction sets, items = unique venues in the transaction:
  - author-based, 1 transaction = 1 author: 1,819,240 transactions, avg 2.69 items, 58.2% have 1 item, max 339
  - author-year, 1 transaction = 1 author in 1 year: 4,086,070 transactions, avg 1.59 items, 71.0% have 1 item, max 85
- saves both to `data/processed/`

## 02_modeling.ipynb (task 4-6)

uses `tx_author.pkl` only.

- first drops venues with support < 0.1% (they can't be in any frequent itemset anyway): 4,478 -> 587 items, one-hot matrix 1,819,240 x 587
- runs apriori and fp-growth at min support 0.1%, 0.5%, 1%, 2%. apriori uses `low_memory=True` because the default mode ran out of 16 gb ram at 0.1%

**task 4, frequent itemsets**
- 1,542 / 95 / 29 / 6 itemsets for 0.1% / 0.5% / 1% / 2%
- top pair is {icml, neurips} with 18,469 authors (1.02%), then iclr-neurips, cvpr-iccv, aaai-neurips, acl-emnlp
- the patterns follow research communities: ml, cv, nlp, robotics

**task 5, association rules** (min confidence 50%)
- 1,388 / 10 / 1 / 0 rules
- the highest lift rules overall are long rules inside the cv + ml cluster. among 1 -> 1 rules: ecoc -> ofc (lift 80), asru -> interspeech (74), esec/sigsoft fse -> icse (73). small specialist conference -> main conference of the same field, and only in that direction
- support vs lift spearman is -0.20, so high support doesn't mean high lift
- igarss, hci and embc are never a consequent, 37-54% of their authors publish nowhere else

**task 6, apriori vs fp-growth**
- same itemsets and supports at every min support
- at 0.1%: apriori 20.2 s vs fp-growth 9.6 s. at >= 0.5% apriori is a bit faster because fp-growth always needs ~4 s to build the tree
- conclusion: fp-growth fits dblp better (big and sparse, the interesting patterns only show at low support)

times are from 1 run, they change a bit every run.

## 03_temporal.ipynb (part E)

uses `tx_author_year.pkl` and fp-growth only (picked in task 6).

- splits the transactions into 4 periods: 2015-2017, 2018-2020, 2021-2023, 2024-2025 (922,774 / 1,081,165 / 1,196,217 / 885,914 transactions)
- drops venues with support < 0.05% per period, then tries min support 0.05/0.1/0.2% x min confidence 30/50%. the task 4-5 setting (0.1%, 50%) gives only 0-3 rules in the first 3 periods, so it uses **0.05% and 30%**
- itemsets with size >= 2 per period: 43, 79, 160, 561. the biggest itemset grows from 3 to 5 conferences
- rules per period: 4, 14, 52, 674
- across periods: 682 unique rules, 624 of them only appear in 2024-2025. only `ecoc -> ofc` and `uist -> chi` are in all 4 periods
- rules that mix nlp and ml: 0, 0, 4, 249
- conference support: neurips 0.53% -> 4.97%, iclr ~18x, while embc and igarss go down
- takeaway: research shifts to ai, ml/cv/nlp authors overlap more (nlp + ml mostly in 2024-2025, likely the llm era), non-ai communities keep the same patterns but get smaller

## 04_additional_analysis.ipynb (extra)

uses both pkl files and the same 587 conferences as 02 (support >= 0.1%). every random step uses seed 42. needs `networkx`.

**1. negative association rules** (author-based)
- `C = X.T @ X` gives the shared authors of every conference pair, then expected = n_x * n_y / N and lift = observed / expected
- confidence(X -> not Y) is useless here: median 0.996, because even the biggest conference (neurips) only has 3.18% support
- expected >= 50, lift <= 0.2, one-sided hypergeometric test with bonferroni (alpha 0.01): 116 significant pairs
- almost all are top global venues (neurips, aaai, cvpr, icml) vs regional-looking ones (icccnt, siu, mipro, clei, sbsi). icccnt alone is in 38 of them
- among the 25 biggest conferences only 4 of 300 pairs have lift < 1, all with chi

**2. prefixspan** (author-year)
- written from scratch with pseudo-projection and precomputed suffix unions. 1 sequence = 1 author active in >= 2 years (773,232), `<a, b>` = b in a later year than a
- min support 0.1%, max length 4: 6,951 patterns in ~20 s, same patterns and supports as brute force on 3,000 random sequences
- strongest pattern is going back to the same conference (neurips -> neurips 2.46%), then moves inside ml and cv. sequential rules repeat task 5 (colt -> neurips 61%, ecoc -> ofc 57%)
- direction ratio sup(<a,b>) / sup(<b,a>) mostly points to iclr, icml, neurips, acl. retention sup(<a,a>) / sup(<a>) is highest for igarss (56%)
- two biases: iccv/eccv are biennial (low retention, direction follows the calendar) and fast-growing conferences like iclr (275 -> 15,696 authors) pull every ratio toward them

**3. stability of the 1,388 task 5 rules**
- poisson bootstrap B = 200 as one matrix product `W @ M`: 85.3% of rules pass the thresholds in >= 95% of samples, lift ci is ~4.6% wide. every unstable rule sits near a threshold
- top 10 lift is the same 10 rules, each one in the top 10 in 69-98% of samples
- split-half x5: jaccard 0.80-0.91, lift correlation 0.999
- hypergeometric + bonferroni: all 1,388 significant, which is guaranteed with N this big (every rule has lift >= 15.7)
- threshold grid 0.08-0.12% x 45/50/55%: support -10% / +10% gives 1,831 / 1,067 rules, jaccard 0.758 / 0.769

**4. conference graph** (networkx)
- knn graph, k = 10 by cosine, >= 100 shared authors and lift > 1: 587 nodes, 4,070 edges
- louvain seed 42: 21 communities, Q = 0.719. 13 are real fields (ml/nlp/dm, cv + signal/speech, computational intelligence, telecom, robotics + control, hci + education, distributed + hpc, eda, biomedical, se, information systems, security, theory), the other 8 are 6 isolated nodes and 2 tiny groups
- 20 seeds: Q 0.707-0.724 but ari vs seed 42 only 0.58-0.81. specialist communities stay together, the ai core moves around
- icassp, aaai, cvpr have the highest betweenness. big ai venues also have high participation coefficients
- 110 of 116 negative pairs cross communities (but so do 90.6% of all pairs). prefixspan on community sequences shows most flows go into ml/nlp/dm, same story as 03
- lift between communities over time: same periods and author-year unit as 03, communities kept fixed. author-years in >= 2 communities go from 8.99% to 13.76%, and 53 of 68 pairs with enough data go up. ml/nlp/dm - cv goes 0.75 -> 1.25 (above 1 since 2021), the biggest jumps are cv - se, ml/nlp/dm - eda, ci - biomedical. ml/nlp/dm - theory and ml/nlp/dm - hci go down as ml/nlp/dm grows (10.06% -> 22.88% support)

**5. summary**: findings, limitations, references (pei 2001, wu 2004, han 2011, blondel 2008, guimerà 2005)

## datamining.ipynb

the original colab notebook, task 1-3 only. paths point to google drive and the pkl saving is commented out, so it doesn't run locally and nothing reads from it. 01 was split out of it, it's only kept for history.

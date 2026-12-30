# Data guide

## Numerical case ledgers

| File | Unit | Rows |
|---|---|---:|
| data/cycles.csv.gz | Controlled cycle | 28,000 |
| data/matcher.csv.gz | Matcher component, input scope and singleton policy | 4,660 |
| data/rates.csv | Domain, system, scope and policy | 52 |
| data/models.csv | Holdout model within each comparison | 424 |

The controlled ledger contains 3,000 random cycles per domain and a separate 2,000 training and 2,000 test cycles per domain. Within each domain, local participant labels identify recurring participants and their order in the cycle. They also allow readers to check that the training and test participants are disjoint.

| Field or label | Meaning |
|---|---|
| pop, domain | Benchmark domain (Products, Companies, Music or Papers) |
| stream | Sampling stream: random, train or test |
| k, id, cycle | Number of moved records, local cycle index and ordered participant labels |
| P1 | Released groups from the human-designed MaDI-Bench PyDI pipeline |
| G65, G85 | Greedy matching with fixed score cutoffs of 0.65 and 0.85 |
| R, P, F | Reference assignment, projection onto known-membership records, and groups with their outside attachments |
| RP, RF | Comparisons of R with P and F, respectively |
| emit | 0 omits singleton rows, 1 emits them |
| component, block, fold | Local union-component key, participant-block key and held-out fold |
| changed, outside | Indicator of changed retained membership and count of outside records attached to the groups |
| TP, FP, FN | True positive, false positive and false negative record pairs |
| split, merge | Counts of reference groups split and observed groups merging reference groups |

A fold holds complete participant blocks together.

## Counts and prediction

| Field | Meaning |
|---|---|
| D or DCI | Changed target positions |
| before, after | Correct graded cells before and after the intervention (in the witness cell table, 0 and 1 denote incorrect and correct) |
| C | Changed positions with reference grades |
| L | Previously correct positions that become wrong |
| G | Previously wrong positions that become correct |
| K, W | Changed graded positions that stay correct and stay incorrect, respectively |
| N | Eligible positions in the fixed scoring mask |
| net | Signed loss of correct cells, L minus G |
| S, Sun | Added row copies in the output multiset |
| SunDel | Deleted row copies in the output multiset |
| A, anchored | Changed aligned rows |
| lost, gained | Aligned output rows lost or gained |
| rowLoss | Correct graded cells lost because their output row disappears |
| D0, C0 | Number of cases with zero changed targets or zero changed graded targets |
| MAE | Mean absolute prediction error in correct-cell counts |

The net loss per changed cell is the sum of L minus the sum of G, divided by the sum of D. Using C in the denominator gives the rate per changed graded cell. Empty denominators are recorded as missing. Rates divide totals across sampled cases. The mean of individual ratios is reported separately where applicable.

Predictors are fitted within each specified split or component fold. Training outcomes calibrate the rate model and linear fits. The simple mean and cycle-size models serve as additional reference points. Structural counts and output exposure are compared on the same held-out cases.

## Supplementary tables

The strata table reports the original and reconstructed differences between high- and low-DCI cycles in percentage points (archive_pp and rerun_pp). The extrema table gives the selected cycles. The verifier checks the selected extrema against the reported gaps and matching scores. Source replay generates the screened assignments.

The attribute and rule tables partition controlled-case counts by field and resolver, including rules with zero changes. The alternative and paired tables compare source and policy choices against their respective baselines. In these tables, main refers to the principal source composition and triple refers to the three-source Music comparison. The notebook panel uses reconstructed input representations for Products and Companies, and the export panel uses normalized exported inputs. The prediction and increment tables report held-out error and conditional uncertainty. The availability table records the additional comparator based on deleted copies and missing or newly available aligned rows.

The similarity table summarizes the sampled cycles by size and sampling stream. The census table covers all feasible Products five-cycles and compares mean counts for those cycles, rewiring the same participants, and unrestricted cycles. The participant component is the same-participant mean minus the unrestricted mean. The wiring component is the feasible mean minus the same-participant mean. The selection-by-attribute table gives the corresponding net loss differences for individual fields. These are aggregate results. Source replay regenerates the feasible assignments and the underlying counts.

The Companies witness uses five local participant labels and three local cell positions. The cell table records correctness transitions at matching positions in both assignments.

The numerical ledgers reproduce the accounting and prediction stage. The source replay scripts start earlier, from the pinned upstream inputs, reconstruct the matchings and compare regenerated output checksums. The two stages answer different reproducibility questions.

## Source replay

The published numeric ledgers refer to the fixed evaluation cases. The source scripts regenerate groups from the pinned normalized source files locally. The source replay guide explains how to compare fresh results with the reference fingerprints.

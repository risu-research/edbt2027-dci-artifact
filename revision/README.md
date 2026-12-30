# Unequal Downstream Consequences of Entity-Matching Errors in Data Fusion

Matching outputs with identical evaluation scores can produce fused tables with different accuracy. This artifact contains the experimental records, verification tools, and source replay scripts for studying these differences across four MaDI-Bench domains.

## Inspect the results

The supplementary tables can be read directly. Start with the result of interest:

| Research result | File or check |
|---|---|
| Controlled populations and selected low- and high-DCI cycles (Tables 1–2) | [`controlled.csv`](tables/controlled.csv), [`strata.csv`](tables/strata.csv), [`extremes.csv`](tables/extremes.csv) |
| Identical changed positions with opposite accuracy effects (§4.1) | [`companies_witness.csv`](tables/companies_witness.csv), [`companies_witness_cells.csv`](tables/companies_witness_cells.csv) |
| Within-size rank correlations (Table 3) | [`strata.csv`](tables/strata.csv) |
| Similar-record cycles and participant selection (§4.3) | [`similarity.csv`](tables/similarity.csv), [`census.csv`](tables/census.csv), [`selection_by_attribute.csv`](tables/selection_by_attribute.csv) |
| Observed matcher errors and prediction (Table 4) | [`native.csv`](tables/native.csv), [`models.csv`](data/models.csv) |
| Accuracy and net loss per changed cell (Table 5) | [`controlled.csv`](tables/controlled.csv), [`rates.csv`](data/rates.csv) |
| Differences across fields and fusion rules (§5.1) | [`attr_total.csv`](tables/attr_total.csv), [`rule_totals.csv`](tables/rule_totals.csv) |
| Held-out cycle prediction (Table 6) | [`prediction.csv`](tables/prediction.csv), [`increment.csv`](tables/increment.csv) |
| Source and policy comparisons (Table 7) | [`alternatives.csv`](tables/alternatives.csv), [`paired.csv`](tables/paired.csv) |
| Singleton handling and row availability (§5.2) | [`availability.csv`](tables/availability.csv), `check_contract.py` |

The [data guide](DATA_GUIDE.md) defines the counts, prediction targets and units of each numerical ledger. The Companies example records correctness transitions at three identical cell positions under two assignments.

## Verify the numerical results

With Python 3.12, install the two dependencies and run:

```sh
python -m pip install -r requirements.txt
python -B verify.py
python -B check_contract.py
```

The first script checks file integrity, reconstructs 52 rate summaries and 424 predictor results, verifies the principal comparisons in Tables 2, 4, 5 and 6, reconciles rule and attribute totals, checks the similar-record experiment summaries, and checks the Companies counterexample. Its screen check compares the recorded selected candidates. The second script reports the predictor comparisons under both singleton policies. These checks use the packaged numerical ledgers and require only the two Python dependencies.

In the singleton analysis, RP uses records with known membership and RF includes outside attachments. `emit=0` omits output rows for singleton groups, which contain one source record. `emit=1` includes those rows. The two-count model uses added row copies and aligned changes. The availability model also includes deleted copies and lost or gained aligned rows. With fixed assignments, DCI has lower held-out error than Sun's count in 11 of 11 projected comparisons under suppression and 5 of 11 under emission.

## Replay the experiments

The [source replay guide](source_replay/README.md) describes how to obtain the pinned MaDI-Bench and PyDI inputs, prepare the environment and regenerate matcher assignments, run fusion and rerun the controlled cyclic reassignments. The upstream source tables stay in a local work directory.

The controlled source check verifies the intervention protocols and generated result files. It uses exact byte fingerprints for discrete outputs and canonical numeric fingerprints for seven floating-point summaries.

After the matcher run, fit the prediction models to the newly generated component ledger. Use a new comparison directory for each run. For example, from the package root:

```sh
python -B compare.py /path/to/new-work/results/components.csv.gz /path/to/fresh-comparison
python -B check_contract.py /path/to/fresh-comparison
```

The packaged ledgers hold the reported fixed-assignment counts. The source replay guide describes when regenerated assignments can also be checked against the exact fixed output fingerprints. The alternative least-squares calculation uses the same training standardization and singular-value cutoff as the numerical verifier. Review any fresh-run differences before interpreting the comparison. Keep locally generated source identifiers in the work directory.

## Upstream inputs

The package contains our experiment code and numerical results. Obtain MaDI-Bench and PyDI from the pinned upstream repositories. The source records and encoded source group memberships stay outside this release. The repository license covers our verification code and documentation. MaDI-Bench and PyDI have their own terms.

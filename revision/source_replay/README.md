# Source replay

The source replay uses MaDI-Bench at revision `6b2b43d8116b2dd36fc9a83c249d295941af069e` and PyDI at revision `cd51e25e5e7f0493c45f678d0d0ef6e123d9133a`. Download the two archives at the URLs in [upstream/archives.csv](upstream/archives.csv) using the filenames shown there. MaDI-Bench is approximately 2 GB. Staging verifies archive hashes, commit comments, 160 member receipts and the additional DBpedia input used for the Companies field reconstruction. The upstream data and engine stay in a local work directory.

## Environment and commands

Use Python 3.12 in a separate environment. The minimal reference dependencies are listed in `requirements.txt`. The NumPy 2.1.3 environment in `requirements-numpy21.txt` follows the upstream NumPy constraint.

From the artifact root, with an archive directory containing both original ZIPs and a new work directory:

```sh
python -m pip install -r source_replay/requirements.txt
bash source_replay/run_matchers.sh /path/to/upstream-archives /path/to/new-work
bash source_replay/run_controlled.sh /path/to/upstream-archives /path/to/new-work
```

The matcher script first stages the pinned inputs, reconstructs the reference groups and regenerates candidate edges, groups and folds before running fusion. The controlled script uses that staged directory to regenerate the cycle protocols and scores. The [main README](../README.md) gives commands for fitting prediction models to the new component ledger.

## Comparing new and reported assignments

The numerical verifier at the artifact root checks the reported fixed-assignment comparisons from their count ledgers. Source replay regenerates the matchings from the pinned inputs. P1 memberships come from released fusion provenance. G65 and G85 use the same candidate construction at two thresholds. The original greedy postprocessor orders candidates by score, and ties can receive different orders across computing environments. The source runner reports differences from the reference fingerprints, checking the input and participant-block fingerprints strictly.

The source scripts reconstruct groups locally from the upstream archives. If all regenerated assignments match the reference fingerprints, the following command checks the corresponding fusion outputs byte for byte:

```sh
python -B source_replay/check_outputs.py /path/to/new-work frozen
```

Readers can verify the reported numerical comparisons without downloading the source archives.

## Validation

A Linux x86-64 replay of the member-verified inputs reproduced all five fixed-assignment fusion files byte for byte, covering 15 configurations. Regenerating the matcher on that host also reproduced the direction of all 11 estimable projected DCI-versus-Sun comparisons under singleton suppression. The controlled path regenerated 139,320 scored rows, 126,112 directed edge rows, 67 result files and 35 generated protocol files on the Linux host. Sixty result files and all 35 protocol files match the reference bytes. Seven floating-point tables agree within 1e-10. The portable checker uses canonical fingerprints at seven or eight decimal places for those seven tables, with exact row order and literal fields outside the designated numeric columns. The numerical checks at the artifact root independently reproduce the reported case-level comparisons.

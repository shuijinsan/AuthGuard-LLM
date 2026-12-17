# Evaluation and reproduction

Paths are relative to the repository root. Setup and core verification commands are in the [README](../README.md).

## Detection results

| Dataset and unit | Baseline | Invariant |
| --- | --- | --- |
| 9 positive authentication/authorization labels across 6 DjanGoat files, mechanism detected | 7/9 | 9/9 |
| Same labels, strict source localization | 4/9 | 8/9 |
| 4 designated negative targets | 3 TN, 1 FP | 3 TN, 1 FP |
| 7 targets across 5 general web files | 2 TP, 2 FN, 3 TN, 0 FP | 3 TP, 1 FN, 3 TN, 0 FP |

For the authentication/authorization set, Baseline precision, recall, and F1 are 87.5%, 77.8%, and 82.4%. Invariant precision, recall, and F1 are 90.0%, 100.0%, and 94.7%. Both modes have 75.0% specificity; the shared false positive is the designated PyGoat negative target.

Detailed labels and outputs are stored in:

- `practice_rebuild/results/external_djangoat/finding_level_review_scored.csv`
- `practice_rebuild/results/external_negative/external_detection_results.csv`
- `practice_rebuild/results/external_repairs/final_repair_validation.csv`

## Patch validation

The mobile API case improves from 1/5 passing assertions to 5/5 for both generated candidates. Early payment-deletion candidates improve from 1/4 to 3/4. The later payment candidate is checked with Django 5.2.19 sessions and SQLite: three unauthorized requests preserve the record, while the owner request deletes it. The challenge-lifetime case improves from 3/5 to 5/5 assertions.

## Reproduction commands

```powershell
& $py -B supplement/check_page.py
& $py -B supplement/check_security.py
& $py -B supplement/summarize_times.py
& $py -B supplement/check_django.py supplement/pay_candidate.py
& $py -B supplement/check_helpers.py
```

These checks cover page controls, concurrent challenge consumption, archived model timings, payment authorization, and generated web helpers. Raw records are under `evidence/`, `practice_rebuild/results/`, and `supplement/`.

`supplement/comparison/` contains the Bandit comparison, 15 paired timing observations, target-level review decisions, and payment-candidate retest output. `supplement/summarize_times.py` recomputes timing summaries from the archived JSONL records.

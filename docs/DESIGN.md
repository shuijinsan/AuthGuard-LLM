# Architecture

## Interfaces

| Interface | Input | Processing and output |
| --- | --- | --- |
| Upload review | UTF-8 Python source | Flask validates size, encoding, and syntax; AST extraction records functions, routes, calls, and line numbers; the model returns a structured finding. |
| CLI repair | Source code and a confirmed issue | The repair pipeline writes an isolated candidate, checks syntax, and runs case-specific behavioral assertions. |
| Payment review | Payment-deletion case | The page requires CSRF validation and verifies the reviewed candidate's SHA-256 digest before behavioral testing. |

`practice_rebuild/web_app.py` implements the general interface. `practice_rebuild/payment_review.py` implements the constrained payment workflow.

## Detection and validation

`feature_extractor.py` provides source locations, `profile_loader.py` loads scenario definitions, and `llm_detector.py` builds model requests and validates structured responses. Baseline and Invariant modes inspect the same source; Invariant mode adds explicit security properties for the selected scenario.

`repair.py` generates candidates. Syntax checks establish parseability; behavioral assertions cover identity, object state, time boundaries, and permitted operations. Payment candidates also run against Django sessions and an SQLite database.

## Trust boundaries

Uploads are parsed locally. Source and extracted features leave the machine only when online analysis is requested. Candidate execution uses isolated working directories, removes model credentials from the child environment, and enforces timeouts. Tests still run with the permissions of the local account, so generated code must be reviewed before execution.

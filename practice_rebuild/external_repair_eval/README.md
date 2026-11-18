# DjanGoat external repair function tests

The two fixtures come from the user's pinned Real-Vuln-Benchmark DjanGoat sources. `test_repair.py` uses Python standard-library `unittest` and mocked Django dependencies; no Django installation or server is required.

**Scope:** these are isolated behavioral regression tests, not end-to-end Django tests or proof of complete security. The mobile security policy chosen for the experiment requires staff permission to enumerate all User records, and returns HTTP 400 for an unsupported model expression. The payment policy requires an authenticated current user who matches the URL user_id and owns the payment record. These security policies are *experimental assumptions*, not verified business requirements of DjanGoat.

The `user_is_authenticated` decorator is mocked as a no-op to require the candidate to demonstrate authentication protection within the module/function; genuine fixes that rely on the actual decorator alone may fail the sandbox test even if secure in production. This limitation must be reported.

Run from project root after extracting into `practice_rebuild/external_repair_eval`:

```powershell
.\.venv\Scripts\python.exe practice_rebuild\external_repair_eval\test_repair.py --case mobile --candidate practice_rebuild\external_repair_eval\fixtures\mobile_original.py
.\.venv\Scripts\python.exe practice_rebuild\external_repair_eval\test_repair.py --case pay --candidate practice_rebuild\external_repair_eval\fixtures\pay_original.py
```

A nonzero exit code on originals is **expected** and establishes that the security assertions can detect the original defects. For generated repair candidates, pass their full path to `--candidate`. Capture stdout/stderr and status for formal experiment records. No API Key is needed to run tests; `repair.py` can be used independently to generate candidates.

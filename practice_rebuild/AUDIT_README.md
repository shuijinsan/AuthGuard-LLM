# AuthGuard-LLM audit patch

This patch retains all historical vulnerable/fixed samples and result records.

Changes:
- `llm_detector.py`: removed duplicate legacy command-line entry; existing detection behavior otherwise unchanged.
- `secure_reference.py`: **new** all-three-invariant HMAC Flask reference (expiry, one-time nonce consumption, HMAC, user binding) with a lock for single-process atomicity.
- `test_secure_reference.py`: **new** eight independent tests, including expiry.
- `requirements.txt`: minimal dependencies.

Use within the existing `practice_rebuild` folder after making a backup.

Run:
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s practice_rebuild -p 'test_secure_reference.py' -v
.\.venv\Scripts\python.exe practice_rebuild\llm_detector.py --help
```

No model API calls are needed for these checks. Do not rewrite previous results or relabel old `*_v1_fixed.py` as globally safe. The local reference is not a production authentication system (demo secrets, in-memory state, single-process locking).

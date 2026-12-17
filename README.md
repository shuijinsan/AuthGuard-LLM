# AuthGuard-LLM

AuthGuard-LLM reviews Python web code for authentication, authorization, injection, and unsafe output flows. It combines AST-derived source locations with scenario-specific security invariants, then validates generated fixes with executable checks.

## Features

- Flask interface for uploading and reviewing Python source files
- Baseline and invariant-guided LLM analysis modes
- Structured findings with severity, location, rationale, and remediation
- Patch generation with syntax checks and behavioral validation
- Reproducible evaluation data for DjanGoat and additional web-security cases

## Quick start

Python 3.12 is recommended.

```powershell
py -3.12 -m venv .venv
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pip install -r requirements.txt
& $py .\practice_rebuild\web_app.py
```

Open `http://127.0.0.1:5001`. Online analysis and patch generation read `DEEPSEEK_API_KEY` from the current environment and send the selected source code to the configured model service.

## Verification

```powershell
& $py -B run_acceptance.py
& $py -B test_reference_fixes.py
& $py -B test_web_failures.py
```

The acceptance suite covers authentication flows, upload validation, candidate lifetime boundaries, reference fixes, and model-service failure handling. Additional reproducibility checks are documented in [Experiments](docs/EXPERIMENTS.md).

## Documentation

- [Architecture and trust boundaries](docs/DESIGN.md)
- [Evaluation results and reproduction](docs/EXPERIMENTS.md)
- [Dataset provenance](docs/SOURCES.md)

## License

MIT

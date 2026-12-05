# Contributing

Thank you for taking the time to improve this teaching repository.

## What this project is

A local, educational set of TradingView-style alert templates, a localhost-only Python receiver, and a source-only MetaTrader 5 expert advisor. It must stay disconnected from SynxBridge production systems.

## Before you start

- Do not commit secrets, tokens, private webhook URLs, broker logins, phone numbers, or personal email addresses.
- Do not add a public tunnel, an open bind to `0.0.0.0`, or any default that reaches a host other than loopback.
- Do not present `reverse_buy` / `reverse_sell` as official SynxBridge production actions.
- Keep claims honest. This expert advisor is not compiled in this repository unless a maintainer can actually compile it and says so.

## Development setup

You need Python 3.10 or later.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python3 tools/validate_templates.py
pytest -q
ruff check tools tests
ruff format tools tests
```

If you change `examples/curl_tests.sh`, also run [ShellCheck](https://www.shellcheck.net/):

```bash
shellcheck examples/curl_tests.sh
```

A GitHub Actions workflow (`.github/workflows/ci.yml`) is prepared to run the same checks once it is published.

## Pull requests

1. Open an issue first if the change is large or changes the JSON shape.
2. Keep the JSON Schema, the seven bundled templates, the receiver, and the expert advisor in agreement.
3. Add or update tests for Python behaviour you change.
4. Update `README.md` in English and in the Traditional Chinese section when behaviour or field names change.
5. Add a short note to `CHANGELOG.md`.
6. Use the pull request template and wait for CI to pass.

## Expert advisor changes

Please review lot normalisation, symbol checks, magic number handling, stop-level checks, filling mode, and the localhost-only WebRequest guard. Leave `InpDryRun` defaulting to `true`. Do not add a compiled `.ex5` unless you have compiled it yourself and the notes in `ea/COMPILE_NOTES.md` are updated honestly.

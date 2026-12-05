# Changelog

All notable changes to this project are documented in this file.

## [0.2.0] - 2026-12-06

### Added

- JSON Schema for alert messages (`schema/alert.schema.json`) and `tools/validate_templates.py`.
- Unit and HTTP tests for the local receiver (parsing, shared-secret checks, bad JSON, unknown actions, body-size limits, bind-address policy, and the seven bundled templates).
- A GitHub Actions workflow (Ruff, pytest, schema validation, and ShellCheck) is prepared; publishing it requires a login that can update workflow files.
- CONTRIBUTING, SECURITY, CHANGELOG, issue and pull-request templates, and a code of conduct.
- README quick start, architecture diagram, template reference, safety notes, and an educational / not-financial-advice disclaimer, in English and Traditional Chinese.

### Changed

- The local receiver now rejects unknown actions, invalid `Content-Length` values, and non-loopback bind addresses more clearly. Optional shared-secret comparison uses a constant-time check. Secrets are not written to logs. An empty `/latest` response is HTTP 204 with no body. `LOCAL_WEBHOOK_SECRET` is supported.
- The expert advisor now selects an allowed filling mode, checks broker stop and freeze levels, and checks that trading is allowed, while remaining source-only and uncompiled in this repository.

## [0.1.0] - 2026-12-06

Initial public release: seven alert templates, a localhost-only Python receiver, and a source-only MetaTrader 5 teaching expert. This version was not separately tagged.

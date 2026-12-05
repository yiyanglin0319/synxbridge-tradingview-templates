## What changed

<!-- Short summary. -->

## Checks

- [ ] I have not committed secrets, tokens, private URLs, or broker logins.
- [ ] `python3 tools/validate_templates.py` and `pytest -q` pass locally (for Python or template changes).
- [ ] The English and Traditional Chinese README sections are still consistent, if behaviour changed.
- [ ] `CHANGELOG.md` is updated, if this is a user-facing change.
- [ ] Expert advisor changes were reviewed for symbol checks, lot normalisation, magic number, stop levels, and the localhost-only WebRequest guard.

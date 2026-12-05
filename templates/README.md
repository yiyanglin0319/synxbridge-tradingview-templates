# Field notes

These templates use the public field names from the SynxBridge user guide
example: `secret`, `symbol`, `action`, `lots`, `sl`, `tp`. An optional
`account` field may be added if you want the local EA to compare it with
the terminal login.

They are validated by `schema/alert.schema.json`:

```bash
python3 tools/validate_templates.py
```

Placeholders only:

- `YOUR_LOCAL_SECRET` — replace with a password you invent for local testing.
  Never paste a production webhook secret into these files.
- `{{ticker}}` — TradingView placeholder. The demo EA strips an exchange
  prefix such as `FX:` if present.
- `lots`, `sl`, `tp` — examples only (0.1 lot, 300 / 500 points).

`reverse_buy` and `reverse_sell` are teaching extensions in this repository.
They are not listed in the official public guide's action list.

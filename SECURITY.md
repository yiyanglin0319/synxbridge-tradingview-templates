# Security policy

## What this software is intended to do

This is a local teaching demo. The Python receiver is designed to listen only on loopback (`127.0.0.1`, `localhost`, or `::1`) and not to forward requests. The expert advisor is designed to trade only on the terminal it is attached to, and only after you compile it yourself.

## Please do not

- Bind the receiver to a public interface.
- Point the expert advisor or the receiver at a production SynxBridge URL, or at any third-party trading endpoint that you do not control.
- Commit secrets, tokens, private webhook URLs, broker logins, or personal contact details.

## Reporting a vulnerability

Please use [GitHub Security Advisories](https://github.com/yiyanglin0319/synxbridge-tradingview-templates/security/advisories/new) so the report can stay private until a fix is ready.

If the advisory form is not available, open a GitHub issue and say that you would like to report a security problem, without including secrets or exploit details in the public text. A maintainer can then follow up.

Do not attach production keys, account logins, or personal contact details to a public issue.

## Local defaults that are intentional

- POST bodies larger than 16,384 bytes are rejected.
- Unknown `action` values are rejected.
- An optional shared secret (`--expected-secret` or `LOCAL_WEBHOOK_SECRET`) is compared without writing that secret to the log.
- The expert advisor rejects the placeholder `YOUR_LOCAL_SECRET` and requires a password you choose, at least 8 characters long.

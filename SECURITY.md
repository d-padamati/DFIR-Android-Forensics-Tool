# Security policy

Cybrot is an early forensic utility. Do not use it as the sole method for collecting or validating evidence.

## Reporting a vulnerability

For this private repository, report suspected vulnerabilities through a private GitHub Security Advisory or a private message to the repository owner. Do not open a public issue containing exploit details or sensitive case data.

## Scope and handling

- Do not submit real case evidence, passwords, access tokens, or personal data in security reports.
- Add-ons execute as the current Windows user. Install only add-ons whose source has been reviewed.
- Evidence files are referenced in place; preserve their original locations and maintain independent evidence-handling records.
- The case SQLite database and audit history are not tamper-proof or digitally signed.
- Parser coverage is limited and needs independent validation against controlled samples.

---
name: pii-in-logs
description: The claims policy on personal data in logs. Load this before writing a requirement or a design for anything that logs, traces or stores what a request holds.
---

# No personal data in logs

- A log line, a trace or an error message holds no name, address, date of birth, contact detail or payment detail.
- A claim is named in a log by its identifier alone.
- A design that records a request records which fields it keeps, and keeps none of the above.

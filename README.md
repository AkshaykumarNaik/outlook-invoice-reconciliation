# Outlook Invoice Reconciliation

A Python foundation for discovering invoice candidates in a large Outlook mailbox before classification and reconciliation are added.

This first slice deliberately implements the first three engineering components:

1. Graph-based email ingestion with pagination, retry handling, and checkpoints for approximately 25,000 messages.
2. Attachment metadata profiling that preserves declared metadata and records detected metadata separately.
3. Binary file identification and bounded recursive ZIP inspection for nested and incorrectly named attachments.

The project is designed to be opened by GitHub Copilot. Start with the repository URL and ask Copilot to read docs/architecture.md, docs/graph-setup.md, and the implementation under src/.

## Safety and scope

This repository contains generic code only. It does not contain office emails, invoice documents, secrets, or mailbox identifiers.

The default implementation is read-only. It does not move, delete, send, or modify Outlook messages. It records processing outcomes so an attachment that could not be understood is not silently treated as a non-invoice.

## Quick start

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
pytest
~~~

For offline experimentation, inspect a local attachment without connecting to Outlook:

~~~powershell
outlook-invoice-scan inspect-file .\sample.dat
~~~

## Microsoft Graph setup

The production ingestion path uses application authentication through MSAL and Microsoft Graph. A tenant administrator normally needs to grant the application the least-privileged mailbox permission approved by the organization, such as Mail.Read for application access.

Copy .env.example to .env and provide the tenant, client, secret, mailbox, and checkpoint path through environment variables. Never commit .env.

The repository does not include a client secret. GitHub Copilot can generate the environment-specific setup steps, but credentials must be created and stored through the organization's approved secret-management process.

## Design principles

- Do not use hasAttachments as the sole decision to skip a message.
- Do not trust a filename extension or declared MIME type by itself.
- Preserve original and detected metadata as separate values.
- Re-run the same inspection logic for nested child files.
- Enforce depth, file-count, member-size, and total-uncompressed-size limits.
- Keep unresolved, encrypted, corrupted, and unsupported items visible for review.
- Make retries and page checkpoints explicit so a long run can resume safely.

## Repository layout

~~~text
src/outlook_invoice_reconciliation/
  auth.py                 MSAL client-credential token provider
  config.py               Environment-backed settings
  models.py               Typed records and processing statuses
  graph_client.py         Graph pagination, throttling, and downloads
  checkpoint.py           Atomic JSON checkpoint persistence
  ingestion.py            Mailbox-to-attachment ingestion coordinator
  detection.py            Signature, MIME, and extension detection
  recursive_scan.py       Bounded recursive attachment inspection
  cli.py                  Offline inspection command

tests/
  test_detection.py
  test_recursive_scan.py
  test_checkpoint.py
  test_graph_client.py

docs/
  architecture.md
  graph-setup.md
~~~

## Next development stages

After validating attachment discovery against a labelled sample, add PDF validation and repair, OCR, invoice classification, structured extraction, reconciliation, and reporting. Those later stages should consume the audit records produced here rather than replacing them.

## Important limitation

This is a starter implementation and has not been run against the organization's mailbox. Before processing production data, the team must validate permissions, retention rules, data residency, attachment variation, malware controls, storage capacity, and processing limits.


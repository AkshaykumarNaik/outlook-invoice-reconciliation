# Microsoft Graph setup

This document is a deployment checklist, not a request to place credentials in the repository.

## Application identity

1. Register an application in the organization's Microsoft Entra tenant.
2. Add the least-privileged Microsoft Graph application permission approved by the security team. Mail.Read is commonly required for read-only application access.
3. Grant administrator consent according to the tenant's change process.
4. Restrict mailbox access with an application access policy or the current tenant-approved equivalent where available.
5. Store the client secret or certificate in the approved secret manager.

## Environment variables

Set the values in the execution environment or an ignored .env file:

~~~text
GRAPH_TENANT_ID
GRAPH_CLIENT_ID
GRAPH_CLIENT_SECRET
GRAPH_MAILBOX
GRAPH_FOLDER_ID
GRAPH_MAX_MESSAGES
GRAPH_PAGE_SIZE
GRAPH_MAX_RETRIES
GRAPH_TIMEOUT_SECONDS
CHECKPOINT_PATH
~~~

The code uses the client-credential flow and the Microsoft Graph .default scope. Tokens are obtained at runtime and are never written to the checkpoint.

## Production readiness checks

- Confirm the mailbox and folder scope with the business owner.
- Confirm retention, privacy, encryption, malware-scanning, and data-residency requirements.
- Run the offline detector and scanner against a labelled, sanitized sample.
- Measure API throttling and storage requirements before increasing concurrency.
- Verify that a replayed checkpoint does not create duplicate business records.
- Keep original attachments in controlled storage if later PDF repair or OCR is required.


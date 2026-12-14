# Initial architecture

## Scope

The first release covers discovery and auditability. It does not decide whether a document is an invoice and does not reconcile against an ERP system.

~~~text
Microsoft Graph
    |
    v
MailboxIngestor
    |  page checkpoint + retry
    v
EmailEnvelope + AttachmentSource
    |
    v
AttachmentInspector
    |  extension + declared MIME + binary signatures + SHA-256
    v
RecursiveAttachmentScanner
    |  bounded ZIP traversal
    v
ScannedAttachment records
    |
    +--> later PDF validation and OCR
    +--> later invoice classification
    +--> later reconciliation and reporting
~~~

## Why every message is enumerated

The hasAttachments field is treated as a hint, not an authoritative filter. The ingestion coordinator requests attachments for every message it enumerates within the configured folder. This keeps inline-attachment and metadata edge cases visible for profiling.

## Why metadata is duplicated

The original filename, declared MIME type, and declared size describe what the sender or mailbox reported. The detected type, binary signature, and hash describe what was actually downloaded. Keeping both allows the team to quantify incorrect extensions and MIME mismatches.

## Why recursive scanning is bounded

Archives can be deeply nested, oversized, encrypted, or malicious. The scanner limits nesting depth, member count, member size, total uncompressed bytes, and unsafe paths. A limit or parser failure produces an explicit status for review instead of silently discarding the item.

## Checkpoint semantics

Checkpoints advance after a complete Graph message page has been processed. If a process stops during a page, that page is replayed on the next run. Downstream persistence should therefore be idempotent on the pair message_id plus attachment_id and on the attachment hash.


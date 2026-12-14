from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class ProcessingStatus(str, Enum):
    PENDING = "PENDING"
    PDF_CANDIDATE = "PDF_CANDIDATE"
    CONTAINER = "CONTAINER"
    PDF_CONFIRMED = "PDF_CONFIRMED"
    UNKNOWN_FORMAT = "UNKNOWN_FORMAT"
    ENCRYPTED = "ENCRYPTED"
    CORRUPTED = "CORRUPTED"
    EXTRACTION_LIMIT = "EXTRACTION_LIMIT"
    UNSUPPORTED_CONTAINER = "UNSUPPORTED_CONTAINER"
    DOWNLOAD_FAILED = "DOWNLOAD_FAILED"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class AttachmentKind(str, Enum):
    FILE = "fileAttachment"
    ITEM = "itemAttachment"
    REFERENCE = "referenceAttachment"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class EmailEnvelope:
    message_id: str
    subject: str | None
    received_datetime: str | None
    sender: str | None
    folder_id: str | None
    conversation_id: str | None
    has_attachments_hint: bool | None

    @classmethod
    def from_graph(cls, payload: dict[str, Any], folder_id: str | None = None) -> "EmailEnvelope":
        sender = payload.get("from") or {}
        sender_email = (sender.get("emailAddress") or {}).get("address")
        return cls(
            message_id=str(payload["id"]),
            subject=payload.get("subject"),
            received_datetime=payload.get("receivedDateTime"),
            sender=sender_email,
            folder_id=folder_id,
            conversation_id=payload.get("conversationId"),
            has_attachments_hint=payload.get("hasAttachments"),
        )


@dataclass(frozen=True)
class AttachmentSource:
    message_id: str
    attachment_id: str
    original_filename: str | None
    declared_mime_type: str | None
    declared_size: int | None
    attachment_kind: AttachmentKind
    is_inline: bool
    parent_attachment_id: str | None = None
    nesting_depth: int = 0
    container_path: str = ""

    @classmethod
    def from_graph(cls, message_id: str, payload: dict[str, Any]) -> "AttachmentSource":
        raw_type = str(payload.get("@odata.type", "")).rsplit(".", 1)[-1]
        kind = AttachmentKind(raw_type) if raw_type in {item.value for item in AttachmentKind} else AttachmentKind.UNKNOWN
        return cls(
            message_id=message_id,
            attachment_id=str(payload["id"]),
            original_filename=payload.get("name"),
            declared_mime_type=payload.get("contentType"),
            declared_size=payload.get("size"),
            attachment_kind=kind,
            is_inline=bool(payload.get("isInline", False)),
        )


@dataclass(frozen=True)
class AttachmentMetadata:
    source: AttachmentSource
    declared_extension: str
    detected_file_type: str | None
    detected_mime_type: str | None
    actual_size: int
    sha256_hash: str
    magic_bytes: str
    signature_offset: int | None
    is_pdf_candidate: bool
    is_container_candidate: bool
    status: ProcessingStatus
    parser_used: str
    error_message: str | None = None

    def as_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["source"]["attachment_kind"] = self.source.attachment_kind.value
        result["status"] = self.status.value
        return result


@dataclass(frozen=True)
class ScannedAttachment:
    metadata: AttachmentMetadata
    content: bytes = field(repr=False)


@dataclass
class IngestionStats:
    messages_seen: int = 0
    attachments_seen: int = 0
    attachments_processed: int = 0
    attachments_failed: int = 0
    pages_completed: int = 0


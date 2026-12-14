from __future__ import annotations

import hashlib
import mimetypes
from pathlib import PurePath

from .models import AttachmentMetadata, AttachmentSource, ProcessingStatus


class FileDetector:
    SIGNATURES: tuple[tuple[bytes, str, str], ...] = (
        (b"%PDF-", "pdf", "application/pdf"),
        (b"PK\x03\x04", "zip", "application/zip"),
        (b"PK\x05\x06", "zip", "application/zip"),
        (b"Rar!\x1a\x07\x00", "rar", "application/vnd.rar"),
        (b"7z\xbc\xaf\x27\x1c", "7z", "application/x-7z-compressed"),
        (b"\x1f\x8b", "gzip", "application/gzip"),
        (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "ole", "application/x-ole-storage"),
    )

    def detect(self, content: bytes) -> tuple[str | None, str | None, int | None]:
        for signature, file_type, mime_type in self.SIGNATURES:
            if content.startswith(signature):
                return file_type, mime_type, 0
        pdf_offset = content.find(b"%PDF-", 0, 1024)
        if pdf_offset >= 0:
            return "pdf", "application/pdf", pdf_offset
        return None, None, None


class AttachmentInspector:
    def __init__(self, detector: FileDetector | None = None):
        self.detector = detector or FileDetector()

    def inspect(self, source: AttachmentSource, content: bytes) -> AttachmentMetadata:
        filename = source.original_filename or ""
        extension = PurePath(filename).suffix.lower()
        extension_mime = mimetypes.guess_type(filename)[0]
        detected_type, detected_mime, offset = self.detector.detect(content)
        declared_mime = (source.declared_mime_type or "").lower()

        is_pdf_candidate = (
            extension == ".pdf"
            or declared_mime == "application/pdf"
            or extension_mime == "application/pdf"
            or detected_type == "pdf"
        )
        is_container_candidate = detected_type in {"zip", "rar", "7z", "gzip", "ole"}

        if detected_type == "pdf":
            status = ProcessingStatus.PDF_CANDIDATE
        elif is_container_candidate:
            status = ProcessingStatus.CONTAINER
        else:
            status = ProcessingStatus.UNKNOWN_FORMAT

        return AttachmentMetadata(
            source=source,
            declared_extension=extension,
            detected_file_type=detected_type,
            detected_mime_type=detected_mime,
            actual_size=len(content),
            sha256_hash=hashlib.sha256(content).hexdigest(),
            magic_bytes=content[:16].hex(),
            signature_offset=offset,
            is_pdf_candidate=is_pdf_candidate,
            is_container_candidate=is_container_candidate,
            status=status,
            parser_used="signature-detector",
        )


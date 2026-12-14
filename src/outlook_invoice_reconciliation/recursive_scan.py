from __future__ import annotations

import io
import zipfile
from dataclasses import replace

from .detection import AttachmentInspector
from .models import AttachmentSource, ProcessingStatus, ScannedAttachment


class RecursiveAttachmentScanner:
    """Inspects a root attachment and supported nested children in memory."""

    def __init__(
        self,
        inspector: AttachmentInspector | None = None,
        max_depth: int = 5,
        max_files: int = 500,
        max_member_bytes: int = 50 * 1024 * 1024,
        max_total_uncompressed_bytes: int = 250 * 1024 * 1024,
    ):
        self.inspector = inspector or AttachmentInspector()
        self.max_depth = max_depth
        self.max_files = max_files
        self.max_member_bytes = max_member_bytes
        self.max_total_uncompressed_bytes = max_total_uncompressed_bytes

    def scan(self, source: AttachmentSource, content: bytes) -> list[ScannedAttachment]:
        results: list[ScannedAttachment] = []
        state = {"files": 0, "bytes": 0}
        self._scan_node(source, content, results, state)
        return results

    def _scan_node(
        self,
        source: AttachmentSource,
        content: bytes,
        results: list[ScannedAttachment],
        state: dict[str, int],
    ) -> None:
        if state["files"] >= self.max_files or state["bytes"] + len(content) > self.max_total_uncompressed_bytes:
            metadata = self.inspector.inspect(source, content)
            results.append(
                ScannedAttachment(
                    replace(metadata, status=ProcessingStatus.EXTRACTION_LIMIT),
                    content,
                )
            )
            return

        state["files"] += 1
        state["bytes"] += len(content)
        metadata = self.inspector.inspect(source, content)
        results.append(ScannedAttachment(metadata, content))

        if metadata.detected_file_type != "zip":
            return
        if source.nesting_depth >= self.max_depth:
            results[-1] = ScannedAttachment(
                replace(metadata, status=ProcessingStatus.EXTRACTION_LIMIT),
                content,
            )
            return

        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                for member in archive.infolist():
                    if member.is_dir():
                        continue
                    child_source = self._child_source(source, member.filename)
                    if member.flag_bits & 0x1:
                        child_metadata = self.inspector.inspect(child_source, b"")
                        results.append(
                            ScannedAttachment(
                                replace(
                                    child_metadata,
                                    status=ProcessingStatus.ENCRYPTED,
                                    error_message="ZIP member is encrypted",
                                ),
                                b"",
                            )
                        )
                        continue
                    if member.file_size > self.max_member_bytes:
                        child_metadata = self.inspector.inspect(child_source, b"")
                        results.append(
                            ScannedAttachment(
                                replace(
                                    child_metadata,
                                    status=ProcessingStatus.EXTRACTION_LIMIT,
                                    error_message="ZIP member exceeds max_member_bytes",
                                ),
                                b"",
                            )
                        )
                        continue
                    if not self._safe_member_name(member.filename):
                        child_metadata = self.inspector.inspect(child_source, b"")
                        results.append(
                            ScannedAttachment(
                                replace(
                                    child_metadata,
                                    status=ProcessingStatus.MANUAL_REVIEW,
                                    error_message="Unsafe archive member path",
                                ),
                                b"",
                            )
                        )
                        continue
                    child_content = archive.read(member)
                    self._scan_node(child_source, child_content, results, state)
        except (zipfile.BadZipFile, RuntimeError, OSError) as exc:
            results[-1] = ScannedAttachment(
                replace(
                    metadata,
                    status=ProcessingStatus.CORRUPTED,
                    error_message=str(exc),
                ),
                content,
            )

    @staticmethod
    def _safe_member_name(name: str) -> bool:
        normalized = name.replace("\\", "/")
        return not (
            normalized.startswith("/")
            or normalized.startswith("../")
            or "/../" in normalized
            or ":" in normalized.split("/")[0]
        )

    @staticmethod
    def _child_source(parent: AttachmentSource, name: str) -> AttachmentSource:
        path = f"{parent.container_path}/{name}".lstrip("/")
        return AttachmentSource(
            message_id=parent.message_id,
            attachment_id=f"{parent.attachment_id}:{path}",
            original_filename=name,
            declared_mime_type=None,
            declared_size=None,
            attachment_kind=parent.attachment_kind,
            is_inline=False,
            parent_attachment_id=parent.attachment_id,
            nesting_depth=parent.nesting_depth + 1,
            container_path=path,
        )


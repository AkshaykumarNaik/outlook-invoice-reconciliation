from __future__ import annotations

import base64
import logging
from collections.abc import Callable
from typing import Any

from .checkpoint import CheckpointStore
from .graph_client import MicrosoftGraphClient
from .models import AttachmentSource, EmailEnvelope, IngestionStats

logger = logging.getLogger(__name__)


class MailboxIngestor:
    """Enumerates every message and attachment without trusting hasAttachments."""

    def __init__(
        self,
        graph: MicrosoftGraphClient,
        checkpoint_store: CheckpointStore,
        max_messages: int = 25_000,
    ):
        self.graph = graph
        self.checkpoint_store = checkpoint_store
        self.max_messages = max_messages

    def run(
        self,
        folder_id: str = "inbox",
        on_attachment: Callable[[EmailEnvelope, AttachmentSource, bytes], None] | None = None,
    ) -> IngestionStats:
        checkpoint = self.checkpoint_store.load()
        stats = IngestionStats(
            messages_seen=checkpoint.messages_seen,
            attachments_seen=checkpoint.attachments_seen,
        )

        for messages, next_link in self.graph.message_pages(
            folder_id=folder_id,
            start_link=checkpoint.next_link,
        ):
            for message_payload in messages:
                if stats.messages_seen >= self.max_messages:
                    break
                message = EmailEnvelope.from_graph(message_payload, folder_id)
                stats.messages_seen += 1

                for attachment_page, _ in self.graph.attachment_pages(message.message_id):
                    for attachment_payload in attachment_page:
                        stats.attachments_seen += 1
                        source = AttachmentSource.from_graph(
                            message.message_id,
                            attachment_payload,
                        )
                        try:
                            content = self._content_from_payload(
                                message.message_id,
                                attachment_payload,
                            )
                            if on_attachment:
                                on_attachment(message, source, content)
                            stats.attachments_processed += 1
                        except Exception:
                            stats.attachments_failed += 1
                            logger.exception(
                                "Attachment processing failed; retaining source metadata: %s/%s",
                                message.message_id,
                                source.attachment_id,
                            )

                checkpoint.last_message_id = message.message_id
                checkpoint.messages_seen = stats.messages_seen
                checkpoint.attachments_seen = stats.attachments_seen

            checkpoint.next_link = next_link
            stats.pages_completed += 1
            self.checkpoint_store.save(checkpoint)

            if stats.messages_seen >= self.max_messages:
                break

        if stats.messages_seen < self.max_messages:
            checkpoint.next_link = None
            self.checkpoint_store.save(checkpoint)
        return stats

    def _content_from_payload(
        self,
        message_id: str,
        payload: dict[str, Any],
    ) -> bytes:
        encoded = payload.get("contentBytes")
        if encoded:
            return base64.b64decode(encoded)
        return self.graph.get_attachment_content(message_id, str(payload["id"]))


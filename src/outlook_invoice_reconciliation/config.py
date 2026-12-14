from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    tenant_id: str
    client_id: str
    client_secret: str
    mailbox: str
    folder_id: str = "inbox"
    max_messages: int = 25_000
    page_size: int = 100
    max_retries: int = 5
    timeout_seconds: float = 60.0
    checkpoint_path: str = "checkpoints/mailbox.json"

    @classmethod
    def from_env(cls) -> "Settings":
        required = {
            "tenant_id": os.getenv("GRAPH_TENANT_ID", ""),
            "client_id": os.getenv("GRAPH_CLIENT_ID", ""),
            "client_secret": os.getenv("GRAPH_CLIENT_SECRET", ""),
            "mailbox": os.getenv("GRAPH_MAILBOX", ""),
        }
        missing = [name for name, value in required.items() if not value]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
        return cls(
            **required,
            folder_id=os.getenv("GRAPH_FOLDER_ID", "inbox"),
            max_messages=int(os.getenv("GRAPH_MAX_MESSAGES", "25000")),
            page_size=int(os.getenv("GRAPH_PAGE_SIZE", "100")),
            max_retries=int(os.getenv("GRAPH_MAX_RETRIES", "5")),
            timeout_seconds=float(os.getenv("GRAPH_TIMEOUT_SECONDS", "60")),
            checkpoint_path=os.getenv("CHECKPOINT_PATH", "checkpoints/mailbox.json"),
        )

    def validate(self) -> None:
        if not 1 <= self.page_size <= 999:
            raise ValueError("page_size must be between 1 and 999")
        if self.max_messages < 1:
            raise ValueError("max_messages must be positive")
        if self.max_retries < 0:
            raise ValueError("max_retries cannot be negative")


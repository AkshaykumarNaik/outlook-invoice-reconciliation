from __future__ import annotations

import base64
import time
from collections.abc import Iterator, Callable
from typing import Any

import httpx

from .auth import AccessTokenProvider


class GraphApiError(RuntimeError):
    def __init__(self, status_code: int, url: str, detail: str):
        super().__init__(f"Microsoft Graph request failed ({status_code}) for {url}: {detail}")
        self.status_code = status_code
        self.url = url
        self.detail = detail


class MicrosoftGraphClient:
    def __init__(
        self,
        token_provider: AccessTokenProvider,
        mailbox: str,
        page_size: int = 100,
        max_retries: int = 5,
        timeout_seconds: float = 60.0,
        base_url: str = "https://graph.microsoft.com/v1.0",
        transport: httpx.BaseTransport | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ):
        self.token_provider = token_provider
        self.mailbox = mailbox
        self.page_size = page_size
        self.max_retries = max_retries
        self.base_url = base_url.rstrip("/")
        self.sleep_fn = sleep_fn
        self.http = httpx.Client(
            timeout=timeout_seconds,
            transport=transport,
            headers={"Accept": "application/json"},
        )

    def close(self) -> None:
        self.http.close()

    def __enter__(self) -> "MicrosoftGraphClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _absolute_url(self, url: str) -> str:
        return url if url.startswith("https://") else f"{self.base_url}/{url.lstrip('/')}"

    def _get(self, url: str, params: dict[str, Any] | None = None) -> httpx.Response:
        absolute_url = self._absolute_url(url)
        for attempt in range(self.max_retries + 1):
            try:
                response = self.http.get(
                    absolute_url,
                    params=params,
                    headers={"Authorization": f"Bearer {self.token_provider.get_token()}"},
                )
            except httpx.RequestError:
                if attempt >= self.max_retries:
                    raise
                self.sleep_fn(2**attempt)
                continue

            retryable = response.status_code == 429 or response.status_code in {500, 502, 503, 504}
            if retryable and attempt < self.max_retries:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else float(2**attempt)
                self.sleep_fn(delay)
                continue
            if response.is_error:
                try:
                    detail = response.json().get("error", {}).get("message", response.text)
                except ValueError:
                    detail = response.text
                raise GraphApiError(response.status_code, absolute_url, detail)
            return response
        raise AssertionError("unreachable")

    def message_pages(
        self,
        folder_id: str = "inbox",
        start_link: str | None = None,
    ) -> Iterator[tuple[list[dict[str, Any]], str | None]]:
        url = start_link or (
            f"/users/{self.mailbox}/mailFolders/{folder_id}/messages"
        )
        params = None if start_link else {
            "$top": self.page_size,
            "$select": "id,subject,receivedDateTime,from,conversationId,hasAttachments",
            "$orderby": "receivedDateTime asc",
        }
        while url:
            payload = self._get(url, params=params).json()
            messages = payload.get("value", [])
            next_link = payload.get("@odata.nextLink")
            yield messages, next_link
            url, params = next_link, None

    def attachment_pages(
        self,
        message_id: str,
    ) -> Iterator[tuple[list[dict[str, Any]], str | None]]:
        url: str | None = f"/users/{self.mailbox}/messages/{message_id}/attachments"
        params: dict[str, Any] | None = {
            "$top": self.page_size,
            "$select": "id,name,contentType,size,isInline",
        }
        while url:
            payload = self._get(url, params=params).json()
            attachments = payload.get("value", [])
            next_link = payload.get("@odata.nextLink")
            yield attachments, next_link
            url, params = next_link, None

    def get_attachment_content(self, message_id: str, attachment_id: str) -> bytes:
        url = f"/users/{self.mailbox}/messages/{message_id}/attachments/{attachment_id}"
        response = self._get(url)
        payload = response.json()
        encoded = payload.get("contentBytes")
        if encoded:
            return base64.b64decode(encoded)

        value_response = self._get(f"{url}/$value")
        return value_response.content


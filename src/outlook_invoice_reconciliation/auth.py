from __future__ import annotations

from typing import Protocol


class AccessTokenProvider(Protocol):
    def get_token(self) -> str:
        ...


class StaticTokenProvider:
    """Useful for local tests; never commit a token or place one in source code."""

    def __init__(self, token: str):
        self.token = token

    def get_token(self) -> str:
        return self.token


class ClientCredentialTokenProvider:
    def __init__(self, tenant_id: str, client_id: str, client_secret: str):
        self.authority = f"https://login.microsoftonline.com/{tenant_id}"
        self.client_id = client_id
        self.client_secret = client_secret
        self._application = None

    def get_token(self) -> str:
        if self._application is None:
            import msal

            self._application = msal.ConfidentialClientApplication(
                client_id=self.client_id,
                client_credential=self.client_secret,
                authority=self.authority,
            )
        result = self._application.acquire_token_for_client(
            scopes=["https://graph.microsoft.com/.default"]
        )
        if "access_token" not in result:
            error = result.get("error_description") or result.get("error") or "Unknown token error"
            raise RuntimeError(f"Unable to obtain Microsoft Graph token: {error}")
        return str(result["access_token"])


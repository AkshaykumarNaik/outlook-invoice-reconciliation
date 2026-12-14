import httpx

from outlook_invoice_reconciliation.auth import StaticTokenProvider
from outlook_invoice_reconciliation.graph_client import MicrosoftGraphClient


def test_message_pages_follow_next_link():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        if len(calls) == 1:
            return httpx.Response(
                200,
                json={
                    "value": [{"id": "m1"}],
                    "@odata.nextLink": "https://graph.test/next",
                },
            )
        return httpx.Response(200, json={"value": [{"id": "m2"}]})

    transport = httpx.MockTransport(handler)
    client = MicrosoftGraphClient(
        StaticTokenProvider("test"),
        mailbox="mailbox@example.com",
        base_url="https://graph.test",
        transport=transport,
    )

    pages = list(client.message_pages())

    assert [page[0][0]["id"] for page in pages] == ["m1", "m2"]
    assert len(calls) == 2
    client.close()


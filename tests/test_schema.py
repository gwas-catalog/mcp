"""Check that the OpenAPI resource follows the configured API."""

from __future__ import annotations

from dataclasses import replace

import httpx
import pytest

from gwascatalog.mcp import server
from gwascatalog.mcp.resources import schema


@pytest.mark.parametrize("status", [200, 503])
async def test_fetch_schema_uses_configured_api_and_preserves_fallback(
    monkeypatch, status
):
    base_url = "https://wwwdev.ebi.ac.uk/gwas/rest/api"
    schema_text = "openapi: 3.1.0"
    proxy = "http://proxy.test:3128"
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))
        return httpx.Response(status, text=schema_text)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))

    def transport_client(**kwargs):
        assert kwargs["proxy"] == proxy
        return client

    monkeypatch.setattr(schema, "HTTP_PROXY", proxy)
    monkeypatch.setattr(schema.httpx, "AsyncClient", transport_client)
    settings = replace(server.settings, api_base_url=base_url + "/")
    monkeypatch.setattr(server, "settings", settings)

    result = await server.gwascatalog_openapi_schema()

    assert requests == [f"{base_url}/v2/rest-api-doc.yaml"]
    assert result == (schema_text if status == 200 else schema._read_bundled_schema())

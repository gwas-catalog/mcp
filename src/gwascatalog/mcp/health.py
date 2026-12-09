"""Check MCP initialization and tool discovery."""

from __future__ import annotations

import asyncio
import logging
import sys

import anyio
import httpx2

from gwascatalog.mcp.config import Settings
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

HEALTH_PATH = "/healthz"
_PROBE_PARAM = "gwas-mcp-health-check"


class HealthAccessLogFilter(logging.Filter):
    """Keep failed probes and regular MCP requests in the access log."""

    def __init__(self, mcp_path: str) -> None:
        super().__init__()
        self.probe_path = f"{mcp_path}?{_PROBE_PARAM}=1"

    def filter(self, record: logging.LogRecord) -> bool:
        if not isinstance(record.args, tuple) or len(record.args) != 5:
            return True
        client, method, path, _, status = record.args
        if not isinstance(status, int) or not 200 <= status < 300:
            return True
        return not (
            (method == "GET" and path == HEALTH_PATH)
            or (path == self.probe_path and str(client).startswith("127.0.0.1:"))
        )


async def check(url: str, timeout: float = 5) -> None:
    probe_url = httpx2.URL(url).copy_add_param(_PROBE_PARAM, "1")
    # Bound the complete exchange, including transport cleanup.
    with anyio.fail_after(timeout):
        async with (
            httpx2.AsyncClient(trust_env=False, timeout=timeout) as http,
            streamable_http_client(str(probe_url), http_client=http) as streams,
            ClientSession(*streams, read_timeout_seconds=timeout) as session,
        ):
            await session.initialize()
            if not (await session.list_tools()).tools:
                raise RuntimeError("MCP health check returned no tools")


def main() -> None:
    settings = Settings()
    url = f"http://127.0.0.1:{settings.port}{settings.streamable_http_path}"
    try:
        asyncio.run(check(url))
    except Exception as exc:
        print(f"MCP health check failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()

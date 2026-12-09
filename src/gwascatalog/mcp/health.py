"""Check MCP initialization and tool discovery."""

from __future__ import annotations

import asyncio
import sys

import anyio
import httpx2

from gwascatalog.mcp.config import Settings
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def check(url: str, timeout: float = 5) -> None:
    # Bound the complete exchange, including transport cleanup.
    with anyio.fail_after(timeout):
        async with (
            httpx2.AsyncClient(trust_env=False, timeout=timeout) as http,
            streamable_http_client(url, http_client=http) as streams,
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

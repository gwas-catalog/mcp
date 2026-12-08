"""Check MCP initialization and gate initial readiness on API reachability."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path
from tempfile import gettempdir

import anyio
import httpx2

from gwascatalog.mcp.client import GwasCatalogClient
from gwascatalog.mcp.config import Settings
from gwascatalog.mcp.models import GetStudiesParams
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def check(url: str, timeout: float = 5) -> None:
    # Enclose transport cleanup too; Kubernetes provides the hard process deadline.
    with anyio.fail_after(timeout):
        async with (
            httpx2.AsyncClient(trust_env=False, timeout=timeout) as http,
            streamable_http_client(url, http_client=http) as streams,
            ClientSession(*streams, read_timeout_seconds=timeout) as session,
        ):
            await session.initialize()


async def check_readiness(url: str, settings: Settings, ready_marker: Path) -> None:
    with anyio.fail_after(5):
        await check(url)
        if ready_marker.exists():
            return
        client = GwasCatalogClient(settings.api_base_url, settings.timeout_seconds)
        try:
            await client.get_studies(GetStudiesParams(size=1))
        finally:
            await client.close()
        # The container's writable layer is reset on container replacement.
        ready_marker.touch()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--readiness", action="store_true")
    args = parser.parse_args(argv)
    settings = Settings()
    url = f"http://127.0.0.1:{settings.port}{settings.streamable_http_path}"
    try:
        if args.readiness:
            ready_marker = Path(gettempdir()) / "gwas-mcp-api-ready"
            asyncio.run(check_readiness(url, settings, ready_marker))
        else:
            asyncio.run(check(url))
    except Exception as exc:
        print(f"MCP health check failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()

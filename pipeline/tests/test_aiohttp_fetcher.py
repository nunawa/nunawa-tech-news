import asyncio
from collections.abc import Callable, Coroutine
from typing import Any

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from pipeline.adapters.aiohttp_fetcher import AiohttpFeedFetcher

type Handler = Callable[[web.Request], Coroutine[Any, Any, web.StreamResponse]]


async def _serve(handler: Handler) -> TestServer:
    app = web.Application()
    app.router.add_get("/", handler)
    server = TestServer(app)
    await server.start_server()
    return server


async def test_retries_5xx_then_returns_body() -> None:
    hits = 0

    async def handler(_: web.Request) -> web.Response:
        nonlocal hits
        hits += 1
        if hits == 1:
            return web.Response(status=500, text="fail")
        return web.Response(body=b"ok")

    server = await _serve(handler)
    try:
        fetcher = AiohttpFeedFetcher()
        body = await fetcher.fetch(str(server.make_url("/")))
    finally:
        await server.close()

    assert hits == 2
    assert body == b"ok"


async def test_retries_timeout_then_returns_body() -> None:
    hits = 0

    async def handler(_: web.Request) -> web.Response:
        nonlocal hits
        hits += 1
        if hits == 1:
            await asyncio.sleep(1)
        return web.Response(body=b"ok")

    server = await _serve(handler)
    try:
        fetcher = AiohttpFeedFetcher(timeout=0.1)
        body = await fetcher.fetch(str(server.make_url("/")))
    finally:
        await server.close()

    assert hits == 2
    assert body == b"ok"


async def test_raises_after_max_attempts() -> None:
    hits = 0

    async def handler(_: web.Request) -> web.Response:
        nonlocal hits
        hits += 1
        return web.Response(status=500, text="fail")

    server = await _serve(handler)
    try:
        fetcher = AiohttpFeedFetcher()
        with pytest.raises(aiohttp.ClientResponseError) as exc_info:
            await fetcher.fetch(str(server.make_url("/")))
    finally:
        await server.close()

    assert hits == fetcher._max_attempts
    assert exc_info.value.status == 500


async def test_does_not_retry_4xx() -> None:
    hits = 0

    async def handler(_: web.Request) -> web.Response:
        nonlocal hits
        hits += 1
        return web.Response(status=404, text="missing")

    server = await _serve(handler)
    try:
        fetcher = AiohttpFeedFetcher()
        with pytest.raises(aiohttp.ClientResponseError) as exc_info:
            await fetcher.fetch(str(server.make_url("/")))
    finally:
        await server.close()

    assert hits == 1
    assert exc_info.value.status == 404

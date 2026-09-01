import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from pipeline.adapters.cloudflare_deployer import CloudflareDeployTrigger


async def test_trigger_posts_to_deploy_hook_url() -> None:
    requests: list[web.Request] = []

    async def handler(request: web.Request) -> web.Response:
        requests.append(request)
        return web.Response(text="ok")

    app = web.Application()
    app.router.add_post("/hook", handler)
    server = TestServer(app)
    await server.start_server()
    try:
        url = str(server.make_url("/hook"))
        trigger = CloudflareDeployTrigger(url)

        await trigger.trigger()

        assert len(requests) == 1
        assert requests[0].method == "POST"
    finally:
        await server.close()


async def test_trigger_raises_on_http_error() -> None:
    async def handler(request: web.Request) -> web.Response:
        return web.Response(status=500)

    app = web.Application()
    app.router.add_post("/hook", handler)
    server = TestServer(app)
    await server.start_server()
    try:
        url = str(server.make_url("/hook"))
        trigger = CloudflareDeployTrigger(url)

        with pytest.raises(aiohttp.ClientResponseError):
            await trigger.trigger()
    finally:
        await server.close()

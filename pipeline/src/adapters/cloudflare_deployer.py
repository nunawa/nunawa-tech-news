import aiohttp


class CloudflareDeployTrigger:
    def __init__(self, deploy_hook_url: str) -> None:
        self._deploy_hook_url = deploy_hook_url

    async def trigger(self) -> None:
        async with (
            aiohttp.ClientSession() as session,
            session.post(self._deploy_hook_url) as response,
        ):
            response.raise_for_status()

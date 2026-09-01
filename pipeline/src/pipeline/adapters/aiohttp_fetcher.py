from asyncio import sleep
from random import uniform

import aiohttp

FETCH_BACKOFF_BASE_SECONDS = 0.05
FETCH_BACKOFF_CAP_SECONDS = 20.0


class AiohttpFeedFetcher:
    def __init__(
        self,
        *,
        timeout: float = 30.0,
        max_attempts: int = 3,
    ) -> None:
        self._timeout = timeout
        self._max_attempts = max_attempts

    async def fetch(self, url: str) -> bytes:
        for attempt in range(self._max_attempts):
            try:
                return await self._get(url)
            except aiohttp.ClientResponseError as error:
                if 400 <= error.status < 500 or attempt == self._max_attempts - 1:
                    raise
            except (aiohttp.ClientError, TimeoutError):
                if attempt == self._max_attempts - 1:
                    raise

            cap = min(
                FETCH_BACKOFF_CAP_SECONDS, FETCH_BACKOFF_BASE_SECONDS * (2**attempt)
            )
            delay = uniform(0, cap)
            await sleep(delay)

        raise RuntimeError("unreachable")

    async def _get(self, url: str) -> bytes:
        timeout = aiohttp.ClientTimeout(total=self._timeout)
        async with (
            aiohttp.ClientSession(timeout=timeout) as session,
            session.get(url) as response,
        ):
            response.raise_for_status()
            return await response.read()

from typing import Protocol


class DeployTrigger(Protocol):
    async def trigger(self) -> None: ...

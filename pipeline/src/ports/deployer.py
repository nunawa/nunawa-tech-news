from typing import Protocol


class DeployTrigger(Protocol):
    def trigger(self) -> None: ...

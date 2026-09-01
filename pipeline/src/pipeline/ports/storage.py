from typing import Protocol


class ObjectStorage(Protocol):
    def upload(self, key: str, data: str) -> None: ...

    def copy(self, src: str, dst: str) -> None: ...

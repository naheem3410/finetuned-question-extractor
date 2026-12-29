"""A small name to class registry used to build the parts chosen in the settings."""

from collections.abc import Callable
from typing import Any


class Registry[T]:
    """Maps a short name to a class and creates instances by name."""

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self._classes: dict[str, type[T]] = {}

    def register(self, name: str, replace: bool = False) -> Callable[[type[T]], type[T]]:
        """Class decorator that stores the class under the given name."""

        def decorator(cls: type[T]) -> type[T]:
            if name in self._classes and not replace:
                raise ValueError(f"{self.kind} '{name}' is already registered")
            self._classes[name] = cls
            return cls

        return decorator

    def create(self, name: str, *args: Any, **options: Any) -> T:
        """Build the class registered under name."""
        try:
            cls = self._classes[name]
        except KeyError:
            known = ", ".join(self.names()) or "none"
            raise ValueError(f"Unknown {self.kind} '{name}'. Known: {known}") from None
        try:
            return cls(*args, **options)
        except TypeError as error:
            raise ValueError(f"Bad options for {self.kind} '{name}': {error}") from error

    def names(self) -> list[str]:
        """All registered names, sorted."""
        return sorted(self._classes)

"""Tests for the registry."""

import pytest

from json_extractor.registry import Registry


class _Base:
    pass


def test_create_builds_the_registered_class_with_options() -> None:
    """The name picks the class and the options reach its constructor."""
    registry: Registry[_Base] = Registry("thing")

    @registry.register("simple")
    class Simple(_Base):
        def __init__(self, size: int = 1) -> None:
            self.size = size

    made = registry.create("simple", size=5)
    assert isinstance(made, Simple)
    assert made.size == 5


def test_unknown_name_lists_known_names() -> None:
    """The error says which names exist."""
    registry: Registry[_Base] = Registry("thing")
    registry.register("a")(_Base)
    with pytest.raises(ValueError, match="Unknown thing 'b'.*a"):
        registry.create("b")


def test_duplicate_name_is_rejected_unless_replaced() -> None:
    """A name can only be reused with replace=True."""
    registry: Registry[_Base] = Registry("thing")
    registry.register("a")(_Base)
    with pytest.raises(ValueError):
        registry.register("a")(_Base)
    registry.register("a", replace=True)(_Base)
    assert registry.names() == ["a"]


def test_wrong_options_become_a_readable_error() -> None:
    """An option the class does not accept gives a ValueError that names the part."""
    registry: Registry[_Base] = Registry("thing")
    registry.register("a")(_Base)
    with pytest.raises(ValueError, match="Bad options for thing 'a'"):
        registry.create("a", colour="red")

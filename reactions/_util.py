"""Small shared building blocks: units, an immutable mapping, ZAID (de)serialization helpers."""

from collections.abc import Iterator, Mapping
from typing import TypeVar

from isotopes import ZAID, Isotope

__all__ = ["FrozenMap", "eV", "zaid_from_int"]

eV = float
"""Energy in electron volts."""

K = TypeVar("K")
V = TypeVar("V")


class FrozenMap(Mapping[K, V]):
    """A read-only, hashable copy of a mapping.

    Values are stored exactly as given. Equal contents give equal, equally-hashed maps
    regardless of insertion order.

    """

    __slots__ = ("_d", "_hash")

    def __init__(self, items: Mapping[K, V] | None = None):
        self._d = dict(items or {})
        self._hash = None

    def __getitem__(self, key: K) -> V:
        return self._d[key]

    def __iter__(self) -> Iterator[K]:
        return iter(self._d)

    def __len__(self) -> int:
        return len(self._d)

    def __hash__(self) -> int:
        if self._hash is None:
            self._hash = hash(frozenset(self._d.items()))
        return self._hash

    def __eq__(self, other) -> bool:
        if isinstance(other, Mapping):
            return self._d == dict(other)
        return NotImplemented

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._d!r})"

    def __reduce__(self):
        return type(self), (self._d,)


def zaid_from_int(value: int) -> ZAID:
    """Recreate an isotope (or a bare ZAID when it isn't a known isotope) from its integer form."""
    return Isotope.from_int_with_fallback(int(value))

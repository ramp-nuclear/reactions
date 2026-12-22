"""Automatic reuse of equal, immutable objects.

Classes using the :class:`Interned` metaclass return an already-existing equal instance whenever one
exists, so creating the same reaction millions of times (e.g. once per reaction rate) keeps a single
object in memory. Callers never need to think about it: just construct the object.

The new object is built and validated first, then looked up by value; an existing instance is
never re-initialized, so it can't be altered by a later construction.

"""

import inspect
from typing import Any

__all__ = ["Interned", "construct"]


class Interned(type):
    """Metaclass that makes construction return the canonical instance for equal values.

    Instances must be immutable and hashable by value. Each class gets its own registry.
    Unpickling goes through construction too, provided the class defines ``__reduce__``
    in terms of its constructor (see :func:`construct`).

    """

    def __init__(cls, *args, **kwargs):
        super().__init__(*args, **kwargs)
        cls._instances: dict[Any, Any] = {}

    def __call__(cls, *args, **kwargs):
        obj = super().__call__(*args, **kwargs)
        return cls._instances.setdefault(obj, obj)

    @property
    def __signature__(cls) -> inspect.Signature:
        """The constructor's real signature, so tools (e.g. Sphinx, IDEs) don't show ``(*args, **kwargs)``."""
        init = inspect.signature(cls.__init__)
        return init.replace(parameters=list(init.parameters.values())[1:])


def construct(cls: type, kwargs: dict[str, Any]):
    """Pickle helper: rebuild an instance through its (interning) constructor."""
    return cls(**kwargs)

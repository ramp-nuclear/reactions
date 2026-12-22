"""Reactions on a specific parent nucleus.

* :class:`Reaction` - a channel acting on a parent, with its per-event data (energy, nu) and,
  optionally, the known branching into products. It has no single product.
* :class:`ReactionBranch` - one outcome of a :class:`Reaction`: the reaction plus one product nucleus.
* :class:`ReactionLike` - the interface shared by these and by
  :class:`reactions.production.ProductionReaction`.

Equal reactions are always the same object (see :mod:`reactions._interning`), so they are cheap to
create repeatedly.

"""

from collections.abc import Mapping
from dataclasses import KW_ONLY, dataclass, field, fields
from typing import Any, Protocol, Self, runtime_checkable

from isotopes import ZAID

from ._interning import Interned, construct
from ._util import FrozenMap, eV, zaid_from_int
from .channel import ReactionChannel

__all__ = ["IllegalReactionCombination", "Reaction", "ReactionBranch", "ReactionLike"]


class IllegalReactionCombination(ValueError):
    """Raised when reactions or products that can't go together are combined.

    For example: a branch to a product missing from the reaction's branching data, asking a
    single-product definition for another product, or asking a production reaction for the
    yield of a reaction on another parent or projectile.

    """


@runtime_checkable
class ReactionLike(Protocol):
    """What every reaction-like object provides, so they can be used under a common API."""

    @property
    def parent(self) -> ZAID:
        """The nucleus the reaction acts on."""
        ...

    @property
    def label(self) -> str:
        """How the reaction kind is written, e.g. ``(n,2n)``."""
        ...

    @property
    def energy(self) -> eV:
        """Energy released per event, in eV."""
        ...

    @property
    def energy_err(self) -> eV:
        """Uncertainty of :attr:`energy`, in eV."""
        ...

    @property
    def nu(self) -> float:
        """Mean number of neutrons emitted per event."""
        ...

    def products(self) -> Mapping[ZAID, float]:
        """The nuclei produced per unit of this reaction's rate. May be empty."""
        ...

    def branch(self, product: ZAID) -> "ReactionLike":
        """This reaction restricted to producing ``product``."""
        ...

    def serialize(self) -> tuple[str, dict[str, Any]]:
        ...


class _ByConstructor:
    """Pickle support that goes through the constructor, so unpickled objects are reused too."""

    def __reduce__(self):
        return construct, (type(self), {f.name: getattr(self, f.name) for f in fields(self)})


@dataclass(frozen=True)
class Reaction(_ByConstructor, metaclass=Interned):
    """A reaction channel acting on a specific parent nucleus, without a specific product.

    Parameters
    ----------
    parent : ZAID
        The nucleus the reaction acts on.
    channel : ReactionChannel
        What kind of reaction this is.
    branching : Mapping[ZAID, float], optional
        Known products and their branching values, exactly as given by the data. Values need not
        sum to 1 (fission yields sum to about 2). Empty means no branching data, in which case
        :meth:`products` follows from the channel.
    energy : float, optional
        Energy released per event, in eV.
    energy_err : float, optional
        Uncertainty of the energy, in eV.
    nu : float, optional
        Mean number of neutrons emitted per event.

    Examples
    --------
    >>> from isotopes import U235, I135, Xe135
    >>> from reactions.channel import Channel
    >>> r = Reaction(U235, Channel.NFission, branching={I135: 0.06, Xe135: 0.002}, energy=200e6)
    >>> r
    U235(n,f)
    >>> r.products()[I135]
    0.06
    >>> dict(Reaction(U235, Channel.NFission).products())
    {}
    >>> r is Reaction(U235, Channel.NFission, branching={Xe135: 0.002, I135: 0.06}, energy=200e6)
    True

    """

    ser_identifier = "Reaction"

    parent: ZAID
    channel: ReactionChannel
    _: KW_ONLY
    branching: Mapping[ZAID, float] = field(default_factory=FrozenMap)
    energy: eV = 0.0
    energy_err: eV = 0.0
    nu: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "branching", FrozenMap(self.branching))

    @property
    def label(self) -> str:
        return self.channel.label

    def products(self) -> Mapping[ZAID, float]:
        """The nuclei produced per event.

        With branching data, exactly the branching data: nothing else is added. Without it, the
        emitted nuclei plus the residual nucleus; or nothing, if the channel has no single residual
        (e.g. fission), since then the outcome is unknown.

        """
        if self.branching:
            return self.branching
        if not self.channel.has_unique_residual:
            return FrozenMap()
        products = dict(self.channel.emitted_nuclei)
        residual = self.channel.residual(self.parent)
        products[residual] = products.get(residual, 0) + 1
        return FrozenMap(products)

    def branch(self, product: ZAID) -> "ReactionBranch":
        """This reaction restricted to producing ``product``."""
        return ReactionBranch(self, product)

    def __repr__(self) -> str:
        return f"{self.parent}{self.label}"

    __str__ = __repr__

    def serialize(self) -> tuple[str, dict[str, Any]]:
        return self.ser_identifier, {
            "parent": int(self.parent),
            "channel": self.channel.serialize(),
            "branching": [[int(t), float(v)] for t, v in self.branching.items()],
            "energy": float(self.energy),
            "energy_err": float(self.energy_err),
            "nu": float(self.nu),
        }

    @classmethod
    def deserialize(cls: type[Self], d: dict[str, Any], **_) -> Self:
        return cls(
            zaid_from_int(d["parent"]),
            ReactionChannel.deserialize(d["channel"][1]),
            branching={zaid_from_int(t): v for t, v in d["branching"]},
            energy=d["energy"],
            energy_err=d["energy_err"],
            nu=d["nu"],
        )


@dataclass(frozen=True)
class ReactionBranch(_ByConstructor, metaclass=Interned):
    """One outcome of a :class:`Reaction`: the reaction producing a specific product.

    A branch is a definition, e.g. "U235(n,gamma) producing U236"; it has no rate of its own.
    A rate of it (see :class:`reactions.reaction_rate.ReactionRate`) is the production rate of
    ``product`` through ``reaction``. If the reaction has branching data, the product must be one
    of its entries.

    Examples
    --------
    >>> from isotopes import H1, H2
    >>> from reactions.channel import Channel
    >>> b = Reaction(H1, Channel.NGamma).branch(Channel.NGamma.residual(H1))
    >>> b, b.product == H2, dict(b.products()) == {H2: 1.0}
    (H1(n,\\gamma)H2, True, True)

    """

    ser_identifier = "ReactionBranch"

    reaction: Reaction
    product: ZAID

    def __post_init__(self):
        if self.reaction.branching and self.product not in self.reaction.branching:
            raise IllegalReactionCombination(f"{self.product} is not among the branches of {self.reaction}")

    @property
    def parent(self) -> ZAID:
        return self.reaction.parent

    @property
    def channel(self) -> ReactionChannel:
        return self.reaction.channel

    @property
    def label(self) -> str:
        return self.reaction.label

    @property
    def energy(self) -> eV:
        return self.reaction.energy

    @property
    def energy_err(self) -> eV:
        return self.reaction.energy_err

    @property
    def nu(self) -> float:
        return self.reaction.nu

    def products(self) -> Mapping[ZAID, float]:
        """Just the product: a rate of this branch is the production rate of its product."""
        return FrozenMap({self.product: 1.0})

    def branch(self, product: ZAID) -> Self:
        """This branch itself, if ``product`` is what it produces."""
        if product != self.product:
            raise IllegalReactionCombination(f"{self} only produces {self.product}, not {product}")
        return self

    def __repr__(self) -> str:
        return f"{self.reaction}{self.product}"

    __str__ = __repr__

    def serialize(self) -> tuple[str, dict[str, Any]]:
        return self.ser_identifier, {"reaction": self.reaction.serialize(), "product": int(self.product)}

    @classmethod
    def deserialize(cls: type[Self], d: dict[str, Any], **_) -> Self:
        return cls(Reaction.deserialize(d["reaction"][1]), zaid_from_int(d["product"]))

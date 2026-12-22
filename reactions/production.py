"""Production reactions: everything on a parent that yields a given nucleus.

A :class:`ProductionReaction` such as "(n,p_tot) on Fe56" stands for the aggregate of all reactions on
the parent that produce the product, whether it is emitted (a proton from (n,p), (n,np), ...) or left
behind as the residual or a branch product.

"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Self

from isotopes import ZAID

from ._interning import Interned
from ._util import FrozenMap, eV, zaid_from_int
from .channel import ReactionChannel
from .particle import Neutron, Particle
from .reaction import IllegalReactionCombination, Reaction, ReactionBranch, _ByConstructor

__all__ = ["ProductionReaction"]


@dataclass(frozen=True)
class ProductionReaction(_ByConstructor, metaclass=Interned):
    """All reactions induced by ``projectile`` on ``parent`` that yield ``product``.

    It has no per-event energy or neutron yield of its own: :attr:`energy`, :attr:`energy_err` and
    :attr:`nu` are 0.

    Examples
    --------
    >>> from isotopes import Fe56, H1
    >>> from reactions.channel import Channel
    >>> p = ProductionReaction(Fe56, H1)
    >>> p
    Fe56(n,H1_tot)
    >>> p.yield_of(Reaction(Fe56, Channel.NNP)), p.yield_of(Reaction(Fe56, Channel.N2P))
    (1, 2)
    >>> p.includes(Reaction(Fe56, Channel.N2N))
    False

    """

    ser_identifier = "ProductionReaction"

    parent: ZAID
    product: ZAID
    projectile: Particle = Neutron

    @property
    def energy(self) -> eV:
        """Always 0: an aggregate over many reactions has no per-event energy."""
        return 0.0

    @property
    def energy_err(self) -> eV:
        """Always 0, see :attr:`energy`."""
        return 0.0

    @property
    def nu(self) -> float:
        """Always 0: an aggregate over many reactions has no per-event neutron yield."""
        return 0.0

    @property
    def label(self) -> str:
        return f"({self.projectile},{self.product}_tot)"

    def _mismatches(self, reaction: Reaction | ReactionBranch) -> list[str]:
        problems = []
        if reaction.parent != self.parent:
            problems.append(f"Parent mismatch: production={self.parent}, reaction={reaction.parent}")
        if reaction.channel.projectile != self.projectile:
            problems.append(f"Inducer mismatch: production={self.projectile}, reaction={reaction.channel.projectile}")
        return problems

    def yield_of(self, reaction: ReactionChannel | Reaction | ReactionBranch) -> float:
        """How many ``product`` nuclei a rate of ``reaction`` contributes per unit of that rate.

        That is the product's entry in ``reaction.products()``: given branching data counts as is,
        and a branch counts 1 if it produces the product.

        Raises
        ------
        IllegalReactionCombination
            Reactions on another parent, or induced by another projectile.

        """
        if isinstance(reaction, ReactionChannel):
            reaction = Reaction(self.parent, reaction)
        if problems := self._mismatches(reaction):
            raise IllegalReactionCombination(" and ".join(problems))
        return reaction.products().get(self.product, 0.0)

    def includes(self, reaction: ReactionChannel | Reaction | ReactionBranch) -> bool:
        """Whether ``reaction`` contributes to this production. False for another parent or projectile."""
        if isinstance(reaction, ReactionChannel):
            reaction = Reaction(self.parent, reaction)
        return not self._mismatches(reaction) and self.yield_of(reaction) > 0

    def products(self) -> Mapping[ZAID, float]:
        """Just the product: a rate of this production reaction is the production rate of its product."""
        return FrozenMap({self.product: 1.0})

    def branch(self, product: ZAID) -> Self:
        """This production reaction itself, if ``product`` is what it produces."""
        if product != self.product:
            raise IllegalReactionCombination(f"{self} only produces {self.product}, not {product}")
        return self

    def __repr__(self) -> str:
        return f"{self.parent}{self.label}"

    __str__ = __repr__

    def serialize(self) -> tuple[str, dict[str, Any]]:
        return self.ser_identifier, {
            "parent": int(self.parent),
            "product": int(self.product),
            "projectile": self.projectile.serialize()[1],
        }

    @classmethod
    def deserialize(cls: type[Self], d: dict[str, Any], **_) -> Self:
        return cls(
            zaid_from_int(d["parent"]),
            zaid_from_int(d["product"]),
            Particle.deserialize(d["projectile"]),
        )

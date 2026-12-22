"""Nuclear reactions: channels, reactions on a parent, their branches, production reactions and rates.

* :class:`ReactionChannel` / :class:`Channel` - the general kind of a reaction, e.g. (n,2n).
* :class:`Reaction` - a channel acting on a parent nucleus, without a specific product.
* :class:`ReactionBranch` - a reaction producing one specific product.
* :class:`ProductionReaction` - every reaction on a parent that yields a given nucleus.
* :class:`ReactionRate` - the rate of any of the above in a component.

"""

from ._util import eV
from .channel import Channel, NoUniqueResidualError, ReactionChannel
from .particle import Alpha, Deutron, Electron, He3, Neutron, Particle, Photon, Positron, Proton, Triton
from .production import ProductionReaction
from .reaction import IllegalReactionCombination, Reaction, ReactionBranch, ReactionLike
from .reaction_rate import ReactionRate

jsonable = [ReactionChannel, Reaction, ReactionBranch, ProductionReaction, ReactionRate, Particle]

__all__ = [
    "Alpha",
    "Channel",
    "Deutron",
    "Electron",
    "He3",
    "IllegalReactionCombination",
    "Neutron",
    "NoUniqueResidualError",
    "Particle",
    "Photon",
    "Positron",
    "ProductionReaction",
    "Proton",
    "Reaction",
    "ReactionBranch",
    "ReactionChannel",
    "ReactionLike",
    "ReactionRate",
    "Triton",
    "eV",
    "jsonable",
]

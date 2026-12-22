"""Reaction channels: the general kind of a reaction, independent of any parent nucleus.

A channel says what comes in and what goes out, e.g. (n,2n): a neutron is absorbed and two neutrons
are emitted. Applying a channel to a parent nucleus is a :class:`reactions.reaction.Reaction`.

The :class:`Channel` enum is the catalog of known channels and the single place they are defined.

"""

from collections.abc import Mapping
from enum import Enum
from typing import Any, Self

from isotopes import ZAID, Isotope

from ._util import FrozenMap
from .particle import Alpha, Deutron, He3, Neutron, Particle, Photon, Proton, Triton

__all__ = ["Channel", "NoUniqueResidualError", "ReactionChannel"]


class NoUniqueResidualError(ValueError):
    """Raised when asking for the residual nucleus of a channel that has no single residual (e.g. fission)."""


class ReactionChannel:
    """The general kind of a reaction, e.g. "(n,2n)" or "(n,fission)".

    Parameters
    ----------
    label : str
        How the channel is written, e.g. ``(n,2n)``.
    ejectiles : Mapping[Particle, int]
        Emitted particles and how many of each are emitted per event.
    projectile : Particle
        The particle inducing the reaction.
    residual_state : int or None
        Isomeric state of the residual nucleus (0 is the ground state), or None when the channel has
        no single residual nucleus, as in fission, whose products vary.

    """

    ser_identifier = "ReactionChannel"

    def __init__(
        self,
        label: str,
        ejectiles: Mapping[Particle, int],
        projectile: Particle = Neutron,
        residual_state: int | None = 0,
    ):
        self.label = str(label)
        self.ejectiles = FrozenMap(ejectiles)
        self.projectile = projectile
        self.residual_state = residual_state
        nuclei: dict[ZAID, int] = {}
        for particle, n in self.ejectiles.items():
            if particle.zaid is not None:
                nuclei[particle.zaid] = nuclei.get(particle.zaid, 0) + n
        self.emitted_nuclei: FrozenMap[ZAID, int] = FrozenMap(nuclei)
        """Emitted particles that are nuclei, keyed by their ground-state ZAID (a proton counts as H1)."""

    def _key(self) -> tuple:
        return self.label, self.ejectiles, self.projectile, self.residual_state

    def __eq__(self, other) -> bool:
        if not isinstance(other, ReactionChannel):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash(self._key())

    def __repr__(self) -> str:
        return self.label

    __str__ = __repr__

    @property
    def has_unique_residual(self) -> bool:
        """Whether the residual nucleus follows from the particle balance (False for e.g. fission)."""
        return self.residual_state is not None

    def residual(self, parent: ZAID) -> ZAID:
        """The nucleus left behind when this channel acts on ``parent``.

        Raises
        ------
        NoUniqueResidualError
            If the channel has no single residual, as in fission.

        """
        if not self.has_unique_residual:
            raise NoUniqueResidualError(f"{self.label} has no unique residual nucleus")
        z = parent.Z + self.projectile.Z - sum(n * p.Z for p, n in self.ejectiles.items())
        a = parent.A + self.projectile.A - sum(n * p.A for p, n in self.ejectiles.items())
        return Isotope.from_zaid_with_fallback(ZAID(z, a, self.residual_state))

    def emitted(self, nucleus: ZAID) -> int:
        """How many of the given (ground-state) nucleus this channel emits per event."""
        return self.emitted_nuclei.get(nucleus, 0)

    def serialize(self) -> tuple[str, dict[str, Any]]:
        if isinstance(self, Channel):
            return self.ser_identifier, {"name": self.name}
        return self.ser_identifier, {
            "label": self.label,
            "ejectiles": [[p.serialize()[1], n] for p, n in self.ejectiles.items()],
            "projectile": self.projectile.serialize()[1],
            "residual_state": self.residual_state,
        }

    @classmethod
    def deserialize(cls: type[Self], d: dict[str, Any], **_) -> Self:
        if "name" in d:
            return Channel[d["name"]]
        return cls(
            label=d["label"],
            ejectiles={Particle.deserialize(p): n for p, n in d["ejectiles"]},
            projectile=Particle.deserialize(d["projectile"]),
            residual_state=d["residual_state"],
        )


def _unknown_outcome(label: str) -> tuple:
    """Catalog value for a channel whose products aren't determined by the channel, e.g. fission:
    no listed emitted particles and no single residual nucleus. Supply branching data instead."""
    return label, {}, Neutron, None


class Channel(ReactionChannel, Enum):
    """Catalog of known reaction channels.

    Each member is a :class:`ReactionChannel`. Values are
    ``(label, ejectiles[, projectile, residual_state])``. Channels whose outcome isn't determined
    by the channel (fission, heating, ...) are built with :func:`_unknown_outcome`.

    Examples
    --------
    >>> from isotopes import Fe56
    >>> Channel.N2N.residual(Fe56)
    Fe55
    >>> Channel.NNP.emitted(ZAID(1, 1, 0))
    1

    """

    # The members are ReactionChannels; keep the value-based equality and hashing of ReactionChannel.
    __eq__ = ReactionChannel.__eq__
    __hash__ = ReactionChannel.__hash__
    __str__ = ReactionChannel.__str__
    __repr__ = ReactionChannel.__repr__

    NElastic = ('(n,n)', {Neutron: 1})
    N2ND = ('(n,2nd)', {Neutron: 2, Deutron: 1})
    N2N = ('(n,2n)', {Neutron: 2})
    N3N = ('(n,3n)', {Neutron: 3})
    NFission = _unknown_outcome('(n,f)')
    NNAlpha = (r'(n,n\alpha)', {Neutron: 1, Alpha: 1})
    NN3Alpha = (r'(n,n3\alpha)', {Neutron: 1, Alpha: 3})
    N2NAlpha = (r'(n,2n\alpha)', {Neutron: 2, Alpha: 1})
    N3NAlpha = (r'(n,3n\alpha)', {Neutron: 3, Alpha: 1})
    NNP = ('(n,np)', {Neutron: 1, Proton: 1})
    NN2Alpha = (r'(n,n2\alpha)', {Neutron: 1, Alpha: 2})
    N2N2Alpha = (r'(n,2n2\alpha)', {Neutron: 2, Alpha: 2})
    NND = ('(n,nd)', {Neutron: 1, Deutron: 1})
    NNT = ('(n,nt)', {Neutron: 1, Triton: 1})
    NNHe3 = ('(n,nHe3)', {Neutron: 1, He3: 1})
    NND2Alpha = (r'(n,nd2\alpha)', {Neutron: 1, Deutron: 1, Alpha: 2})
    NNT2Alpha = (r'(n,nt2\alpha)', {Neutron: 1, Triton: 1, Alpha: 2})
    N4N = ('(n,4n)', {Neutron: 4})
    N2NP = ('(n,2np)', {Neutron: 2, Proton: 1})
    N3NP = ('(n,3np)', {Neutron: 3, Proton: 1})
    NN2P = ('(n,n2p)', {Neutron: 1, Proton: 2})
    NNPAlpha = (r'(n,np\alpha)', {Neutron: 1, Proton: 1, Alpha: 1})
    NGamma = (r'(n,\gamma)', {Photon: 1})
    NP = ('(n,p)', {Proton: 1})
    ND = ('(n,d)', {Deutron: 1})
    NT = ('(n,t)', {Triton: 1})
    NHe3 = ('(n,He3)', {He3: 1})
    NAlpha = (r'(n,\alpha)', {Alpha: 1})
    N2Alpha = (r'(n,2\alpha)', {Alpha: 2})
    N3Alpha = (r'(n,3\alpha)', {Alpha: 3})
    N2P = ('(n,2p)', {Proton: 2})
    NPAlpha = (r'(n,p\alpha)', {Proton: 1, Alpha: 1})
    NT2Alpha = (r'(n,t2\alpha)', {Triton: 1, Alpha: 2})
    ND2Alpha = (r'(n,d2\alpha)', {Deutron: 1, Alpha: 2})
    NPD = ('(n,pd)', {Proton: 1, Deutron: 1})
    NPT = ('(n,pt)', {Proton: 1, Triton: 1})
    NDAlpha = (r'(n,d\alpha)', {Deutron: 1, Alpha: 1})
    N5N = ('(n,5n)', {Neutron: 5})
    N6N = ('(n,6n)', {Neutron: 6})
    N2NT = ('(n,2nt)', {Neutron: 2, Triton: 1})
    N4NP = ('(n,4np)', {Neutron: 4, Proton: 1})
    N3ND = ('(n,3nd)', {Neutron: 3, Deutron: 1})
    NNDAlpha = (r'(n,nd\alpha)', {Neutron: 1, Deutron: 1, Alpha: 1})
    N2NPAlpha = (r'(n,2np\alpha)', {Neutron: 2, Proton: 1, Alpha: 1})
    N7N = ('(n,7n)', {Neutron: 7})
    N8N = ('(n,8n)', {Neutron: 8})
    N5NP = ('(n,5np)', {Neutron: 5, Proton: 1})
    N6NP = ('(n,6np)', {Neutron: 6, Proton: 1})
    N7NP = ('(n,7np)', {Neutron: 7, Proton: 1})
    N4NAlpha = (r'(n,4n\alpha)', {Neutron: 4, Alpha: 1})
    N5NAlpha = (r'(n,5n\alpha)', {Neutron: 5, Alpha: 1})
    N6NAlpha = (r'(n,6n\alpha)', {Neutron: 6, Alpha: 1})
    N7NAlpha = (r'(n,7n\alpha)', {Neutron: 7, Alpha: 1})
    N4ND = ('(n,4nd)', {Neutron: 4, Deutron: 1})
    N5ND = ('(n,5nd)', {Neutron: 5, Deutron: 1})
    N6ND = ('(n,6nd)', {Neutron: 6, Deutron: 1})
    N3NT = ('(n,3nt)', {Neutron: 3, Triton: 1})
    N4NT = ('(n,4nt)', {Neutron: 4, Triton: 1})
    N5NT = ('(n,5nt)', {Neutron: 5, Triton: 1})
    N6NT = ('(n,6nt)', {Neutron: 6, Triton: 1})
    N2NHe3 = ('(n,2nHe3)', {Neutron: 2, He3: 1})
    N3NHe3 = ('(n,3nHe3)', {Neutron: 3, He3: 1})
    N4NHe3 = ('(n,4nHe3)', {Neutron: 4, He3: 1})
    N3N2P = ('(n,3n2p)', {Neutron: 3, Proton: 2})
    N3N2Alpha = (r'(n,3n2\alpha)', {Neutron: 3, Alpha: 2})
    N3NPAlpha = (r'(n,3np\alpha)', {Neutron: 3, Proton: 1, Alpha: 1})
    NDT = ('(n,dt)', {Deutron: 1, Triton: 1})
    NNPD = ('(n,npd)', {Neutron: 1, Proton: 1, Deutron: 1})
    NNPT = ('(n,npt)', {Neutron: 1, Proton: 1, Triton: 1})
    NNDT = ('(n,ndt)', {Neutron: 1, Deutron: 1, Triton: 1})
    NNPHe3 = ('(n,npHe3)', {Neutron: 1, Proton: 1, He3: 1})
    NNDHe3 = ('(n,ndHe3)', {Neutron: 1, Deutron: 1, He3: 1})
    NNTHe3 = ('(n,ntHe3)', {Neutron: 1, Triton: 1, He3: 1})
    NNTAlpha = (r'(n,nt\alpha)', {Neutron: 1, Triton: 1, Alpha: 1})
    N2N2P = ('(n,2n2p)', {Neutron: 2, Proton: 2})
    NPHe3 = ('(n,pHe3)', {Proton: 1, He3: 1})
    NDHe3 = ('(n,dHe3)', {Deutron: 1, He3: 1})
    NHe3Alpha = (r'(n,He3\alpha)', {He3: 1, Alpha: 1})
    N4N2P = ('(n,4n2p)', {Neutron: 4, Proton: 2})
    N4N2Alpha = (r'(n,4n2\alpha)', {Neutron: 4, Alpha: 2})
    N4NPAlpha = (r'(n,4np\alpha)', {Neutron: 4, Proton: 1, Alpha: 1})
    N3P = ('(n,3p)', {Proton: 3})
    NN3P = ('(n,n3p)', {Neutron: 1, Proton: 3})
    N3N2PAlpha = (r'(n,3n2p\alpha)', {Neutron: 3, Proton: 2, Alpha: 1})
    N5N2P = ('(n,5n2p)', {Neutron: 5, Proton: 2})
    NAnything = _unknown_outcome("(n,anything)")
    NInelastic = ("(n,n')", {Neutron: 1, Photon: 1})
    NHeating = _unknown_outcome('(n,heat)')

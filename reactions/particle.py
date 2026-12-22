"""Package for particles that can induce reactions.

"""
from enum import Enum

__all__ = [
    'Alpha',
    'Deutron',
    'Electron',
    'He3',
    'Neutron',
    'Particle',
    'Photon',
    'Positron',
    'Proton',
    'Triton',
]

from typing import Any, Self

from isotopes import ZAID, Isotope


class Particle:
    """Nuclear particle concept.

    Parameters
    ----------
    charge : int
        The charge of the particle, in elementary charges (i.e, -1 for an electron).
    mass : int
        Mass of the particle. Used as its A-number.
    name : str
        Name to call the particle by.
    sign : str, optional
        Way to represent it in strings, if different from name.

    """

    ser_identifier = "Particle"

    def __init__(self, charge: int, mass: int, name: str, sign: str | None = None):
        self.Z = charge
        self.A = mass
        self._name = name
        self._representation = sign

    def __repr__(self) -> str:
        return self._representation if self._representation else self._name

    __str__ = __repr__

    @property
    def zaid(self) -> ZAID | None:
        """The ground-state nucleus this particle is (e.g. H1 for a proton), or None if it isn't a nucleus."""
        if self.A == 0 or self.Z < 0:
            return None
        return Isotope.from_zaid_with_fallback(ZAID(self.Z, self.A, 0))

    def __eq__(self: Self, other: Self) -> bool:
        """Particles only equal particles. To compare with a nucleus, use :attr:`zaid`."""
        if not isinstance(other, Particle):
            return NotImplemented
        return (self.Z, self.A, self._name, self._representation) == (
            other.Z, other.A, other._name, other._representation)

    def __hash__(self):
        return hash((self.Z, self.A, self._name, self._representation))

    def serialize(self) -> tuple[str, dict]:
        return self.ser_identifier, {"charge": self.Z, "mass": self.A, "name": self._name,
                                     "sign": self._representation}

    @classmethod
    def deserialize(cls: type[Self], d: dict[str, Any], **_) -> Self:
        """The canonical object for this particle: a named particle such as :data:`Proton` when it
        matches one, otherwise one shared instance per distinct custom particle."""
        particle = cls(**d)
        return _canonical.setdefault(particle, particle)


class NamedParticle(Particle, Enum):
    """Named enum for different reaction inducing particles.

    """

    def serialize(self) -> tuple[str, dict]:
        return Particle(*self.value).serialize()

    Photon = (0, 0, 'photon', r'$\gamma$')
    Neutron = (0, 1, 'neutron', 'n')
    Proton = (1, 1, 'proton', 'p')
    Deutron = (1, 2, 'Deutron', 'd')
    Triton = (1, 3, 'triton', 't')
    Electron = (-1, 0, 'electron', r'$e^-$')
    Positron = (1, 0, 'positron', r'$e^+$')
    He3 = (2, 3, 'helium-3', r'$^{3}He$')
    Alpha = (2, 4, 'alpha', r'$\alpha$')


_canonical: dict[Particle, Particle] = {p: p for p in NamedParticle}
"""Deserialized particles, by value, so equal particles are one object. Seeded with the named particles."""

Photon = NamedParticle.Photon
Neutron = NamedParticle.Neutron
Proton = NamedParticle.Proton
Deutron = NamedParticle.Deutron
Triton = NamedParticle.Triton
Electron = NamedParticle.Electron
Positron = NamedParticle.Positron
He3 = NamedParticle.He3
Alpha = NamedParticle.Alpha

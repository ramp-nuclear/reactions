"""Module for defining common ways to report reaction rates.

"""
from collections.abc import Iterator
from typing import Any, Self

import numpy as np
from isotopes import ZAID
from ramp_core.serializable import Serializable, deserialize_default

from ._util import eV
from .reaction import ReactionLike

PerSecondCm3 = float

__all__ = ['ReactionRate']


class ReactionRate:
    """The rate of a reaction in a component.

    Parameters
    ----------
    component : str
        Structural name for the component this reaction happens in.
    reaction : ReactionLike
        The reaction measured.
    mean : float
        Average reaction rate in the component, in 1/(s*cm^3).
    std : float
        Absolute error of the mean. For now, best assumed to be a 1-sigma standard deviation of a
        normally distributed result.

    """

    ser_identifier = "ReactionRate"

    def __init__(self, component: str, reaction: ReactionLike, mean: PerSecondCm3, std: PerSecondCm3):
        self.component = component
        self.reaction = reaction
        self.mean = mean
        self.std = std

    def __eq__(self, other: "ReactionRate"):
        if not isinstance(other, ReactionRate):
            return NotImplemented
        return all((self.component == other.component,
                    self.reaction == other.reaction,
                    np.isclose(self.mean, other.mean, rtol=1e-10, atol=1e-14),
                    np.isclose(self.std, other.std, rtol=1e-10, atol=1e-14),
                    ))

    def __repr__(self) -> str:
        return f"ReactionRate({self.component!r}, {self.reaction}, {self.mean}, {self.std})"

    @property
    def parent(self) -> ZAID:
        """The parent nucleus of the reaction."""
        return self.reaction.parent

    @property
    def product(self) -> ZAID:
        """The product of the reaction.

        Raises
        ------
        AttributeError
            If the reaction has no single product (a :class:`reactions.reaction.Reaction`).

        """
        return self.reaction.product

    @property
    def label(self) -> str:
        """How the reaction kind is written, e.g. ``(n,2n)``."""
        return self.reaction.label

    @property
    def nu(self) -> float:
        """Mean number of neutrons emitted per event."""
        return self.reaction.nu

    @property
    def energy(self) -> eV:
        """Energy released per event, in eV."""
        return self.reaction.energy

    def expand(self) -> Iterator["ReactionRate"]:
        """This rate split into one rate per product of the reaction.

        Each yielded rate is of ``reaction.branch(product)``, scaled by the product's amount, so it is
        the production rate of that product from the parent. A rate of a branch or of a production
        reaction yields itself, and a reaction with no products yields nothing.

        """
        for product, amount in self.reaction.products().items():
            yield ReactionRate(self.component, self.reaction.branch(product), self.mean * amount, self.std * amount)

    def __mul__(self, other: float):
        if not isinstance(other, float):
            return NotImplemented
        return ReactionRate(self.component, self.reaction, self.mean * other, self.std * other)

    def serialize(self) -> tuple[str, dict[str, Any]]:
        return self.ser_identifier, {"component": self.component,
                                     "reaction": self.reaction.serialize(),
                                     "mean": self.mean,
                                     "std": self.std}

    @classmethod
    def deserialize(cls: type[Self], d: dict[str, Any], *,
                    supported: dict[str, type[Serializable]]) -> Self:
        return cls(component=d["component"],
                   reaction=deserialize_default(d["reaction"], supported=supported),
                   mean=d["mean"],
                   std=d["std"])

# Reactions
Welcome to the Reactions package! This package defines a core concept of nuclear reactions, where isotopes transmute into other isotopes by absorbing or emitting particles.

This package is used to define what are mostly data classes, that contain nuclear information about these reactions, such as how much energy is released when they occur or the information about emitted particles.

## Concepts

| Class | What it is | Example |
|---|---|---|
| `ReactionChannel` / `Channel` | The general kind of a reaction, independent of any parent | `Channel.N2N`, `Channel.NFission` |
| `Reaction` | A channel acting on a parent, with energy, nu and (optional) branching data | `Reaction(U235, Channel.NFission, branching={I135: 0.06})` |
| `ReactionBranch` | A reaction producing one specific product | `reaction.branch(I135)` |
| `ProductionReaction` | Everything on a parent that yields a given nucleus | `ProductionReaction(Fe56, H1)` |
| `ReactionRate` | The rate of any of the above in a component | `ReactionRate("fuel", reaction, mean, std)` |

```python
from isotopes import U235, I135, Xe135
from reactions import Channel, Reaction, ReactionRate

fission = Reaction(U235, Channel.NFission, branching={I135: 0.06, Xe135: 0.002}, energy=200e6, nu=2.43)
rate = ReactionRate("fuel", fission, 100.0, 1.0)  # e.g. from a transport code tally
for product_rate in rate.expand():
    print(product_rate.parent, product_rate.product, product_rate.mean)  # U235 I135 6.0, U235 Xe135 0.2
```

Branching values are kept exactly as given; they don't have to sum to 1. Creating an equal reaction
again returns the existing object, so millions of rates on the same reaction share one object.

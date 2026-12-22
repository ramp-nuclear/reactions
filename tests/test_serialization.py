import json
from collections import Counter

import hypothesis.strategies as st
from hypothesis import given, settings
from isotopes import ZAID
from ramp_core import RampJSONDecoder, RampJSONEncoder

from reactions import (
    Channel,
    Neutron,
    Particle,
    ProductionReaction,
    Proton,
    Reaction,
    ReactionBranch,
    ReactionChannel,
    ReactionRate,
    jsonable,
)

zaids = st.tuples(
    st.integers(min_value=0, max_value=100),
    st.integers(min_value=0, max_value=100),
    st.integers(min_value=0, max_value=3),
).map(lambda x: ZAID(x[0], x[1], x[2]))
branches = st.dictionaries(zaids, st.floats(min_value=1e-10, max_value=2.0))
particles = st.builds(Particle, st.integers(min_value=0, max_value=4), st.integers(min_value=0, max_value=4), st.text())
custom_channels = st.builds(
    ReactionChannel,
    st.text(),
    st.dictionaries(particles, st.integers(min_value=1, max_value=3)),
    particles,
    st.none() | st.integers(min_value=0, max_value=3),
)
channels = st.sampled_from(list(Channel)) | custom_channels
reac = st.builds(Reaction, zaids, channels, branching=branches, energy=st.floats(0, 1e9), nu=st.floats(0, 4))
branch = reac.flatmap(lambda r: st.sampled_from(sorted(r.branching)).map(r.branch) if r.branching
                      else zaids.map(r.branch))
preac = st.builds(ProductionReaction, zaids, zaids, particles)
rates = st.builds(
    ReactionRate,
    st.text(),
    st.one_of(reac, branch, preac),
    st.floats(min_value=0, max_value=100),
    st.floats(min_value=0, max_value=1),
)

strats = {
    Reaction: reac,
    ReactionBranch: branch,
    ReactionChannel: channels,
    ProductionReaction: preac,
    ReactionRate: rates,
    Particle: particles,
}


def test_no_two_identifiers_the_same():
    c = dict(Counter([c.ser_identifier for c in jsonable]))
    assert set(c.values()) == {1}, c


def test_strat_for_all_supported():
    assert set(strats) == set(jsonable)


RampJSONDecoder.supported = {c.ser_identifier: c for c in jsonable}


def _test_ser_deser(x):
    s = json.dumps(x, cls=RampJSONEncoder)
    try:
        v = json.loads(s, cls=RampJSONDecoder)
    except (RuntimeError, TypeError):
        print(s)
        raise
    assert x == v, (x, v, s)


for cls, strat in strats.items():
    globals()[f"test_ser_deser_{cls.__name__}"] = settings(deadline=None)(given(strat)(_test_ser_deser))


def _json_round_trip(channel: ReactionChannel) -> ReactionChannel:
    return ReactionChannel.deserialize(json.loads(json.dumps(channel.serialize()[1])))


def test_deserialized_channels_share_the_named_particle_objects():
    """5000 custom channels emitting protons must not come back holding 5000 proton copies."""
    channels = [_json_round_trip(ReactionChannel(f"(n,p){i}", {Proton: 1})) for i in range(5000)]
    assert all(next(iter(c.ejectiles)) is Proton for c in channels)
    assert all(c.projectile is Neutron for c in channels)


def test_deserialized_custom_particles_are_shared():
    muon = Particle(-1, 0, "muon", "mu")
    first, second = (_json_round_trip(ReactionChannel(f"(n,mu){i}", {muon: 1})) for i in range(2))
    assert next(iter(first.ejectiles)) is next(iter(second.ejectiles))

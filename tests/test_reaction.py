import gc
import pickle

import hypothesis.strategies as st
import pytest
from hypothesis import HealthCheck, given, settings
from isotopes import H1, H2, I135, U235, ZAID, Al27, Fe55, Fe56, Fe57, He4, Isotope, Mn55, Na24, Xe135

from reactions import (
    Channel,
    IllegalReactionCombination,
    Neutron,
    NoUniqueResidualError,
    ProductionReaction,
    Reaction,
    ReactionBranch,
    ReactionChannel,
    ReactionLike,
    ReactionRate,
)

NEUTRON = ZAID(0, 1, 0)


def gen_iso(z, a, m) -> Isotope | None:
    try:
        return Isotope(z, a, m)
    except ValueError:
        return None


isos = st.builds(gen_iso, st.integers(1, 92), st.integers(1, 238), st.integers(0, 2)).filter(lambda x: x is not None)
reactions = st.builds(
    Reaction,
    isos,
    st.sampled_from(list(Channel)),
    branching=st.dictionaries(isos, st.floats(1e-6, 2)),
    nu=st.floats(0, 4),
    energy=st.floats(1, 10),
    energy_err=st.floats(1, 10),
)


# --- Reuse of equal objects -------------------------------------------------------------------


@settings(suppress_health_check=[HealthCheck.filter_too_much])
@given(reactions)
def test_equal_reactions_are_the_same_object(reac: Reaction):
    again = Reaction(reac.parent, reac.channel, branching=dict(reac.branching), nu=reac.nu,
                     energy=reac.energy, energy_err=reac.energy_err)
    assert again is reac


@settings(suppress_health_check=[HealthCheck.filter_too_much])
@given(reactions, reactions)
def test_different_reactions_are_not_equal(r1: Reaction, r2: Reaction):
    assert (r1 is r2) or r1 != r2


def test_many_rates_share_few_reaction_objects():
    rates = [ReactionRate("c", Reaction(U235, Channel.NFission, branching={I135: 0.06}), 1.0, 0.1)
             for _ in range(100_000)]
    assert len({id(r.reaction) for r in rates}) == 1


def test_callers_dict_cannot_change_a_shared_reaction():
    d = {I135: 0.06}
    r = Reaction(U235, Channel.NFission, branching=d)
    d[I135] = 1.0
    d[Xe135] = 1.0
    Reaction(U235, Channel.NFission, branching={I135: 0.06})
    assert dict(r.branching) == {I135: 0.06}


@pytest.mark.parametrize("obj", [
    Reaction(U235, Channel.NFission, branching={I135: 0.06}, energy=200e6),
    Reaction(U235, Channel.NFission, branching={I135: 0.06}, energy=200e6).branch(I135),
    ProductionReaction(Fe56, H1),
])
def test_pickling_returns_the_same_object(obj):
    assert pickle.loads(pickle.dumps(obj)) is obj


def test_reuse_does_not_leak_through_gc():
    gc.collect()
    assert Reaction(H1, Channel.NGamma) is Reaction(H1, Channel.NGamma)


# --- Branching --------------------------------------------------------------------------------


def test_branching_values_are_kept_as_given():
    yields = {I135: 1.3, Xe135: 0.7}  # sums to 2, like fission yields
    r = Reaction(U235, Channel.NFission, branching=yields)
    assert dict(r.branching) == yields
    assert dict(r.products()) == yields


def test_products_come_from_branching():
    r = Reaction(U235, Channel.NFission, branching={I135: 0.06})
    assert r.products()[I135] == 0.06


def test_given_branching_excludes_emitted_particles():
    """Only the supplied branching counts: the proton of (n,np) isn't added on top."""
    r = Reaction(Fe56, Channel.NNP, branching={Mn55: 1.0})
    assert dict(r.products()) == {Mn55: 1.0}
    assert ProductionReaction(Fe56, H1).yield_of(r) == 0


@pytest.mark.parametrize(("reaction", "expected"), [
    (Reaction(Fe56, Channel.NGamma), {Fe57: 1}),
    (Reaction(Al27, Channel.NAlpha), {Na24: 1, He4: 1}),
    (Reaction(U235, Channel.NFission), {}),
])
def test_products_without_branching(reaction, expected):
    assert dict(reaction.products()) == expected


def test_products_of_branch_and_production_are_their_product():
    branch = Reaction(U235, Channel.NFission, branching={I135: 0.06}).branch(I135)
    assert dict(branch.products()) == {I135: 1.0}
    assert dict(ProductionReaction(Fe56, H1).products()) == {H1: 1.0}


def test_branch_product_must_be_in_branching_data():
    with pytest.raises(IllegalReactionCombination):
        Reaction(U235, Channel.NFission, branching={I135: 0.06}).branch(Xe135)


def test_branch_without_branching_data_can_have_any_product():
    sink = ZAID(0, 0, 0)
    b = ReactionBranch(Reaction(H1, Channel.NGamma), sink)
    assert b.product is sink


@pytest.mark.parametrize("definition", [
    Reaction(U235, Channel.NFission, branching={I135: 0.06}).branch(I135),
    ProductionReaction(U235, I135),
])
def test_branch_of_single_product_definitions(definition):
    assert definition.branch(I135) is definition
    with pytest.raises(IllegalReactionCombination):
        definition.branch(Xe135)


# --- Channels ---------------------------------------------------------------------------------


def test_residual_is_computed_from_particle_balance():
    assert Channel.NGamma.residual(H1) == H2
    assert Channel.N2N.residual(Fe56) == ZAID(26, 55, 0)


@pytest.mark.parametrize("channel", [Channel.NFission, Channel.NAnything, Channel.NHeating])
def test_channels_without_unique_residual_refuse(channel):
    assert channel.residual_state is None
    assert not channel.has_unique_residual
    with pytest.raises(NoUniqueResidualError):
        channel.residual(U235)


@pytest.mark.parametrize("channel", list(Channel))
def test_every_channel_is_neutron_induced_and_has_a_label(channel):
    assert channel.projectile.zaid == NEUTRON
    assert channel.label.startswith("(n,")


# --- Production reactions ---------------------------------------------------------------------


@pytest.mark.parametrize(("parent", "product", "reaction", "expected"), [
    (Fe56, H1, Reaction(Fe56, Channel.NNP), 1),
    (Fe56, H1, Reaction(Fe56, Channel.N2P), 2),
    (Fe56, NEUTRON, Reaction(Fe56, Channel.N3N), 3),
    (Fe56, ZAID(26, 57, 0), Reaction(Fe56, Channel.NGamma), 1),
    (U235, I135, Reaction(U235, Channel.NFission, branching={I135: 0.06}), 0.06),
    (U235, I135, Reaction(U235, Channel.NFission), 0),
    (Fe56, H1, Reaction(Fe56, Channel.N2N), 0),
])
def test_production_yield_for_specific_examples(parent, product, reaction, expected):
    prod = ProductionReaction(parent, product)
    assert prod.yield_of(reaction) == pytest.approx(expected)
    assert prod.includes(reaction) == (expected > 0)


def test_production_yield_of_branch_counts_only_its_product():
    r = Reaction(U235, Channel.NFission, branching={I135: 0.06, Xe135: 0.002})
    assert ProductionReaction(U235, I135).yield_of(r.branch(I135)) == 1
    assert ProductionReaction(U235, I135).yield_of(r.branch(Xe135)) == 0


def test_includes_is_false_for_another_parent():
    assert not ProductionReaction(Fe56, H1).includes(Reaction(U235, Channel.NNP))


def test_yield_of_custom_channel():
    """A channel that isn't in the Channel catalog should work like a catalog one."""
    custom_n2n = ReactionChannel("(n,2n)", {Neutron: 2})
    assert ProductionReaction(Fe56, Fe55).yield_of(custom_n2n) == 1


def test_expanded_rates_give_production_without_double_counting():
    """100 fissions/s with an I135 yield of 0.06 produce 6 I135/s, however the rate is split into branches."""
    rate = ReactionRate("c", Reaction(U235, Channel.NFission, branching={I135: 0.06}), 100.0, 1.0)
    production = ProductionReaction(U235, I135)
    total = sum(branch_rate.mean * production.yield_of(branch_rate.reaction) for branch_rate in rate.expand())
    assert total == pytest.approx(6.0)


def test_expand_fission_with_branching_into_scaled_branch_rates():
    r = Reaction(U235, Channel.NFission, branching={I135: 0.06, Xe135: 0.002})
    expanded = {x.reaction: (x.mean, x.std) for x in ReactionRate("c", r, 100.0, 10.0).expand()}
    assert expanded == {r.branch(I135): pytest.approx((6.0, 0.6)), r.branch(Xe135): pytest.approx((0.2, 0.02))}


def test_expand_without_branching_gives_residual_and_emitted_nuclei():
    r = Reaction(Al27, Channel.NAlpha)
    expanded = {x.product: x.mean for x in ReactionRate("c", r, 10.0, 1.0).expand()}
    assert expanded == {Na24: 10.0, He4: 10.0}


@pytest.mark.parametrize("definition", [
    Reaction(U235, Channel.NFission, branching={I135: 0.06}).branch(I135),
    ProductionReaction(Fe56, H1),
])
def test_expand_of_branch_or_production_rate_is_itself(definition):
    rate = ReactionRate("c", definition, 5.0, 0.5)
    assert list(rate.expand()) == [rate]


def test_expand_of_fission_without_branching_is_empty():
    assert list(ReactionRate("c", Reaction(U235, Channel.NFission), 5.0, 0.5).expand()) == []


def test_emitted_nuclei_are_keyed_by_zaid():
    assert dict(Channel.NNP.emitted_nuclei) == {H1: 1, NEUTRON: 1}
    assert dict(Channel.NGamma.emitted_nuclei) == {}


# --- Common interface -------------------------------------------------------------------------


def test_all_reaction_kinds_follow_the_protocol():
    r = Reaction(U235, Channel.NFission, branching={I135: 0.06})
    for obj in (r, r.branch(I135), ProductionReaction(U235, I135)):
        assert isinstance(obj, ReactionLike)


def test_ordinary_channel_has_ground_state_residual():
    assert Channel.N2N.residual_state == 0
    assert Channel.N2N.has_unique_residual

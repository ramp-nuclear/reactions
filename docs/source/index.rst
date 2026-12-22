.. Reactions documentation master file, created by
   sphinx-quickstart on Thu Nov 14 14:03:45 2024.
   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.

Welcome to Reactions's documentation!
=====================================

This package is used to define nuclear reactions, which are data objects that
contain information about nuclear reactions, such as fission, (n,2n) and so
on.

This package provides four concepts, each with one responsibility:

* A **channel** (:class:`~reactions.channel.ReactionChannel`, catalogued in
  :class:`~reactions.channel.Channel`) is the general kind of a reaction, such
  as (n,2n) or fission, independent of any parent.
* A **reaction** (:class:`~reactions.reaction.Reaction`) is a channel acting on
  a given parent, such as U235(n,f), with its energy, neutron yield and any
  known branching data. It has no single product.
* A **branch** (:class:`~reactions.reaction.ReactionBranch`) is a reaction
  producing one specific product, such as U235(n,f)I135.
* A **production reaction** (:class:`~reactions.production.ProductionReaction`)
  is everything on a parent that yields a given nucleus, such as all
  proton-producing reactions on Fe56.

Equal objects are always the same object, so they are cheap to create
repeatedly.

If you are looking at this package for anything except to import its classes
with information you can supply from elsewhere, then you are going beyond
what we expect this package to be used for.
We will still gladly help! Contact us by email if you need any assistance.

Installation
------------
Installation is currently available through pip, and we're working on a conda
version as we speak (proverbially).


.. toctree::
   :hidden:
   :maxdepth: 2

   reactions
   tests

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`

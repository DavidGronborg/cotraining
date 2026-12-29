"""Account deletion (W10, wp9-erasure-export-retention; AC-9.2, ADR-05).

Two phases. The request (``commands.ErasureService``, ``DELETE /v1/me``, as ``ct_api``) leaves
every open pact and erases the user's blobs, then records the request, revokes every refresh
token and deletes the devices; from then on every authenticated route refuses the user. The
completion (``tick.ErasureTick``, the tick, as ``ct_erasure``) anonymises the events and the
projections in one transaction, unless a legal hold or a pact still open defers it.
``model.PERSONAL_DATA_MAP`` names how every user-referencing or free-text column is handled; a
database test fails on a column it does not name.
"""

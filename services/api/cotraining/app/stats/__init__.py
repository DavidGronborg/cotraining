"""The game projections (W7, wp6-projections-stats-api; SPEC WP6, AC-6.4, AC-6.6, AC-6.7).

``mapper`` turns a stored domain event into a game fact; ``projector`` is ``run_command``'s hook,
which stores the fact and rebuilds the pact's XP entries and badges in the command's transaction;
``replay`` rebuilds every row from the event store through the same functions; ``service`` holds
``StatsService``, the member reads (stats, weekly recap, forfeit ledger) and the creditor's settle.
Nothing here imports ``service`` at package import, so ``cotraining.app.events`` can import the
hook.
"""

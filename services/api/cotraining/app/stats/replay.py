"""The replay: rebuild every projection row from the event store (W7; SPEC AC-6.6).

``replay_projections`` empties ``game_facts``, ``xp_entries`` and ``badge_awards``, maps every
stored event, in ``seq`` order, through the mapper the live hook uses, inserts the facts and
rebuilds each pact and each user the facts name with the live hook's ``rebuild_pact`` and
``rebuild_user``. The folds are pure and order-independent, so the rows equal what the live hook
left; ``tests/app/test_stats_projection.py`` and ``tests/db/test_stats_events.py`` compare them.

It runs in one unit of work as the owner or admin login, never as an app role: no app role reads
the payloads of ``domain_events`` (W2 decision 3), and only the owner empties ``game_facts``. The
SQL event reader is ``cotraining.adapters.db.stats.read_events_for_replay``; the command is in
``services/api/AGENTS.md`` ("Stats and projections").

Live writers (round 3, F-m3): the replay takes ``stats.lock_replay`` (an exclusive advisory
transaction lock) before it reads the events, and every live projection writer takes the same
lock shared (``stats.lock_projection``, in ``apply_event``) before the pact lock. So the replay
waits for the live commands already projecting to commit, and its read then sees their events;
a live command that reaches its projection later waits until the replay commits and then adds
its fact to the rebuilt rows. No fact commits between the read and the clear. The lock has no
timeout: a live command waits for the whole replay. Lock order everywhere: the replay lock, then
the pact, then the user.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass

from cotraining.app.ports import UnitOfWork
from cotraining.app.stats.mapper import StoredEvent
from cotraining.app.stats.projector import fact_for, rebuild_pact, rebuild_user, users_of


@dataclass(frozen=True, slots=True)
class ReplayCounts:
    """What one replay read and rebuilt."""

    events: int
    facts: int
    pacts: int
    users: int


async def replay_projections(
    uow: UnitOfWork, read_events: Callable[[], Awaitable[Iterable[StoredEvent]]]
) -> ReplayCounts:
    """Rebuild the three projection tables, in ``uow``, from the events ``read_events`` returns
    (applied in ``seq`` order). ``read_events`` is called once, under the replay lock, so it must
    read in ``uow``'s transaction (``read_events_for_replay(uow.connection)``).

    The caller commits ``uow``."""
    stats = uow.stats
    await stats.lock_replay()
    events = await read_events()
    await stats.clear()
    read = 0
    facts = 0
    pacts: set[str] = set()
    users: set[str] = set()
    for event in sorted(events, key=lambda e: e.seq):
        read += 1
        fact = await fact_for(uow, event)
        if fact is None:
            continue
        if await stats.insert_fact(fact):
            facts += 1
        pacts.add(fact.pact_id)
        users.update(users_of(fact))
    for pact_id in sorted(pacts):
        await stats.lock_pact(pact_id)
        await rebuild_pact(stats, pact_id)
    for user_id in sorted(users):
        await rebuild_user(stats, user_id)
    return ReplayCounts(events=read, facts=facts, pacts=len(pacts), users=len(users))

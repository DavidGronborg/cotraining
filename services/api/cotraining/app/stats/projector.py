"""The projection hook and the per-pact rebuild (W7, wp6-projections-stats-api; AC-6.6, AC-X2, X3).

``run_command`` calls ``project`` after it appends the command's one event and before it commits,
so a fact and the rows derived from it commit or roll back with their event (AC-X2), and a
projection error rolls the command back. An event no fold reads is a no-op.

For a mapped event (``cotraining.app.stats.mapper``) the hook takes the pact's advisory lock,
inserts the fact keyed by the event's ``seq`` and, only when the fact is new, rebuilds the pact:
its ``xp_entries`` from ``fold_xp`` and its pact-owned ``badge_awards`` from ``fold_badges``, over
every fact of the pact; then, for each user the fact names (owner, verifier), that user's
user-owned badges over the facts they own or verified in any pact, under the user's lock. The
rows are replaced whole, so applying an event twice changes nothing (AC-X3), and since the folds
are order- and duplicate-independent, the rows are the same whatever order the facts arrived in.
``replay`` rebuilds the same rows through the same functions.

The advisory locks serialise two commands rebuilding one pact or one user: the second waits, then
reads the first one's committed fact. A row lock cannot do it: ``ct_jobs`` holds no UPDATE on
``pacts``. Locks are taken pact first, then users in id order, so two rebuilds never wait on each
other in a cycle.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from cotraining.app.ports import StatsStore, UnitOfWork
from cotraining.app.stats.mapper import MAPPED, Needs, StoredEvent, map_event, session_id_of
from cotraining.domain.badges import BadgeAward, BadgeOwner, fold_badges
from cotraining.domain.game_facts import GameFact, SessionMissedFact, SessionVerifiedFact
from cotraining.domain.planned_session import SessionStatus
from cotraining.domain.xp import fold_xp

if TYPE_CHECKING:
    from cotraining.app.events import NewEvent


_RESCUED = SessionStatus.RESCUED.value


def _week_id_of(event: StoredEvent) -> UUID | None:
    value = event.payload.get("week_id")
    if not isinstance(value, str):
        return None
    try:
        return UUID(value)
    except ValueError:
        return None


def _award_order(award: BadgeAward) -> tuple[str, str, str]:
    return (award.owner_kind.value, award.owner_id, award.badge.value)


def users_of(fact: GameFact) -> list[str]:
    """The users whose user-owned badges the fact can change, in id order."""
    match fact:
        case SessionVerifiedFact():
            found = {fact.owner_id}
            if fact.verifier_id is not None:
                found.add(fact.verifier_id)
            return sorted(found)
        case SessionMissedFact():
            return [fact.owner_id]
        case _:
            return []


async def fact_for(uow: UnitOfWork, event: StoredEvent) -> GameFact | None:
    """The event's fact, joining the session, week or pact rows it names in this unit.

    A closed week's rescued count is its planned sessions now ``rescued`` (never a rescue row,
    which ``PlanningStore.sessions`` does not return): the count its close tallied."""
    needs = MAPPED.get(event.type)
    if needs is None:
        return None
    if needs is Needs.SESSION:
        session_id = session_id_of(event)
        session = None if session_id is None else await uow.planning.session(session_id)
        return map_event(event, session=session)
    if needs is Needs.WEEK:
        week_id = _week_id_of(event)
        if week_id is None:
            return map_event(event)
        sessions = await uow.planning.sessions(week_id)
        return map_event(event, rescued=sum(1 for s in sessions if s.status == _RESCUED))
    if needs is Needs.PACT and event.pact_id is not None:
        pact = await uow.pacts.get_pact(event.pact_id)
        return map_event(event, length_weeks=None if pact is None else pact.length_weeks)
    return map_event(event)


async def rebuild_pact(stats: StatsStore, pact_id: str) -> None:
    """Replace the pact's XP entries and pact-owned badges with the folds over its facts.

    The caller holds the pact's lock (``stats.lock_pact``)."""
    facts = await stats.facts_for_pact(pact_id)
    pact_xp = fold_xp(facts, stats.settings).get(pact_id)
    await stats.replace_xp(pact_id, () if pact_xp is None else pact_xp.entries)
    awards = [
        a
        for a in fold_badges(facts, stats.settings)
        if a.owner_kind is BadgeOwner.PACT and a.owner_id == pact_id
    ]
    await stats.replace_pact_badges(pact_id, sorted(awards, key=_award_order))


async def rebuild_user(stats: StatsStore, user_id: str) -> None:
    """Replace the user's user-owned badges with the fold over the facts they own or verified."""
    await stats.lock_user(user_id)
    facts = await stats.facts_for_user(user_id)
    awards = [
        a
        for a in fold_badges(facts, stats.settings)
        if a.owner_kind is BadgeOwner.USER and a.owner_id == user_id
    ]
    await stats.replace_user_badges(user_id, sorted(awards, key=_award_order))


async def apply_event(uow: UnitOfWork, event: StoredEvent) -> bool:
    """Project one stored event; true when it added a fact."""
    fact = await fact_for(uow, event)
    if fact is None:
        return False
    stats = uow.stats
    await stats.lock_projection()  # shared: holds off a replay between its read and clear
    await stats.lock_pact(fact.pact_id)
    if not await stats.insert_fact(fact):
        return False  # applied before: the rows already hold it (AC-X3)
    await rebuild_pact(stats, fact.pact_id)
    for user_id in users_of(fact):
        await rebuild_user(stats, user_id)
    return True


async def project(uow: UnitOfWork, event: NewEvent, seq: int, occurred_at: datetime) -> None:
    """``run_command``'s hook: project the command's event in its transaction."""
    if event.type not in MAPPED:
        return
    stored = StoredEvent(
        seq=seq,
        type=event.type,
        pact_id=event.pact_id,
        payload=event.payload,
        occurred_at=occurred_at,
    )
    await apply_event(uow, stored)

"""Push copy: the da/en catalogue for every notification trigger and its rotation (AC-7.2, AC-X4).

One entry per trigger of the Brief's Notifications table as amended by SPEC section 6A. Each
entry names its one action and holds three variants per language; every variant names the
partner by the ``{partner}`` placeholder exactly once and closes with the action's label.
``variant`` rotates through them from an index the caller supplies; ``render`` fills in the
partner's first name. Push text carries no chat body, no snap and no URL (PATTERNS 11).

Copy only, no sending (cotraining-D6): recipients, timing, quiet hours and the outbox belong to
W16 ``wp7-triggers-nudges``. cotraining-D8: SPEC 6A and the wave plan name no manual check-in
trigger, so none is here; ``session_finished`` serves a manual check-in too.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Literal

__all__ = [
    "ACTION_LABELS",
    "CATALOGUE",
    "Action",
    "Lang",
    "Trigger",
    "TriggerCopy",
    "render",
    "variant",
]

Lang = Literal["da", "en"]

PARTNER = "{partner}"


class Trigger(StrEnum):
    """One push message, keyed by what happened. The comment names the recipient."""

    plan_not_set = "plan_not_set"  # Self
    plan_locked = "plan_locked"  # Both
    slot_starting = "slot_starting"  # Self
    partner_due = "partner_due"  # Partner
    session_started = "session_started"  # Partner (6A, replaces "On my way")
    snap_now = "snap_now"  # Self, app in background (6A)
    partner_live_snap = "partner_live_snap"  # Partner (6A)
    session_finished = "session_finished"  # Partner (6A, replaces "Proof submitted")
    verification_pending = "verification_pending"  # Verifier
    proof_approved = "proof_approved"  # Owner
    proof_disputed = "proof_disputed"  # Owner
    slot_overdue = "slot_overdue"  # Partner
    day_ending = "day_ending"  # Self
    session_missed = "session_missed"  # Both
    rescue_expiring = "rescue_expiring"  # Partner
    week_closed = "week_closed"  # Both
    nudge = "nudge"  # Recipient
    call_out = "call_out"  # Recipient
    chat_message = "chat_message"  # Recipient (6A, replaces "comment")
    reaction = "reaction"  # Recipient


class Action(StrEnum):
    """The closed set of push actions; each push carries exactly one."""

    plan_week = "plan_week"
    view_week = "view_week"
    start_session = "start_session"
    nudge = "nudge"
    react = "react"
    snap_now = "snap_now"
    verify = "verify"
    view = "view"
    call_out = "call_out"
    prove_it = "prove_it"
    rescue = "rescue"
    week_recap = "week_recap"
    open_chat = "open_chat"


ACTION_LABELS: Mapping[Action, Mapping[Lang, str]] = MappingProxyType(
    {
        Action.plan_week: MappingProxyType({"en": "Plan week", "da": "Planlæg ugen"}),
        Action.view_week: MappingProxyType({"en": "View week", "da": "Se ugen"}),
        Action.start_session: MappingProxyType({"en": "Start session", "da": "Start passet"}),
        Action.nudge: MappingProxyType({"en": "Nudge", "da": "Giv et skub"}),
        Action.react: MappingProxyType({"en": "React", "da": "Reagér"}),
        Action.snap_now: MappingProxyType({"en": "Snap now", "da": "Snap nu"}),
        Action.verify: MappingProxyType({"en": "Verify", "da": "Godkend"}),
        Action.view: MappingProxyType({"en": "View", "da": "Se svaret"}),
        Action.call_out: MappingProxyType({"en": "Call out", "da": "Kald op"}),
        Action.prove_it: MappingProxyType({"en": "Prove it", "da": "Vis det"}),
        Action.rescue: MappingProxyType({"en": "Rescue", "da": "Red passet"}),
        Action.week_recap: MappingProxyType({"en": "Week recap", "da": "Se ugen samlet"}),
        Action.open_chat: MappingProxyType({"en": "Open chat", "da": "Åbn chatten"}),
    }
)


@dataclass(frozen=True, slots=True)
class TriggerCopy:
    """A trigger's one action and its three variants per language."""

    action: Action
    variants: Mapping[Lang, tuple[str, str, str]]

    def __post_init__(self) -> None:
        # Read-only inside as well as outside: a caller cannot swap a language's variants.
        object.__setattr__(self, "variants", MappingProxyType(dict(self.variants)))


CATALOGUE: Mapping[Trigger, TriggerCopy] = MappingProxyType(
    {
        Trigger.plan_not_set: TriggerCopy(
            Action.plan_week,
            {
                "da": (
                    "{partner} venter på din plan for ugen. Planlæg ugen.",
                    "Din uge er stadig tom, og {partner} vil gerne træne med dig. Planlæg ugen.",
                    "Vælg dine pas, så {partner} ved, hvornår du er klar. Planlæg ugen.",
                ),
                "en": (
                    "{partner} is waiting on your plan for the week. Plan week.",
                    "Your week is still blank, and {partner} wants to train with you. Plan week.",
                    "Pick your sessions so {partner} knows when to count on you. Plan week.",
                ),
            },
        ),
        Trigger.plan_locked: TriggerCopy(
            Action.view_week,
            {
                "da": (
                    "Ugen er låst for dig og {partner}. Se ugen.",
                    "Du og {partner} har begge en plan for ugen. Se ugen.",
                    "Planerne er sat. Se hvad {partner} har lagt ind. Se ugen.",
                ),
                "en": (
                    "The week is locked for you and {partner}. View week.",
                    "You and {partner} both have a plan for the week. View week.",
                    "Plans are set. See what {partner} has lined up. View week.",
                ),
            },
        ),
        Trigger.slot_starting: TriggerCopy(
            Action.start_session,
            {
                "da": (
                    "Dit pas starter snart. {partner} kan se, når du går i gang. Start passet.",
                    "Snart tid. Vis {partner}, at du er klar. Start passet.",
                    "{partner} regner med dig i dag. Gør dig klar. Start passet.",
                ),
                "en": (
                    "Your session starts soon. {partner} will see when you begin. Start session.",
                    "Almost time. Show {partner} you are ready. Start session.",
                    "{partner} is counting on you today. Get ready. Start session.",
                ),
            },
        ),
        Trigger.partner_due: TriggerCopy(
            Action.nudge,
            {
                "da": (
                    "{partner} skal i gang med et pas nu. Giv et skub.",
                    "Det er tid til, at {partner} træner. Giv et skub.",
                    "{partner} har et pas lige nu. Lidt opbakning hjælper. Giv et skub.",
                ),
                "en": (
                    "{partner} is due to start a session now. A little push helps. Nudge.",
                    "It's time for {partner} to train. Send some encouragement. Nudge.",
                    "{partner}'s session is due. Show you're in this together. Nudge.",
                ),
            },
        ),
        Trigger.session_started: TriggerCopy(
            Action.react,
            {
                "da": (
                    "{partner} er lige gået i gang med et pas. Reagér.",
                    "{partner} træner lige nu. Hep på dem. Reagér.",
                    "Passet er i gang: {partner} er startet. Reagér.",
                ),
                "en": (
                    "{partner} just started a session. React.",
                    "{partner} is training right now. Cheer them on. React.",
                    "Session on: {partner} has started. React.",
                ),
            },
        ),
        Trigger.snap_now: TriggerCopy(
            Action.snap_now,
            {
                "da": (
                    "Dit snap-øjeblik er her, og {partner} ser det. Snap nu.",
                    "Kameratid. {partner} venter på dit snap. Snap nu.",
                    "Hurtigt, vis {partner} at du træner. Snap nu.",
                ),
                "en": (
                    "Your snap moment is here, and {partner} will see it. Snap now.",
                    "Camera time. {partner} is waiting for your snap. Snap now.",
                    "Quick, show {partner} you are training. Snap now.",
                ),
            },
        ),
        Trigger.partner_live_snap: TriggerCopy(
            Action.react,
            {
                "da": (
                    "{partner} har lige sendt et snap fra passet. Reagér.",
                    "Et nyt snap fra {partner} er kommet. Reagér.",
                    "Se hvordan det går for {partner} midt i passet. Reagér.",
                ),
                "en": (
                    "{partner} just sent a snap from the session. React.",
                    "A new snap from {partner} is in. React.",
                    "See how {partner} is doing mid-session. React.",
                ),
            },
        ),
        Trigger.session_finished: TriggerCopy(
            Action.verify,
            {
                "da": (
                    "{partner} har afsluttet et pas, og det venter på dig. Godkend.",
                    "Passet er slut for {partner}. Tag et kig. Godkend.",
                    "{partner} er færdig med et pas. Det er din tur. Godkend.",
                ),
                "en": (
                    "{partner} has ended a session and it is waiting on you. Verify.",
                    "Session done for {partner}. Take a look. Verify.",
                    "{partner} wrapped up a session. Your call. Verify.",
                ),
            },
        ),
        Trigger.verification_pending: TriggerCopy(
            Action.verify,
            {
                "da": (
                    "{partner} venter stadig på, at du kigger på passet. Godkend.",
                    "Et pas fra {partner} mangler dit blik. Godkend.",
                    "Lad ikke {partner} vente på det pas. Godkend.",
                ),
                "en": (
                    "{partner} is still waiting for you to look at their session. Verify.",
                    "A session from {partner} needs your eyes. Verify.",
                    "Don't leave {partner} hanging on that session. Verify.",
                ),
            },
        ),
        Trigger.proof_approved: TriggerCopy(
            Action.view,
            {
                "da": (
                    "{partner} har godkendt dit pas. Flot. Se svaret.",
                    "Dit pas tæller. {partner} har godkendt det. Se svaret.",
                    "Godkendt af {partner}. Passet er i bogen. Se svaret.",
                ),
                "en": (
                    "{partner} approved your session. Nice work. View.",
                    "Your session counts. {partner} approved it. View.",
                    "Approved by {partner}. Your session is in the book. View.",
                ),
            },
        ),
        Trigger.proof_disputed: TriggerCopy(
            Action.view,
            {
                "da": (
                    "{partner} har et spørgsmål til dit pas. Se svaret.",
                    "{partner} har gjort indsigelse mod dit pas. Se svaret.",
                    "Dit pas skal ses på igen, siger {partner}. Se svaret.",
                ),
                "en": (
                    "{partner} has a question about your session. View.",
                    "{partner} disputed your session. See what they said. View.",
                    "Your session needs another look, says {partner}. View.",
                ),
            },
        ),
        Trigger.slot_overdue: TriggerCopy(
            Action.call_out,
            {
                "da": (
                    "{partner} er ikke gået i gang med passet endnu. Kald op.",
                    "{partner} er forsinket til passet. Kald op.",
                    "Stadig ingen start fra {partner}. Giv lyd. Kald op.",
                ),
                "en": (
                    "{partner} hasn't started the session yet. Call out.",
                    "{partner}'s session is running late. Call out.",
                    "Still no start from {partner}. Give them a shout. Call out.",
                ),
            },
        ),
        Trigger.day_ending: TriggerCopy(
            Action.prove_it,
            {
                "da": (
                    "Dagen er snart slut, og {partner} venter på dit pas. Vis det.",
                    "{partner} har ikke set dit pas i dag. Vis det.",
                    "Inden dagen slutter, så vis {partner}, at du har trænet. Vis det.",
                ),
                "en": (
                    "The day is almost over and {partner} is waiting on your session. Prove it.",
                    "{partner} hasn't seen your session today. Prove it.",
                    "Before the day ends, show {partner} you trained. Prove it.",
                ),
            },
        ),
        Trigger.session_missed: TriggerCopy(
            Action.rescue,
            {
                "da": (
                    "Et pas gled for dig og {partner}. Ingens skyld. Red passet.",
                    (
                        "Et pas blev ikke til noget. Du og {partner} kan stadig redde ugen. "
                        "Red passet."
                    ),
                    "Et misset pas er ikke enden for dig og {partner}. Red passet.",
                ),
                "en": (
                    "A session slipped for you and {partner}. Nobody's fault. Rescue.",
                    (
                        "One of the sessions was missed. You and {partner} can still save the "
                        "week. Rescue."
                    ),
                    "A missed session is not the end for you and {partner}. Rescue.",
                ),
            },
        ),
        Trigger.rescue_expiring: TriggerCopy(
            Action.rescue,
            {
                "da": (
                    "Tiden løber ud for at redde passet med {partner}. Red passet.",
                    "{partner} kan stadig redde ugen med dig, men ikke længe. Red passet.",
                    "Redningsvinduet for {partner} lukker snart. Red passet.",
                ),
                "en": (
                    "Time is running out to rescue the session with {partner}. Rescue.",
                    "{partner} can still save the week with you, but not for long. Rescue.",
                    "The rescue window for {partner} closes soon. Rescue.",
                ),
            },
        ),
        Trigger.week_closed: TriggerCopy(
            Action.week_recap,
            {
                "da": (
                    "Ugen er lukket for dig og {partner}. Se ugen samlet.",
                    "Du og {partner} har rundet ugen af. Se ugen samlet.",
                    "En ny uge starter. Se hvordan det gik for dig og {partner}. Se ugen samlet.",
                ),
                "en": (
                    "The week is closed for you and {partner}. Week recap.",
                    "You and {partner} wrapped up the week. Week recap.",
                    "A new week starts. See how you and {partner} did. Week recap.",
                ),
            },
        ),
        Trigger.nudge: TriggerCopy(
            Action.open_chat,
            {
                "da": (
                    "{partner} har givet dig et skub. Åbn chatten.",
                    "Et skub fra {partner}. Tid til at komme i gang. Åbn chatten.",
                    "{partner} giver dig et lille puf. Åbn chatten.",
                ),
                "en": (
                    "{partner} sent you a nudge. Open chat.",
                    "A nudge from {partner}. Time to move. Open chat.",
                    "{partner} is giving you a little push. Open chat.",
                ),
            },
        ),
        Trigger.call_out: TriggerCopy(
            Action.open_chat,
            {
                "da": (
                    "{partner} har kaldt dig op. Åbn chatten.",
                    "{partner} vil vide, hvor du er. Åbn chatten.",
                    "Et kald fra {partner} er landet. Åbn chatten.",
                ),
                "en": (
                    "{partner} called you out. Open chat.",
                    "{partner} wants to know where you are. Open chat.",
                    "A call-out from {partner} just landed. Open chat.",
                ),
            },
        ),
        Trigger.chat_message: TriggerCopy(
            Action.open_chat,
            {
                "da": (
                    "{partner} har sendt dig en besked. Åbn chatten.",
                    "Ny besked fra {partner}. Åbn chatten.",
                    "{partner} har skrevet til dig. Åbn chatten.",
                ),
                "en": (
                    "{partner} sent you a message. Open chat.",
                    "New message from {partner}. Open chat.",
                    "{partner} wrote to you. Open chat.",
                ),
            },
        ),
        Trigger.reaction: TriggerCopy(
            Action.open_chat,
            {
                "da": (
                    "{partner} har reageret på dit pas. Åbn chatten.",
                    "Du har fået en reaktion fra {partner}. Åbn chatten.",
                    "{partner} har sendt dig en reaktion. Åbn chatten.",
                ),
                "en": (
                    "{partner} reacted to your session. Open chat.",
                    "You got a reaction from {partner}. Open chat.",
                    "{partner} left a reaction for you. Open chat.",
                ),
            },
        ),
    }
)


def variant(trigger: Trigger, lang: Lang, index: int) -> str:
    """The template at ``index``, wrapping round the trigger's variants (negative wraps too).

    The caller supplies the index (W16: a per-user, per-trigger send count); no clock, no random.
    """
    options = CATALOGUE[trigger].variants[lang]
    return options[index % len(options)]


def render(trigger: Trigger, lang: Lang, index: int, partner_first_name: str) -> str:
    """The push body: ``variant`` with the partner's first name in place of ``{partner}``.

    The name is put on one line first: every control character becomes a space and every run of
    whitespace one space, trimmed at both ends, so a newline or tab in a stored name never splits
    the push. The name's length is the caller's to bound (W16 passes the stored first name; the
    length test fixes the copy at a 12-character name, DECISIONS W15 early item 6).
    """
    name = _one_line(partner_first_name)
    if not name:
        raise ValueError("partner_first_name must not be empty")
    return variant(trigger, lang, index).replace(PARTNER, name)


def _one_line(text: str) -> str:
    """``text`` with control characters as spaces and whitespace runs collapsed, trimmed."""
    spaced = "".join(" " if unicodedata.category(ch).startswith("C") else ch for ch in text)
    return " ".join(spaced.split())

"""Push copy catalogue and rotation (AC-7.2, AC-X4; wp7-trigger-copy): written before the code.

The catalogue is copy only: nothing here sends a push (cotraining-D6). Names are synthetic.
"""

from __future__ import annotations

import re
from types import MappingProxyType

import pytest

from cotraining.domain.push_copy import (
    ACTION_LABELS,
    CATALOGUE,
    Action,
    Lang,
    Trigger,
    render,
    variant,
)

EXPECTED_TRIGGERS = frozenset(
    {
        "plan_not_set",
        "plan_locked",
        "slot_starting",
        "partner_due",
        "session_started",
        "snap_now",
        "partner_live_snap",
        "session_finished",
        "verification_pending",
        "proof_approved",
        "proof_disputed",
        "slot_overdue",
        "day_ending",
        "session_missed",
        "rescue_expiring",
        "week_closed",
        "nudge",
        "call_out",
        "chat_message",
        "reaction",
    }
)
VARIANTS_PER_LANG = 3
LANGS: tuple[Lang, ...] = ("da", "en")
BODY_MAX_CHARS = 120
LONG_NAME = "Maximilianne"  # synthetic, 12 characters
SHORT_NAME = "Mette"  # synthetic
S_NAMES = ("Thomas", "Lars", "Max", "Inez")  # synthetic, ending in s, x or z
PARTNER = "{partner}"
BANNED_WORDS = (
    "Submit",
    "Apply",
    "Next",
    "Proceed",
    "Finish",
    "Yes",
    "OK",
    "Try again",
    "Dismiss",
    "Click here",
    "Something went wrong",
    "seamless",
    "unlock",
    "streamline",
)
BANNED_EN_TERMS = ("capture", "media", "content")
PLACEHOLDER = re.compile(r"\{[^{}]*\}")


def _templates() -> list[tuple[Trigger, Lang, int, str]]:
    return [
        (trigger, lang, index, text)
        for trigger, copy in CATALOGUE.items()
        for lang in LANGS
        for index, text in enumerate(copy.variants[lang])
    ]


def _is_emoji(char: str) -> bool:
    point = ord(char)
    return point >= 0x1F000 or 0x2600 <= point <= 0x27BF


def test_every_trigger_has_three_variants_in_both_languages() -> None:
    assert {t.value for t in Trigger} == EXPECTED_TRIGGERS
    assert {t.value for t in CATALOGUE} == EXPECTED_TRIGGERS
    for trigger in Trigger:
        copy = CATALOGUE[trigger]
        assert set(copy.variants) == set(LANGS), trigger
        for lang in LANGS:
            assert len(copy.variants[lang]) == VARIANTS_PER_LANG, (trigger.value, lang)


def test_every_variant_names_the_partner_once() -> None:
    for trigger, lang, index, text in _templates():
        assert text.count(PARTNER) == 1, (trigger.value, lang, index, text)


def test_every_action_has_a_label_in_both_languages() -> None:
    assert set(ACTION_LABELS) == set(Action)
    for action in Action:
        assert set(ACTION_LABELS[action]) == set(LANGS), action
        for lang in LANGS:
            assert ACTION_LABELS[action][lang].strip(), (action, lang)


def test_every_variant_carries_its_one_action() -> None:
    for trigger, lang, index, text in _templates():
        action = CATALOGUE[trigger].action
        assert isinstance(action, Action)
        label = ACTION_LABELS[action][lang]
        where = (trigger.value, lang, index, text)
        assert text.endswith(f" {label}."), where
        assert text.count(label) == 1, where


def test_placeholders_match_between_languages() -> None:
    for trigger in Trigger:
        da = CATALOGUE[trigger].variants["da"]
        en = CATALOGUE[trigger].variants["en"]
        for index, (da_text, en_text) in enumerate(zip(da, en, strict=True)):
            where = (trigger.value, index)
            assert PLACEHOLDER.findall(da_text) == PLACEHOLDER.findall(en_text), where
            assert PLACEHOLDER.findall(en_text) == [PARTNER], where
            for text in (da_text, en_text):
                rest = PLACEHOLDER.sub("", text)
                assert "{" not in rest and "}" not in rest, (where, text)


def test_rendered_length_fits_lock_screen() -> None:
    """120 rendered characters with a 12-character name is this slice's conservative cap.

    It is not Apple's published limit; the AC-7.5 device test checks a real lock screen.
    """
    for trigger, lang, index, _text in _templates():
        body = render(trigger, lang, index, LONG_NAME)
        assert len(body) <= BODY_MAX_CHARS, (trigger.value, lang, index, len(body), body)


def test_copy_rules() -> None:
    for trigger, lang, index, text in _templates():
        where = (trigger.value, lang, index, text)
        for word in BANNED_WORDS:
            assert not re.search(rf"\b{re.escape(word)}\b", text, re.IGNORECASE), (word, where)
        if lang == "en":
            for term in BANNED_EN_TERMS:
                assert not re.search(rf"\b{term}\b", text, re.IGNORECASE), (term, where)
        assert re.search(r"\d", text) is None, where
        assert "http" not in text.lower(), where
        assert not any(_is_emoji(char) for char in text), where
        assert text[0] == "{" or (text[0].isalpha() and text[0].isupper()), where
    for trigger in Trigger:
        for lang in LANGS:
            options = CATALOGUE[trigger].variants[lang]
            assert len(set(options)) == len(options), (trigger.value, lang)


@pytest.mark.parametrize("lang", LANGS)
def test_rotation_is_deterministic(lang: Lang) -> None:
    trigger = Trigger.session_started
    options = CATALOGUE[trigger].variants[lang]
    picked = [variant(trigger, lang, i) for i in range(VARIANTS_PER_LANG)]
    assert picked == list(options)
    assert len(set(picked)) == VARIANTS_PER_LANG
    assert variant(trigger, lang, VARIANTS_PER_LANG) == variant(trigger, lang, 0)
    assert variant(trigger, lang, -1) == variant(trigger, lang, VARIANTS_PER_LANG - 1)
    assert variant(trigger, lang, 7) == variant(trigger, lang, 7)


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("name", (SHORT_NAME, LONG_NAME, *S_NAMES))
def test_render_substitutes_the_partner(lang: Lang, name: str) -> None:
    for trigger, text_lang, index, _text in _templates():
        if text_lang != lang:
            continue
        body = render(trigger, lang, index, name)
        assert body.count(name) == 1, (trigger.value, index, body)
        assert PARTNER not in body, (trigger.value, index, body)


def test_danish_copy_never_builds_a_genitive_on_the_name() -> None:
    """Danish writes "Thomas' pas", so "{partner}s" misspells names ending in s, x or z."""
    for trigger, lang, index, text in _templates():
        if lang == "da":
            assert f"{PARTNER}s" not in text, (trigger.value, index, text)
            assert f"{PARTNER}'" not in text, (trigger.value, index, text)
    for trigger, _lang, index, _text in _templates():
        for name in S_NAMES:
            body = render(trigger, "da", index, name)
            assert f"{name}s" not in body, (trigger.value, index, body)


@pytest.mark.parametrize(
    "raw",
    (
        f"  {SHORT_NAME} ",
        f"\t{SHORT_NAME}\n",
        f"{SHORT_NAME}\x00",
        f"​{SHORT_NAME}\r\n",
    ),
)
def test_render_puts_the_name_on_one_line(raw: str) -> None:
    assert render(Trigger.nudge, "en", 0, raw) == render(Trigger.nudge, "en", 0, SHORT_NAME)


def test_render_collapses_inner_whitespace_and_control_characters() -> None:
    body = render(Trigger.nudge, "en", 0, "Mette\nKirsten\t\x07 Lund")
    assert "Mette Kirsten Lund" in body
    assert not any(ch in body for ch in "\n\r\t\x07")


@pytest.mark.parametrize("empty", ("", "   ", "\n\t", "\x00\x1b"))
def test_render_refuses_an_empty_name(empty: str) -> None:
    with pytest.raises(ValueError):
        render(Trigger.nudge, "en", 0, empty)


def test_catalogue_is_read_only_inside() -> None:
    assert isinstance(ACTION_LABELS, MappingProxyType)
    assert isinstance(CATALOGUE, MappingProxyType)
    for action in Action:
        assert isinstance(ACTION_LABELS[action], MappingProxyType), action
    for trigger in Trigger:
        assert isinstance(CATALOGUE[trigger].variants, MappingProxyType), trigger
    with pytest.raises(TypeError):
        CATALOGUE[Trigger.nudge].variants["en"] = ("a", "b", "c")
    with pytest.raises(TypeError):
        ACTION_LABELS[Action.nudge]["en"] = "Poke"

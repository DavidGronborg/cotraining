"""A wired ``IdentityService`` on the fakes, shared by the app and HTTP tests."""

from __future__ import annotations

import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlparse

from cotraining.adapters.auth.config import LOCAL, DevSignInConfig, SigningKeys
from cotraining.adapters.auth.dev_signin import DevSignInPolicy
from cotraining.adapters.auth.jwt_tokens import AccessTokenService
from cotraining.app.events import NewEvent
from cotraining.app.identity.commands import IdentityService
from cotraining.app.ports import VerifiedIdentity
from cotraining.settings import DEFAULTS, Settings
from tests.fakes import (
    FakeProviderVerifier,
    FakeUnitOfWork,
    InMemoryIdentityStore,
    RecordingEmailSender,
    SentLink,
    SequentialIds,
    SettableClock,
)

NOW = datetime(2026, 12, 21, 9, 30, tzinfo=UTC)
LINK_BASE = "cotraining://auth/magic-link"
DEV_ADDRESS = "user-synthetic-dev@example.test"


def dev_config(phrase: str, *, enabled: bool) -> DevSignInConfig:
    return DevSignInConfig(
        enabled_flag="on" if enabled else None,
        passphrase=phrase,
        allowed_emails=(DEV_ADDRESS,),
        allow_hosted=None,
    )


@dataclass
class World:
    """Everything a test needs to drive and inspect the identity service."""

    settings: Settings = DEFAULTS
    dev_enabled: bool = False
    link_base: str = LINK_BASE
    clock: SettableClock = field(default_factory=lambda: SettableClock(NOW))
    store: InMemoryIdentityStore = field(default_factory=InMemoryIdentityStore)
    events: list[NewEvent] = field(default_factory=list)
    verifier: FakeProviderVerifier = field(default_factory=FakeProviderVerifier)
    mail: RecordingEmailSender = field(default_factory=RecordingEmailSender)
    ids: SequentialIds = field(default_factory=SequentialIds)
    signing_key: bytes = field(
        default_factory=lambda: secrets.token_bytes(DEFAULTS.signing_key_min_bytes)
    )
    dev_phrase: str = field(
        default_factory=lambda: secrets.token_urlsafe(DEFAULTS.dev_signin_passphrase_min_chars)
    )
    # The admin allow-list (W10): synthetic subjects only, empty unless a test sets it.
    admin_subjects: frozenset[tuple[str, str]] = frozenset()

    def __post_init__(self) -> None:
        self.access = AccessTokenService(
            SigningKeys(self.signing_key, None), "cotraining-api", self.settings, self.clock
        )
        self.dev_policy = DevSignInPolicy(
            dev_config(self.dev_phrase, enabled=self.dev_enabled), LOCAL, self.settings
        )
        self.service = IdentityService(
            uow_factory=self.uow,
            clock=self.clock,
            ids=self.ids,
            settings=self.settings,
            access_tokens=self.access,
            verifier=self.verifier,
            email_sender=self.mail,
            link_base_url=self.link_base,
            dev_gate=self.dev_policy,
            admin_tokens=self.access,
            admin_subjects=self.admin_subjects,
        )

    def uow(self) -> FakeUnitOfWork:
        return FakeUnitOfWork(identity=self.store, log=self.events)

    def provider_credential(self, provider: str, subject: str) -> str:
        """A synthetic ID-token string the fake verifier accepts for ``subject``."""
        credential = "synthetic-" + secrets.token_hex(8)
        self.verifier.add(provider, credential, VerifiedIdentity(subject, None, False))
        return credential

    def last_link_secret(self) -> str:
        return self.secret_of(self.mail.sent[-1])

    @staticmethod
    def secret_of(sent: SentLink) -> str:
        """The opaque token in one recorded magic link."""
        return parse_qs(urlparse(sent.link).query)["token"][0]

    def event_types(self) -> list[str]:
        return [e.type for e in self.events]

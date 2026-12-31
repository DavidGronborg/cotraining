"""The identity commands. Each public method makes at most one ``run_command`` call, except a
sign-in that lost a concurrent sign-up race, which runs once more (review F-m3).

A refusal raises inside the handler, so ``run_command`` rolls the transaction back and nothing is
written, no event either. The one refusal that must persist, a reused refresh token, is a returned
outcome (``RefreshOutcome.REUSED``) whose family revocation commits with its event before the
route answers 401 (W3 decision 4). Event payloads carry ids and field names, never an address,
a name, a token or a link (W3 decision 6).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import UUID

from cotraining.app.events import JsonValue, NewEvent, run_command
from cotraining.app.identity.model import (
    AgeConfirmationRequired,
    InvalidCredentials,
    NotFound,
    Provider,
    RefreshOutcome,
    TokenPair,
)
from cotraining.app.identity.rate_limit import SlidingWindowLimiter
from cotraining.app.identity.secrets_util import hash_token, new_opaque_token
from cotraining.app.ports import (
    AccessTokenIssuer,
    AdminTokenIssuer,
    Clock,
    DeviceRecord,
    DevSignInGate,
    EmailSender,
    IdentityStore,
    IdentityTaken,
    IdSource,
    InvalidProviderToken,
    MagicLinkRecord,
    ProviderTokenVerifier,
    RefreshTokenRecord,
    UnitOfWork,
    UserRecord,
)
from cotraining.app.trust.model import AdminNotFound, AdminToken
from cotraining.settings import Settings

DEV_PROVIDER_LABEL = "dev"
ADMIN_SIGNED_IN = "admin_signed_in"
DEV_FAILURES_KEY = "dev"

_log = logging.getLogger(__name__)


class _NoChange(Exception):
    """Raised inside a handler when the request changes nothing: roll back, write no event."""


@dataclass(frozen=True, slots=True)
class Profile:
    """``GET /me``: the user and their devices."""

    user: UserRecord
    devices: Sequence[DeviceRecord]


def _with_token(base: str, plain: str) -> str:
    """``base`` with ``token`` set in its query, whether or not it has one (review RT54).

    A ``token`` already in the base is dropped, so the link carries exactly one (round-2 F-m2).
    """
    parts = urlsplit(base)
    kept = [pair for pair in parse_qsl(parts.query, keep_blank_values=True) if pair[0] != "token"]
    query = [*kept, ("token", plain)]
    return urlunsplit(parts._replace(query=urlencode(query)))


def _event(kind: str, user_id: UUID, **payload: JsonValue) -> NewEvent:
    return NewEvent(
        type=kind, pact_id=None, actor_id=user_id, payload={"user_id": str(user_id), **payload}
    )


class IdentityService:
    """Sign-in, tokens, magic links, profile and devices over the ports."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        ids: IdSource,
        settings: Settings,
        access_tokens: AccessTokenIssuer,
        verifier: ProviderTokenVerifier,
        email_sender: EmailSender,
        link_base_url: str,
        dev_gate: DevSignInGate,
        admin_tokens: AdminTokenIssuer | None = None,
        admin_subjects: frozenset[tuple[str, str]] = frozenset(),
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings
        self._access = access_tokens
        self._verifier = verifier
        self._email = email_sender
        self._link_base_url = link_base_url
        self._dev_gate = dev_gate
        self._admin_tokens = admin_tokens
        self._admin_subjects = admin_subjects
        window = timedelta(minutes=settings.magic_link_request_window_minutes)
        self._per_address = SlidingWindowLimiter(
            clock, settings.magic_link_requests_per_address, window
        )
        self._per_client = SlidingWindowLimiter(
            clock, settings.magic_link_requests_per_client, window
        )
        # Failed dev sign-ins, all callers together: a guesser locks the route, never gets in.
        self._dev_failures = SlidingWindowLimiter(
            clock, settings.dev_signin_failures_per_window, window
        )

    # --- helpers -------------------------------------------------------------------------------

    async def _sign_in_command(
        self, handler: Callable[[UnitOfWork], Awaitable[tuple[TokenPair, NewEvent]]]
    ) -> TokenPair:
        """Run a sign-in-or-up command; once more if a concurrent sign-up claimed it first.

        The loser of two concurrent first sign-ins with one identity (or one address) hits the
        unique index; its transaction rolls back with no event, and the second run finds the
        winner's user and signs in (review F-m3).
        """
        try:
            result, _ = await run_command(self._uow_factory, self._clock, handler)
        except IdentityTaken:
            result, _ = await run_command(self._uow_factory, self._clock, handler)
        return result

    async def _new_pair(
        self,
        store: IdentityStore,
        user_id: UUID,
        now: datetime,
        family: tuple[UUID, datetime] | None = None,
    ) -> TokenPair:
        """Insert a refresh token (a new family, or a successor in ``family``); return the pair."""
        if family is None:
            family_id = self._ids.new_id()
            family_expires_at = now + timedelta(days=self._settings.refresh_family_max_days)
        else:
            family_id, family_expires_at = family
        plain = new_opaque_token(self._settings)
        await store.insert_refresh_token(
            RefreshTokenRecord(
                id=self._ids.new_id(),
                family_id=family_id,
                user_id=user_id,
                token_hash=hash_token(plain),
                issued_at=now,
                expires_at=min(
                    now + timedelta(days=self._settings.refresh_token_days), family_expires_at
                ),
                family_expires_at=family_expires_at,
            )
        )
        return TokenPair(
            access=self._access.issue(user_id),
            refresh=plain,
            expires_in_seconds=self._access.lifetime_seconds,
        )

    async def _sign_in_or_up(
        self,
        store: IdentityStore,
        *,
        provider: Provider,
        subject: str,
        email: str | None,
        age_confirmed_16_plus: bool,
        timezone: str,
        locale: str,
        label: str,
    ) -> tuple[TokenPair, NewEvent]:
        now = self._clock.now()
        user = await store.find_user_by_identity(provider.value, subject)
        if user is not None:
            if user.erasure_requested_at is not None:
                raise InvalidCredentials  # the account is being deleted (W10, DELETE /v1/me)
            pair = await self._new_pair(store, user.id, now)
            return pair, _event("user_signed_in", user.id, provider=label)
        if age_confirmed_16_plus is not True:
            raise AgeConfirmationRequired
        user = UserRecord(
            id=self._ids.new_id(),
            email=email,
            display_name=None,
            timezone=timezone,
            locale=locale,
            created_at=now,
        )
        await store.insert_user(user)
        await store.insert_identity(self._ids.new_id(), user.id, provider.value, subject, now)
        pair = await self._new_pair(store, user.id, now)
        return pair, _event("user_signed_up", user.id, provider=label, age_confirmed_16_plus=True)

    # --- sign-in -------------------------------------------------------------------------------

    async def sign_in_with_provider(
        self,
        provider: Provider,
        id_token: str,
        nonce: str | None,
        *,
        age_confirmed_16_plus: bool,
        timezone: str,
        locale: str,
    ) -> TokenPair:
        """Apple or Google. The same provider subject always maps to the same user (AC-1.1)."""
        if provider not in (Provider.APPLE, Provider.GOOGLE):
            raise InvalidCredentials
        try:
            # The key-set fetch blocks on the network: keep it off the event loop (review F-M3).
            identity = await asyncio.to_thread(
                self._verifier.verify, provider.value, id_token, nonce
            )
        except InvalidProviderToken:
            raise InvalidCredentials from None

        async def handler(uow: UnitOfWork) -> tuple[TokenPair, NewEvent]:
            # No account linking by email across providers (W3 decision 7): the provider's email
            # is not stored on the user, so it can never collide with a magic-link address.
            return await self._sign_in_or_up(
                uow.identity,
                provider=provider,
                subject=identity.subject,
                email=None,
                age_confirmed_16_plus=age_confirmed_16_plus,
                timezone=timezone,
                locale=locale,
                label=provider.value,
            )

        return await self._sign_in_command(handler)

    # --- admin sign-in (ARCHITECTURE 6, W10 wp9-report-block-admin) -------------------------

    async def admin_sign_in(
        self, provider: Provider, id_token: str, nonce: str | None
    ) -> AdminToken:
        """An admin token for an allow-listed Apple or Google subject of an existing user.

        The provider token is verified as for a sign-in; the subject must be in the allow-list
        (``COTRAINING_ADMIN_SUBJECTS``) and already a user. Any miss, an empty allow-list
        included, is one ``AdminNotFound`` (404) and writes nothing. The token carries the admin
        claim and lasts ``admin_token_minutes``; there is no refresh token."""
        issuer = self._admin_tokens
        if issuer is None or not self._admin_subjects:
            raise AdminNotFound
        if provider not in (Provider.APPLE, Provider.GOOGLE):
            raise AdminNotFound
        try:
            # The key-set fetch blocks on the network: keep it off the event loop (W3 decision 17).
            identity = await asyncio.to_thread(
                self._verifier.verify, provider.value, id_token, nonce
            )
        except InvalidProviderToken:
            raise AdminNotFound from None
        if (provider.value, identity.subject) not in self._admin_subjects:
            raise AdminNotFound

        async def handler(uow: UnitOfWork) -> tuple[AdminToken, NewEvent]:
            user = await uow.identity.find_user_by_identity(provider.value, identity.subject)
            if user is None:
                raise AdminNotFound
            issued = AdminToken(
                access=issuer.issue_admin(user.id),
                expires_in_seconds=issuer.admin_lifetime_seconds,
            )
            return issued, _event(ADMIN_SIGNED_IN, user.id)

        issued, _ = await run_command(self._uow_factory, self._clock, handler)
        return issued

    # --- magic link ----------------------------------------------------------------------------

    async def request_magic_link(self, email: str, client_key: str) -> None:
        """Issue a link, unless rate limited. Answers the same either way (no enumeration)."""
        address = email.strip().lower()
        # Check both budgets before spending either, so a request refused for its address does
        # not spend the client's budget (review F-m20). No await sits between check and record.
        if self._per_client.exhausted(client_key) or self._per_address.exhausted(address):
            return
        self._per_client.allow(client_key)
        self._per_address.allow(address)
        plain = new_opaque_token(self._settings)
        link_id = self._ids.new_id()

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            now = self._clock.now()
            await uow.identity.insert_magic_link(
                MagicLinkRecord(
                    id=link_id,
                    email=address,
                    token_hash=hash_token(plain),
                    issued_at=now,
                    expires_at=now + timedelta(minutes=self._settings.magic_link_minutes),
                )
            )
            event = NewEvent(
                type="magic_link_issued",
                pact_id=None,
                actor_id=None,
                payload={"link_id": str(link_id)},
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        # The send may block on the network: off the loop. A failed send never fails the 202
        # (W14d decision 4, closing W3 decision 19): the link expires unused and the user asks
        # again. Logged by class name and link id only, never the address or the link.
        try:
            await asyncio.to_thread(
                self._email.send_magic_link,
                to=address,
                link=_with_token(self._link_base_url, plain),
                link_id=link_id,
            )
        except Exception as err:  # noqa: BLE001 - a failed send never fails the 202
            _log.warning("magic link send failed link_id=%s error=%s", link_id, type(err).__name__)

    async def verify_magic_link(
        self, link_token: str, *, age_confirmed_16_plus: bool, timezone: str, locale: str
    ) -> TokenPair:
        """Single use; refused when reused or at or after ``magic_link_minutes`` (AC-1.3)."""
        digest = hash_token(link_token)

        async def handler(uow: UnitOfWork) -> tuple[TokenPair, NewEvent]:
            store = uow.identity
            now = self._clock.now()
            link = await store.find_magic_link(digest)
            if link is None or link.consumed_at is not None or now >= link.expires_at:
                raise InvalidCredentials
            known = await store.find_user_by_identity(Provider.EMAIL.value, link.email)
            if known is None and age_confirmed_16_plus is not True:
                # The link stays unconsumed, so the client can retry with the confirmation.
                raise AgeConfirmationRequired
            if not await store.consume_magic_link(link.id, now):
                raise InvalidCredentials
            return await self._sign_in_or_up(
                store,
                provider=Provider.EMAIL,
                subject=link.email,
                email=link.email,
                age_confirmed_16_plus=age_confirmed_16_plus,
                timezone=timezone,
                locale=locale,
                label=Provider.EMAIL.value,
            )

        return await self._sign_in_command(handler)

    # --- dev sign-in (D8) ----------------------------------------------------------------------

    def dev_sign_in_available(self) -> bool:
        return self._dev_gate.available()

    async def dev_sign_in(
        self,
        email: str,
        passphrase: str,
        *,
        age_confirmed_16_plus: bool,
        timezone: str,
        locale: str,
    ) -> TokenPair:
        """The guarded dev sign-in: ``NotFound`` unless available, then the magic-link sign-in."""
        if not self._dev_gate.available():
            raise NotFound
        if self._dev_failures.exhausted(DEV_FAILURES_KEY):
            raise InvalidCredentials  # too many failures in the window (review F-m7)
        if not self._dev_gate.check(email, passphrase):
            self._dev_failures.allow(DEV_FAILURES_KEY)
            raise InvalidCredentials
        address = email.strip().lower()

        async def handler(uow: UnitOfWork) -> tuple[TokenPair, NewEvent]:
            return await self._sign_in_or_up(
                uow.identity,
                provider=Provider.EMAIL,
                subject=address,
                email=address,
                age_confirmed_16_plus=age_confirmed_16_plus,
                timezone=timezone,
                locale=locale,
                label=DEV_PROVIDER_LABEL,
            )

        return await self._sign_in_command(handler)

    # --- tokens --------------------------------------------------------------------------------

    async def refresh(self, refresh_token: str) -> tuple[RefreshOutcome, TokenPair | None]:
        """Rotate; a reused token revokes its whole family and commits that (AC-1.4)."""
        digest = hash_token(refresh_token)

        async def handler(
            uow: UnitOfWork,
        ) -> tuple[tuple[RefreshOutcome, TokenPair | None], NewEvent]:
            store = uow.identity
            now = self._clock.now()
            row = await store.find_refresh_token(digest)
            if row is None or now >= row.expires_at or now >= row.family_expires_at:
                raise InvalidCredentials
            owner = await store.get_user(row.user_id)
            if owner is None or owner.erasure_requested_at is not None:
                raise InvalidCredentials  # the account is being deleted (W10, DELETE /v1/me)
            reused = row.used_at is not None or row.revoked_at is not None
            if not reused and not await store.mark_refresh_used(row.id, now):
                reused = True  # lost a race with another use of the same token
            if reused:
                if not await store.family_has_live_token(row.family_id):
                    raise InvalidCredentials  # already revoked: nothing to change
                await store.revoke_family(row.family_id, now)
                return (RefreshOutcome.REUSED, None), _event(
                    "refresh_family_revoked", row.user_id, family_id=str(row.family_id)
                )
            pair = await self._new_pair(
                store, row.user_id, now, family=(row.family_id, row.family_expires_at)
            )
            return (RefreshOutcome.ROTATED, pair), _event(
                "token_refreshed", row.user_id, family_id=str(row.family_id)
            )

        result, _ = await run_command(self._uow_factory, self._clock, handler)
        return result

    async def logout(self, refresh_token: str, device_id: UUID | None = None) -> None:
        """Revoke the token's family and remove the named device; idempotent (THREAT-MODEL T10)."""
        digest = hash_token(refresh_token)

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.identity
            now = self._clock.now()
            row = await store.find_refresh_token(digest)
            if row is None:
                raise _NoChange
            if not await store.family_has_live_token(row.family_id):
                # Already signed out, or a reuse revoked the family: still remove the named
                # device of the token's own user, so its push token does not stay (F-m25).
                # Only while the token itself is unexpired: a token that leaked once must not
                # keep that power for ever (round-2 F-m1).
                if (
                    device_id is not None
                    and now < row.expires_at
                    and await store.delete_device(row.user_id, device_id)
                ):
                    return None, _event("device_removed", row.user_id, device_id=str(device_id))
                raise _NoChange
            await store.revoke_family(row.family_id, now)
            removed = device_id is not None and await store.delete_device(row.user_id, device_id)
            return None, _event(
                "user_signed_out",
                row.user_id,
                family_id=str(row.family_id),
                device_removed=removed,
            )

        try:
            await run_command(self._uow_factory, self._clock, handler)
        except _NoChange:
            return

    # --- profile and devices -------------------------------------------------------------------

    async def get_profile(self, user_id: UUID) -> Profile:
        async with self._uow_factory() as uow:
            user = await uow.identity.get_user(user_id)
            if user is None:
                raise NotFound
            devices = await uow.identity.list_devices(user_id)
        return Profile(user=user, devices=devices)

    async def access_open(self, user_id: UUID) -> bool:
        """Whether the user may still call the API: false once erasure is requested (the request
        cuts every route, reads included; rework round 2, F-M1). A missing user answers true, so
        the command itself answers 404 as before."""
        async with self._uow_factory() as uow:
            user = await uow.identity.get_user(user_id)
        return user is None or user.erasure_requested_at is None

    async def update_profile(
        self,
        user_id: UUID,
        *,
        timezone: str | None = None,
        locale: str | None = None,
        display_name: str | None = None,
    ) -> Profile:
        """Change the given fields; unchanged values are dropped; nothing left writes nothing."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.identity
            user = await store.get_user(user_id)
            if user is None:
                raise NotFound
            wanted = {"timezone": timezone, "locale": locale, "display_name": display_name}
            changed = {
                name: value
                for name, value in wanted.items()
                if value is not None and value != getattr(user, name)
            }
            if not changed:
                raise _NoChange
            await store.update_profile(user_id, changed)
            return None, _event("profile_updated", user_id, fields=list[JsonValue](sorted(changed)))

        try:
            await run_command(self._uow_factory, self._clock, handler)
        except _NoChange:
            pass
        return await self.get_profile(user_id)

    async def register_device(
        self,
        user_id: UUID,
        *,
        expo_push_token: str,
        platform: str,
        dual_capture: str,
        os_version: str | None,
        app_version: str | None,
    ) -> DeviceRecord:
        """Store a push token; a token another user registered moves to this one (T10)."""

        async def handler(uow: UnitOfWork) -> tuple[DeviceRecord, NewEvent]:
            stored = await uow.identity.upsert_device(
                DeviceRecord(
                    id=self._ids.new_id(),
                    user_id=user_id,
                    expo_push_token=expo_push_token,
                    platform=platform,
                    dual_capture=dual_capture,
                    os_version=os_version,
                    app_version=app_version,
                    last_seen_at=self._clock.now(),
                )
            )
            return stored, _event(
                "device_registered",
                user_id,
                device_id=str(stored.id),
                dual_capture=dual_capture,
            )

        device, _ = await run_command(self._uow_factory, self._clock, handler)
        return device

    async def remove_device(self, user_id: UUID, device_id: UUID) -> None:
        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            if not await uow.identity.delete_device(user_id, device_id):
                raise NotFound
            return None, _event("device_removed", user_id, device_id=str(device_id))

        await run_command(self._uow_factory, self._clock, handler)

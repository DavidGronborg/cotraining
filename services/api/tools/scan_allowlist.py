"""The literal scan's allowlist: one file, one reason per entry, no inline waivers.

``ALLOWED_VALUES`` are allowed anywhere. ``ALLOWED_SITES`` are allowed only in the named file
(path relative to ``services/api``). A site entry that no longer matches a literal fails
``tests/test_scan.py::test_no_allowed_site_is_stale``. Add an entry only for a number that is
not a rule; a rule belongs in ``cotraining.settings``.
"""

from __future__ import annotations

ALLOWED_VALUES: dict[int | float, str] = {
    0: "zero and identity",
    1: "unit step and identity",
    -1: "last index",
}

ALLOWED_SITES: dict[tuple[str, int | float], str] = {
    ("cotraining/http/openapi.py", 2): "JSON indent width of the schema dump, not a rule",
    ("cotraining/adapters/analytics/posthog.py", 200): (
        "PostHog's capture API limit on a distinct id, the provider's, not a CoTraining rule"
    ),
    # The pair chat (W12a, wp4b-pair-chat-api).
    ("cotraining/domain/chat.py", 4): "base64 block width for the cursor's padding, not a rule",
    ("cotraining/app/chat/model.py", 50): "the chat list's default page size, a transport bound",
    ("cotraining/app/chat/model.py", 100): "the chat list's maximum page size, a transport bound",
    # 1000 became a settings default with push_receipt_ids_max (W14c, wp7-expo-push-sender).
    ("cotraining/adapters/auth/ids.py", 1000): "milliseconds per second for UUIDv7, not a rule",
    ("cotraining/adapters/db/stats.py", 1000): "the replay read's page size, a query bound",
    # The media pipeline (W14a, wp4-media-pipeline).
    ("cotraining/adapters/azure/queue.py", 32): (
        "Azure Queue's Get Messages limit per call, the provider's, not a CoTraining rule"
    ),
}

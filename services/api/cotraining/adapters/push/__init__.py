"""The push delivery adapter (W14c, ``wp7-expo-push-sender``; cotraining-D12 amends D6).

``expo.ExpoPushSender`` is the production ``PushSender`` and ``PushReceiptCheck``: it posts a
row's pushes to the Expo push service in batches and maps Expo's tickets and receipts onto the
outbox outcomes. ``transport.UrllibTransport`` is its one HTTP client (the standard library; no
dependency). ``config`` names the switch: the tick gets a sender only when
``COTRAINING_PUSH_SENDER`` is ``expo``, so it is off by default and compose stays idle. Nothing in
this package logs, and no repr or error names the access token, a device token or a body.
"""

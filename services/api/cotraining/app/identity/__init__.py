"""Identity commands (W3, ``wp1-identity-api``): sign-in, tokens, magic links, profile, devices.

Every state change runs through ``cotraining.app.events.run_command`` and writes exactly one event
(AC-X2); a refused request writes nothing. Projection rows go through ``uow.identity``.
"""

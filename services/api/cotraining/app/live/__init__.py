"""The live channel ``/v1/live`` (W14e, wp4-live-channel; E4-6, ARCHITECTURE 4, cotraining-D12).

A hint channel: REST is the truth. ``signals`` maps a committed event to frames by a closed,
allow-listed table and encodes the ``ct_live`` notification payload; ``run_command`` publishes them
with ``pg_notify`` inside the command's transaction, so Postgres delivers them on commit only.
``access`` answers who may follow a pact or a session (block-aware, the ``not_found`` rule of
``require_member`` and ``require_session_member``); ``hub`` is one replica's registry and fan-out
over a ``NotificationSource``; ``protocol`` runs one socket (first-frame auth, the limits). The
route is ``cotraining.http.live``. After any reconnect the client reads the state over HTTP.
"""

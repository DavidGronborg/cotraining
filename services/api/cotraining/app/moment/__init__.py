"""The moment job's application layer (W15b, wp4-moment-job; ADR-01 as amended; E4-5).

``service``: one execution's pass over the due moments and each moment's fire, ack wait, push,
window and missed record. ``wake``: the tick's rate-limited doorbell that starts an execution.
"""

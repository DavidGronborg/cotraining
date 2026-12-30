"""Triggers, nudges and call-outs (W12a, ``wp7-triggers-nudges``; E7-2 to E7-4).

``tick.NotifyTick`` is the tick's step that enqueues the schedule-driven reminders;
``service.NudgeService`` the member's nudge and call-out commands. Both write the outbox only,
through ``cotraining.app.outbox.enqueue_push`` inside ``run_command``, with the quiet policy of
``cotraining.domain.notify.POLICY``; nothing is sent here (D6).
"""

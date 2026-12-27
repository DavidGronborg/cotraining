"""The manual check-in (W7, wp5-manual-checkin-api; cotraining-D8): the pre-gate mode of WP5.

``cotraining.app.checkin.commands.CheckInService`` holds the owner's start and end and the
partner's approve and dispute of a planned session addressed by id;
``cotraining.app.checkin.tick.CheckInTick`` holds the tick's auto-end, expire-dispute,
mark-missed, auto-approve and week-close steps. ``PlanningLiveSessions`` answers the pact
service's live-session question from the sessions (AC-2.4).
"""

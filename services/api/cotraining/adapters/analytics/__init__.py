"""The analytics adapters (W12b, wp10-metrics-analytics).

``noop.NoopAnalytics`` is the default; ``posthog.PostHogEuAnalytics`` builds one PostHog EU
capture request per event and hands it to an injected transport. Nothing here makes a network
call: no transport exists in this repository, and adding one is a later slice (D6 HTTP-client
line).
"""

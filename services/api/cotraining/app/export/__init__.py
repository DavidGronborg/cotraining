"""The data export (W10, wp9-erasure-export-retention; AC-9.2, GDPR Art. 15 and 20).

``builder.build_export`` packs the user's rows into a deterministic zip; ``service.ExportService``
requests one (``POST /v1/me/export``), stores it through the ``ExportSink`` port and reads it back
for its own user until it expires. Before the WP4 gate the zip holds rows only (no snaps) and is
built in the API; the media job and the blob sink are the named follow-up (D6).
"""

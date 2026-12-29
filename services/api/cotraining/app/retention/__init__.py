"""Retention in the tick (W10, wp9-erasure-export-retention; AC-9.3, RETENTION.md).

``tick.RetentionTick`` prunes what has outlived its retention among the tables that exist before
the WP4 gate, and leaves every row a legal hold names. Media expiry runs through the
``AssetRetention`` port: no ``media_assets`` table exists yet (D6).
"""

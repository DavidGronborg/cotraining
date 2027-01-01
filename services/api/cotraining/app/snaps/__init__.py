"""The media pipeline's application layer (W14a, wp4-media-pipeline; AC-4.1 to AC-4.4).

``commands.SnapService`` issues the upload URL, completes an upload and signs a member's read URL;
``processor.MediaProcessor`` is the media job's step (claim, re-encode, write the renditions,
delete the raw upload); ``images.render`` is the Pillow re-encode; ``warm.WarmMedia`` runs the
processor from the moment job while it waits out a window (integration round 3, RT2).
"""

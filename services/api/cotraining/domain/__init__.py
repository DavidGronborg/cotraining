"""The pure domain (ARCHITECTURE 2.2).

No I/O, no clock, no random, no framework import. Time arrives as a ``datetime`` argument from an
injected ``Clock``; randomness arrives from an injected ``RandomSource``; numbers arrive in a
``Settings`` argument. ``tools/scan.py`` fails the check on a wall-clock or global-random call in
this package (AC-X4) and on a settings default written as a literal (AC-X1).
"""

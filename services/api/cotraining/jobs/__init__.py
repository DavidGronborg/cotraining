"""Job entrypoints (ARCHITECTURE 2.2): thin shells that compose adapters and call the app layer.

In W0 they are idle heartbeat loops: no queue is consumed and no I/O beyond the heartbeat file
(D6). Jobs may read the wall clock; they are not domain code.
"""

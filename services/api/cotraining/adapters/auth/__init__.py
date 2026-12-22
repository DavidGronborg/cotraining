"""Authentication adapters: access tokens, provider ID-token verification, the magic-link sender,
row ids and the dev sign-in policy (W3, ``wp1-identity-api``).

Configuration that is not a number is read from the environment in ``config``; numbers come from
``cotraining.settings``. No key, passphrase or token is ever written in this package.
"""

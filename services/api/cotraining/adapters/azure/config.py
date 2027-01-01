"""The storage account and the identity the Azure adapters use (W14a, wp4-media-pipeline).

Hosted, ``infra/main.bicep`` gives every container ``CT_STORAGE_ACCOUNT`` (the account's name) and
``AZURE_CLIENT_ID`` (the user-assigned identity ``id-cotraining``) in ``sharedEnv``; the identity
holds Storage Blob Data Contributor and Storage Queue Data Contributor on the account. Unset
``CT_STORAGE_ACCOUNT`` means no storage: the media routes answer 503, erasure deletes no blob and
the media job stays the idle heartbeat. No key, connection string or SAS is read: the account has
shared-key access off. Importing this module reads nothing and opens nothing; the credential is
built on first use.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping

from azure.core.credentials import TokenCredential
from azure.identity import DefaultAzureCredential

STORAGE_ACCOUNT_ENV = "CT_STORAGE_ACCOUNT"
CLIENT_ID_ENV = "AZURE_CLIENT_ID"
# A storage account name is 3 to 24 lower-case letters and digits (Azure's rule, not ours).
_ACCOUNT_NAME = re.compile(r"[a-z0-9]{3,24}")
# The OAuth scope of Azure Storage, for the queue's bearer token.
STORAGE_SCOPE = "https://storage.azure.com/.default"


def storage_account(environ: Mapping[str, str] | None = None) -> str | None:
    """The storage account's name from ``CT_STORAGE_ACCOUNT`` in ``environ`` (the process
    environment by default); ``None`` when unset or not a valid account name (it goes into a
    host name)."""
    env: Mapping[str, str] = os.environ if environ is None else environ
    name = env.get(STORAGE_ACCOUNT_ENV, "").strip()
    return name if _ACCOUNT_NAME.fullmatch(name) else None


def blob_url(account: str) -> str:
    return f"https://{account}.blob.core.windows.net"


def queue_url(account: str) -> str:
    return f"https://{account}.queue.core.windows.net"


def credential(environ: Mapping[str, str] | None = None) -> TokenCredential:
    """The managed identity hosted (``AZURE_CLIENT_ID`` in ``environ``, the process environment by
    default, so one environment decides both the account and the identity), the developer's
    sign-in locally."""
    env: Mapping[str, str] = os.environ if environ is None else environ
    client_id = env.get(CLIENT_ID_ENV) or None
    return DefaultAzureCredential(managed_identity_client_id=client_id)

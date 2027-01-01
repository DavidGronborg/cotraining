"""The Azure adapters (ARCHITECTURE 2.2): the only package under ``cotraining`` that imports
``azure.*`` (``tests/test_azure_blobs.py`` guards it).

The package rule (DECISIONS W14a item 22, integration round 3 of wp4-media-pipeline): queues are
REST over the standard library, and the Azure SDK is used only where signing needs it.

- ``queue.AzureQueueWake`` (W15b, wp4-moment-job): the moment job's doorbell on ``moment-fires``,
  async, with a token from the Container Apps identity endpoint through an injected transport.
- ``queue.AzureQueueWakeup`` (W14a, wp4-media-pipeline): the media job's wake-up on
  ``media-jobs``, blocking, with a token from an ``azure.core`` credential.
- ``blobs.AzureBlobStore`` and ``blobs.AzureBlobEraser`` (W14a): Azure Blob over the SDK, because
  user-delegation SAS needs it.
- ``config``: the storage account and managed-identity environment names (defined only there),
  the storage scope and the lazily built credential.

The two queue token paths stay separate until S-2's hosted VERIFY of the doorbell; unifying them is
a named follow-up. No account key, connection string or SAS token is read from anywhere.
"""

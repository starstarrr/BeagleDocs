"""The async Azure SDK clients (.aio) need aiohttp at runtime; local runs use disk storage and never notice."""

from __future__ import annotations

import pytest


def test_async_azure_clients_have_their_http_transport() -> None:
    pytest.importorskip("azure.storage.blob")
    import aiohttp  # noqa: F401
    from azure.core.pipeline.transport import AioHttpTransport
    from azure.identity.aio import DefaultAzureCredential  # noqa: F401
    from azure.storage.blob.aio import BlobServiceClient

    client = BlobServiceClient("https://example.blob.core.windows.net", credential=None)
    assert isinstance(client._pipeline._transport, AioHttpTransport)

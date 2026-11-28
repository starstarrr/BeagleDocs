"""Blob storage for original uploads: local filesystem in dev/test, Azure Blob Storage in prod."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Protocol

from papertrail.core.config import Settings, get_settings


class BlobStore(Protocol):
    async def put(self, key: str, data: bytes, content_type: str) -> None: ...
    async def get(self, key: str) -> bytes: ...
    async def delete(self, key: str) -> None: ...


class LocalBlobStore:
    def __init__(self, root: str) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        p = (self.root / key).resolve()
        if not p.is_relative_to(self.root):  # keys are server-generated, but never trust a path
            raise ValueError("invalid blob key")
        return p

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        p = self._path(key)
        await asyncio.to_thread(p.parent.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(p.write_bytes, data)

    async def get(self, key: str) -> bytes:
        return await asyncio.to_thread(self._path(key).read_bytes)

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(self._path(key).unlink, missing_ok=True)


class AzureBlobStore:
    """Uses DefaultAzureCredential (managed identity in Container Apps); no connection string needed."""

    def __init__(self, settings: Settings) -> None:
        from azure.identity.aio import DefaultAzureCredential
        from azure.storage.blob.aio import BlobServiceClient

        self._service = BlobServiceClient(
            settings.azure_storage_account_url, credential=DefaultAzureCredential()
        )
        self._container = settings.azure_storage_container

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        from azure.storage.blob import ContentSettings

        blob = self._service.get_blob_client(self._container, key)
        await blob.upload_blob(
            data, overwrite=True, content_settings=ContentSettings(content_type=content_type)
        )

    async def get(self, key: str) -> bytes:
        blob = self._service.get_blob_client(self._container, key)
        stream = await blob.download_blob()
        return bytes(await stream.readall())

    async def delete(self, key: str) -> None:
        blob = self._service.get_blob_client(self._container, key)
        await blob.delete_blob(delete_snapshots="include")


_store: BlobStore | None = None


def get_store() -> BlobStore:
    global _store
    if _store is None:
        s = get_settings()
        _store = AzureBlobStore(s) if s.storage_backend == "azure_blob" else LocalBlobStore(s.storage_dir)
    return _store

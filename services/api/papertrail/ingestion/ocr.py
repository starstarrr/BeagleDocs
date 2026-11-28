"""OCR for scanned PDFs and photos via Azure AI Document Intelligence (prebuilt-read).

Keyless: authenticates with DefaultAzureCredential (managed identity in Azure, `az login` locally). Returns one
string per page so evidence offsets still map to the right page. Never logs document content.
"""

from __future__ import annotations

import asyncio
import io
from typing import Protocol

from papertrail.core.config import get_settings
from papertrail.core.errors import AppError, UpstreamError

OCR_TIMEOUT_S = 90


class OcrError(AppError):
    code = "ocr_failed"


class OcrClient(Protocol):
    name: str

    async def read(self, data: bytes, mime: str) -> list[str]: ...


class AzureDocumentIntelligence:
    name = "azure-docintel-read"

    def __init__(self, endpoint: str) -> None:
        self.endpoint = endpoint

    async def read(self, data: bytes, mime: str) -> list[str]:
        from azure.ai.documentintelligence.aio import DocumentIntelligenceClient
        from azure.core.exceptions import AzureError
        from azure.identity.aio import DefaultAzureCredential

        credential = DefaultAzureCredential()
        try:
            async with DocumentIntelligenceClient(self.endpoint, credential) as client:
                poller = await client.begin_analyze_document("prebuilt-read", io.BytesIO(data))
                result = await asyncio.wait_for(poller.result(), OCR_TIMEOUT_S)
        except TimeoutError as e:
            raise UpstreamError("OCR timed out", code="ocr_timeout") from e
        except AzureError as e:
            raise UpstreamError("OCR service error", code="ocr_error") from e
        finally:
            await credential.close()
        pages = sorted(result.pages or [], key=lambda p: p.page_number)
        return ["\n".join(line.content for line in (p.lines or [])) for p in pages]


_override: OcrClient | None = None


def get_ocr() -> OcrClient | None:
    """The configured OCR client, or None when OCR is not set up (callers fail with ocr_not_configured)."""
    if _override is not None:
        return _override
    endpoint = get_settings().docintel_endpoint
    return AzureDocumentIntelligence(endpoint) if endpoint else None


def set_ocr(client: OcrClient | None) -> None:
    """Test hook."""
    global _override
    _override = client

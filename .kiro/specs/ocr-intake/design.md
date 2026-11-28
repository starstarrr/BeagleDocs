# Design: OCR intake

- `papertrail/ingestion/ocr.py`: `class OcrClient(Protocol): async def read(data: bytes, mime: str) -> list[str]`;
  `AzureDocumentIntelligence(OcrClient)` using `azure.ai.documentintelligence.aio.DocumentIntelligenceClient`
  and `DefaultAzureCredential`; `get_ocr() -> OcrClient | None` (None when `PAPERTRAIL_DOCINTEL_ENDPOINT` unset).
- `ingestion/sniff.py`: add PNG (`\x89PNG`), JPEG (`\xff\xd8\xff`), TIFF (`II*\x00`, `MM\x00*`).
- `ingestion/parsers.py`: `ParseError(code="no_text")` stays; `pipeline.py` catches it for PDFs/images and calls
  OCR when available.
- `core/config.py`: `docintel_endpoint: str = ""`.
- `infra/terraform/main.tf`: optional `azurerm_cognitive_account` kind `FormRecognizer` + role
  "Cognitive Services User" for the app identity (variable `enable_ocr`, default false).
- Tests: `tests/unit/test_ocr.py` with a fake client injected via `get_ocr` monkeypatch.

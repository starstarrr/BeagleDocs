# Requirements: OCR intake (scanned PDFs and photos)

> Ready for the owner to implement **in the Kiro IDE** (spec view → "Start task"). Not implemented yet.

## Introduction
Many important letters arrive as scans or phone photos. Today PaperTrail rejects them with `no_text`. This
feature extracts text with Azure AI Document Intelligence (`prebuilt-read`) when configured, keeping page
numbers so evidence still points to the right page, and falls back to a clear error when it is not configured.

## Requirement 1: Accept images and scanned PDFs
1. WHEN a PNG, JPEG or TIFF is uploaded THEN the sniffer SHALL detect it from magic bytes and accept it.
2. WHEN a PDF yields no text from `pypdf` AND OCR is configured THEN the worker SHALL send it to OCR.
3. IF OCR is not configured THEN the document SHALL fail with `ocr_not_configured` and a message telling the user
   to upload a text PDF.

## Requirement 2: OCR adapter
1. The system SHALL call Document Intelligence `prebuilt-read` through the official `azure-ai-documentintelligence`
   SDK with `DefaultAzureCredential` (keyless; managed identity in Azure).
2. The adapter SHALL return one text string per page, in page order.
3. WHEN the service returns an error or times out (60 s) THEN the job SHALL retry with backoff (existing queue)
   and, after max attempts, mark the document `failed` with `ocr_failed`.
4. The adapter SHALL never log document content.

## Requirement 3: Limits and cost
1. Files sent to OCR SHALL be at most 20 MB and 50 pages; larger files fail with `too_many_pages`.
2. Each OCR'd page SHALL count toward the user's daily AI budget (1 page = 1,000 tokens equivalent).

## Requirement 4: Tests
1. Unit tests with a fake OCR client (no network) for: image accepted, scanned PDF routed to OCR, not-configured
   error, page ordering, timeout → retryable error.

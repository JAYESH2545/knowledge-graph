class IngestionError(Exception):
    """Base error for document ingestion failures."""


class UnsupportedDocumentTypeError(IngestionError):
    """Raised when an uploaded file has an unsupported extension or media type."""


class DocumentTooLargeError(IngestionError):
    """Raised when uploaded content exceeds the configured maximum byte limit."""


class EmptyDocumentError(IngestionError):
    """Raised when a document or its extracted text is empty."""


class MalformedDocumentError(IngestionError):
    """Raised when a document cannot be decoded or parsed safely."""


class InvalidChunkConfigError(IngestionError):
    """Raised when chunk_size or chunk_overlap configuration is invalid."""

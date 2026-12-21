import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from memory_ai.api.routes import (
    ai_router,
    conversations_router,
    database_router,
    documents_router,
    messages_router,
    users_router,
)
from memory_ai.core.ai_errors import AIConfigurationError, AIProviderError
from memory_ai.core.config import settings
from memory_ai.ingestion.exceptions import (
    DocumentTooLargeError,
    EmptyDocumentError,
    InvalidChunkConfigError,
    MalformedDocumentError,
    UnsupportedDocumentTypeError,
)
from memory_ai.services.exceptions import ConflictError, NotFoundError

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Memory-Centric AI backend API. "
        "Note: user_id parameters scope resource ownership during development "
        "and do not provide authentication."
    ),
    debug=False,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(NotFoundError)
def handle_not_found(_request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc)},
    )


@app.exception_handler(ConflictError)
def handle_conflict(_request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": str(exc)},
    )


@app.exception_handler(AIConfigurationError)
@app.exception_handler(AIProviderError)
def handle_ai_error(_request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": str(exc)},
    )


@app.exception_handler(UnsupportedDocumentTypeError)
def handle_unsupported_document(
    _request: Request,
    exc: UnsupportedDocumentTypeError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        content={"detail": str(exc)},
    )


@app.exception_handler(DocumentTooLargeError)
def handle_document_too_large(
    _request: Request,
    exc: DocumentTooLargeError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
        content={"detail": str(exc)},
    )


@app.exception_handler(EmptyDocumentError)
@app.exception_handler(MalformedDocumentError)
@app.exception_handler(InvalidChunkConfigError)
def handle_bad_document_request(
    _request: Request,
    exc: Exception,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)},
    )


@app.exception_handler(Exception)
def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled API request error", exc_info=exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected server error occurred."},
    )


@app.get("/")
def root():
    return {
        "message": "Welcome to Memory-Centric AI",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": settings.APP_NAME,
    }


app.include_router(database_router)
app.include_router(ai_router)
app.include_router(users_router)
app.include_router(conversations_router)
app.include_router(messages_router)
app.include_router(documents_router)

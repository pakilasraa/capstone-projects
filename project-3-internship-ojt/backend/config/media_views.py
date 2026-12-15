"""Stream private Blob files to holders of a valid signed link."""

from pathlib import PurePosixPath

from django.http import Http404, StreamingHttpResponse
from django.views.decorators.http import require_GET
from vercel.blob import sync as blob
from vercel.blob.errors import BlobNotFoundError

from config.blob_storage import VercelBlobStorage, media_token_is_valid

# Types a browser may show inline. Anything else (Word files) downloads.
_INLINE_TYPES = {"application/pdf", "image/jpeg", "image/png", "image/webp"}


def _close_after(download_context, download):
    try:
        yield from download
    finally:
        download_context.__exit__(None, None, None)


@require_GET
def serve_media(request, name):
    token = request.GET.get("token", "")
    if not token or not media_token_is_valid(name, token):
        raise Http404("File not found.")

    download_context = blob.stream_blob(name, access=VercelBlobStorage.access)
    try:
        download = download_context.__enter__()
    except BlobNotFoundError:
        raise Http404("File not found.") from None

    metadata = download.metadata
    content_type = metadata.content_type or "application/octet-stream"
    response = StreamingHttpResponse(
        _close_after(download_context, download),
        content_type=content_type,
    )
    filename = PurePosixPath(name).name.replace('"', "")
    disposition = "inline" if content_type in _INLINE_TYPES else "attachment"
    response["Content-Disposition"] = f'{disposition}; filename="{filename}"'
    if metadata.size is not None:
        response["Content-Length"] = str(metadata.size)
    response["Cache-Control"] = "private, max-age=300"
    # Only PDFs and images open inline; nosniff stops the browser from
    # treating any upload as HTML or script.
    response["X-Content-Type-Options"] = "nosniff"
    return response

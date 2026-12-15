"""Django file storage backed by a private Vercel Blob store.

Files are never public. ``url()`` returns a short-lived signed link to this
Django app (``/media/<name>?token=...``), and ``config.media_views.serve_media``
streams the file from Blob after checking the signature. Only users who can
see a request receive its attachment links in API responses and office pages,
and each link expires after ``MEDIA_LINK_MAX_AGE`` seconds.

The SDK reads ``BLOB_READ_WRITE_TOKEN`` from the environment, which Vercel sets
when the Blob store is connected to the project.
"""

from urllib.parse import quote, urlencode

from django.conf import settings
from django.core import signing
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible
from vercel.blob import sync as blob
from vercel.blob.errors import BlobNotFoundError

_SIGNING_SALT = "config.blob_storage.media"


def sign_media_name(name):
    """Return a token that proves this server issued a link for ``name``."""
    signed = signing.TimestampSigner(salt=_SIGNING_SALT).sign(name)
    return signed[len(name) + 1 :]


def media_token_is_valid(name, token):
    try:
        signing.TimestampSigner(salt=_SIGNING_SALT).unsign(
            f"{name}:{token}",
            max_age=settings.MEDIA_LINK_MAX_AGE,
        )
    except signing.BadSignature:
        return False
    return True


@deconstructible
class VercelBlobStorage(Storage):
    access = "private"

    def _open(self, name, mode="rb"):
        if "w" in mode or "a" in mode:
            raise ValueError("Blob files are read-only; save a new file instead.")
        result = blob.get_blob(name, access=self.access)
        return ContentFile(result.body, name=name)

    def _save(self, name, content):
        if hasattr(content, "seek"):
            content.seek(0)
        data = content.read()
        content_type = getattr(content, "content_type", None) or getattr(
            getattr(content, "file", None), "content_type", None
        )
        # A random suffix means a name is never reused. Blob can keep
        # answering "not found" for a while after a name is deleted, so
        # reusing one would break the new file's link.
        result = blob.put_blob(
            name,
            data,
            access=self.access,
            content_type=content_type,
            add_random_suffix=True,
        )
        return result.pathname

    def exists(self, name):
        try:
            blob.head_blob(name)
        except BlobNotFoundError:
            return False
        return True

    def delete(self, name):
        if not name:
            return
        try:
            blob.delete_blob(name)
        except BlobNotFoundError:
            pass

    def size(self, name):
        return blob.head_blob(name).size

    def get_modified_time(self, name):
        return blob.head_blob(name).uploaded_at

    def url(self, name):
        query = urlencode({"token": sign_media_name(name)})
        return f"/{settings.MEDIA_URL.strip('/')}/{quote(name)}?{query}"

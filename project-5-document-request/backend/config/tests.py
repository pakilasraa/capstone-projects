from contextlib import contextmanager
from types import SimpleNamespace
from urllib.parse import unquote
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.http import Http404
from vercel.blob.errors import BlobNotFoundError

from config import blob_storage, media_views
from config.blob_storage import VercelBlobStorage, media_token_is_valid, sign_media_name


@override_settings(MEDIA_URL="media/", MEDIA_LINK_MAX_AGE=3600)
class VercelBlobStorageTests(SimpleTestCase):
    def test_save_uploads_private_blob_and_returns_name(self):
        storage = VercelBlobStorage()
        upload = SimpleUploadedFile("proof.pdf", b"%PDF-1.4 data", content_type="application/pdf")
        stored = SimpleNamespace(pathname="request_attachments/2026/12/proof-Ab12Cd.pdf")
        with mock.patch.object(blob_storage.blob, "put_blob", return_value=stored) as put_blob:
            name = storage._save("request_attachments/2026/12/proof.pdf", upload)
        self.assertEqual(name, "request_attachments/2026/12/proof-Ab12Cd.pdf")
        put_blob.assert_called_once_with(
            "request_attachments/2026/12/proof.pdf",
            b"%PDF-1.4 data",
            access="private",
            content_type="application/pdf",
            add_random_suffix=True,
        )

    def test_exists_is_false_when_blob_is_missing(self):
        storage = VercelBlobStorage()
        with mock.patch.object(blob_storage.blob, "head_blob", side_effect=BlobNotFoundError("missing")):
            self.assertFalse(storage.exists("avatars/none.png"))

    def test_url_is_a_signed_django_link(self):
        url = VercelBlobStorage().url("avatars/2026/12/me.png")
        self.assertTrue(url.startswith("/media/avatars/2026/12/me.png?token="))
        token = unquote(url.split("token=", 1)[1])
        self.assertTrue(media_token_is_valid("avatars/2026/12/me.png", token))
        self.assertFalse(media_token_is_valid("avatars/2026/12/other.png", token))


@override_settings(MEDIA_LINK_MAX_AGE=3600)
class ServeMediaTests(SimpleTestCase):
    def _download(self, body, content_type):
        download = mock.MagicMock()
        download.__iter__.return_value = iter([body])
        download.metadata = SimpleNamespace(content_type=content_type, size=len(body))

        @contextmanager
        def opener(name, access):
            self.assertEqual(access, "private")
            yield download

        return opener

    def test_valid_link_streams_the_file_inline(self):
        name = "request_attachments/2026/12/proof.pdf"
        request = RequestFactory().get("/media/x", {"token": sign_media_name(name)})
        with mock.patch.object(media_views.blob, "stream_blob", self._download(b"%PDF", "application/pdf")):
            response = media_views.serve_media(request, name)
            body = b"".join(response.streaming_content)
        self.assertEqual(body, b"%PDF")
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response["Content-Disposition"].startswith("inline;"))

    def test_word_files_download_instead_of_opening(self):
        name = "request_attachments/2026/12/form.docx"
        request = RequestFactory().get("/media/x", {"token": sign_media_name(name)})
        docx = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        with mock.patch.object(media_views.blob, "stream_blob", self._download(b"PK", docx)):
            response = media_views.serve_media(request, name)
        self.assertTrue(response["Content-Disposition"].startswith("attachment;"))

    def test_missing_or_wrong_token_is_not_found(self):
        name = "request_attachments/2026/12/proof.pdf"
        for token in ["", sign_media_name("request_attachments/2026/12/other.pdf")]:
            request = RequestFactory().get("/media/x", {"token": token})
            with self.assertRaises(Http404):
                media_views.serve_media(request, name)

    @override_settings(MEDIA_LINK_MAX_AGE=0)
    def test_expired_link_is_not_found(self):
        name = "avatars/2026/12/me.png"
        token = sign_media_name(name)
        with mock.patch("django.core.signing.time.time", return_value=10**10):
            self.assertFalse(media_token_is_valid(name, token))

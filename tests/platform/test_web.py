import asyncio
import time
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from workspace_toolkit.auth import SCOPE, SESSION, Auth
from workspace_toolkit.config import Settings
from workspace_toolkit.errors import ToolkitError
from workspace_toolkit.package import PPTX_MIME
from workspace_toolkit.web import create_app


def configured(**kwargs):
    return Settings(
        client_id="test-client",
        client_secret="test-secret",  # pragma: allowlist secret -- synthetic fixture
        session_key=Fernet.generate_key().decode(),
        **kwargs,
    )


def signed_client(settings):
    app = create_app(settings)
    client = TestClient(app, base_url=settings.base_url)
    data = {"access_token": "not-a-real-token", "expires": time.time() + 3600, "csrf": "test-csrf"}
    client.cookies.set(SESSION, app.state.auth.seal(data))
    return client


def test_oauth_state_and_pkce():
    auth = Auth(configured())
    url, state = auth.start()
    query = parse_qs(urlsplit(url).query)
    # drive.file only: Apps Script (to add macros to a converted Sheet) is a
    # sensitive scope, asked for only by `start(scripts=True)`.
    assert query["scope"] == [SCOPE]
    assert query["code_challenge_method"] == ["S256"]
    assert state["verifier"] not in url
    assert "test-secret" not in url
    assert "not-a-real-token" not in auth.seal({"access_token": "not-a-real-token"})


def test_auth_rejects_tampering_and_expiry():
    auth = Auth(configured())
    token = auth.seal({"value": 1})
    with pytest.raises(ToolkitError):
        auth.open(token[:-10] + "tampered", 600)
    expired = auth.box.encrypt_at_time(b"{}", int(time.time()) - 700).decode()
    with pytest.raises(ToolkitError):
        auth.open(expired, 600)
    invalid_shape = auth.box.encrypt(b"[]").decode()
    with pytest.raises(ToolkitError):
        auth.open(invalid_shape, 600)


@pytest.mark.parametrize(
    "session_data",
    [
        {"access_token": "", "expires": 9999999999, "csrf": "csrf"},
        {"access_token": "token", "expires": "invalid", "csrf": "csrf"},
        {"access_token": "token", "expires": 9999999999, "csrf": 123},
    ],
)
def test_invalid_session_payload_is_rejected(session_data):
    settings = configured()
    app = create_app(settings)
    client = TestClient(app, base_url=settings.base_url)
    client.cookies.set(SESSION, app.state.auth.seal(session_data))
    assert client.get("/api/session").json()["signedIn"] is False


def test_oauth_wrong_state_never_contacts_google():
    auth = Auth(configured())
    _, state = auth.start()

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(lambda r: pytest.fail("contacted Google"))
        ) as client:
            with pytest.raises(ToolkitError, match="verified"):
                await auth.exchange("code", "wrong", auth.seal(state), client)

    asyncio.run(run())


def test_oauth_exchange():
    auth = Auth(configured())
    _, state = auth.start()

    def handler(request):
        assert b"code_verifier=" in request.content
        return httpx.Response(
            200,
            json={
                "access_token": "fake-access",
                "token_type": "Bearer",
                "scope": SCOPE,
                "expires_in": 3600,
            },
        )

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await auth.exchange("code", state["state"], auth.seal(state), client)

    result = asyncio.run(run())
    assert result["access_token"] == "fake-access"
    assert result["csrf"]


@pytest.mark.parametrize("access_token", [None, "", 123])
def test_oauth_rejects_invalid_access_token(access_token):
    auth = Auth(configured())
    _, state = auth.start()

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    200,
                    json={
                        "access_token": access_token,
                        "token_type": "Bearer",
                        "scope": SCOPE,
                        "expires_in": 3600,
                    },
                )
            )
        ) as client:
            with pytest.raises(ToolkitError) as error:
                await auth.exchange("code", state["state"], auth.seal(state), client)
            assert error.value.code == "oauth_failed"

    asyncio.run(run())


def test_secure_cookie_headers():
    settings = configured(base_url="https://example.test")
    client = TestClient(create_app(settings), base_url=settings.base_url)
    response = client.get("/auth/start", follow_redirects=False)
    assert response.status_code == 302
    cookie = response.headers["set-cookie"]
    assert "Secure" in cookie and "HttpOnly" in cookie and "SameSite=lax" in cookie
    assert response.headers["referrer-policy"] == "no-referrer"


def test_web_auth_csrf_and_host(pptx):
    settings = configured()
    client = TestClient(create_app(settings), base_url=settings.base_url)
    assert client.post("/api/analyse").status_code == 401
    client = signed_client(settings)
    assert client.post("/api/analyse").status_code == 403
    assert (
        client.post(
            "/api/analyse", headers={"X-CSRF-Token": "test-csrf", "Origin": "https://evil.invalid"}
        ).status_code
        == 403
    )
    assert client.get("/healthz", headers={"Host": "evil.invalid"}).status_code == 400


def test_web_preflight_cleanup_and_hash_guard(pptx, tmp_path):
    work = tmp_path / "jobs"
    work.mkdir()
    settings = configured(temp_dir=str(work))
    client = signed_client(settings)
    headers = {
        "Content-Type": PPTX_MIME,
        "X-Upload-Filename": "sample.pptx",
        "X-CSRF-Token": "test-csrf",
    }
    response = client.post("/api/analyse", content=pptx.read_bytes(), headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["pages"] == 2
    assert not list(work.iterdir())
    # A client that checked a file is held to it: a different file is refused.
    changed = {**headers, "X-Source-Sha256": "0" * 64}
    response = client.post("/api/convert", content=pptx.read_bytes(), headers=changed)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "source_changed"
    assert not list(work.iterdir())


def test_upload_stream_limit(tmp_path):
    client = signed_client(configured(max_upload_bytes=5, temp_dir=str(tmp_path)))
    response = client.post(
        "/api/analyse",
        content=iter([b"123", b"456"]),
        headers={
            "Content-Type": PPTX_MIME,
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
        },
    )
    assert response.status_code == 413
    assert not list(tmp_path.iterdir())


def test_no_stacktrace_or_credentials_on_unexpected_error(monkeypatch, pptx):
    async def failure(*args):
        raise RuntimeError("private document text and secret")

    monkeypatch.setattr("workspace_toolkit.web.preflight", failure)
    client = signed_client(configured())
    response = client.post(
        "/api/analyse",
        content=pptx.read_bytes(),
        headers={
            "Content-Type": PPTX_MIME,
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
        },
    )
    assert response.status_code == 500
    assert "private" not in response.text and "RuntimeError" not in response.text


def test_plaintext_nonlocal_configuration_rejected(monkeypatch):
    monkeypatch.setenv("PUBLIC_BASE_URL", "http://example.com")
    with pytest.raises(ValueError, match="HTTPS"):
        Settings.from_env()


def test_convert_refuses_a_sign_in_that_would_expire_mid_job(pptx):
    # Issue #52: a token with a few minutes left was accepted, and ran out
    # partway through the uploads.
    settings = configured()
    app = create_app(settings)
    client = TestClient(app, base_url=settings.base_url)
    data = {
        "access_token": "not-a-real-token",
        "expires": time.time() + settings.job_timeout - 30,
        "csrf": "test-csrf",
    }
    client.cookies.set(SESSION, app.state.auth.seal(data))
    headers = {
        "Content-Type": PPTX_MIME,
        "X-Upload-Filename": "sample.pptx",
        "X-CSRF-Token": "test-csrf",
    }
    response = client.post("/api/convert", content=pptx.read_bytes(), headers=headers)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "session_expiring"
    # Checking a file needs no Google access, so it still works.
    assert (
        client.post("/api/analyse", content=pptx.read_bytes(), headers=headers).status_code == 200
    )


def test_what_happened_in_drive_reaches_the_report(monkeypatch, pptx):
    """Issue #70: a duplicate library folder is reported whichever format ran."""
    from dataclasses import replace

    from workspace_toolkit import web
    from workspace_toolkit.pipelines import resolve

    async def analysed(root, settings, fmt, **options):
        return {"source": {"sha256": "abc"}}

    async def converted(root, manifest, google, progress, original_name=""):
        google.warnings.append({"code": "library_duplicated", "message": "two folders"})
        return {"status": "completed", "warnings": [{"code": "own"}]}

    pipeline = replace(resolve("x.pptx"), convert=converted)
    monkeypatch.setattr(web, "preflight", analysed)
    monkeypatch.setattr(web, "resolve", lambda name: pipeline)
    client = signed_client(configured())
    response = client.post(
        "/api/convert",
        content=pptx.read_bytes(),
        headers={
            "Content-Type": PPTX_MIME,
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
            "X-Source-SHA256": "abc",
        },
    )
    assert response.status_code == 200, response.text
    assert [w["code"] for w in response.json()["warnings"]] == ["own", "library_duplicated"]


def test_the_report_saved_to_drive_is_the_report_shown(monkeypatch, pptx):
    """#121: the report used to be uploaded inside each pipeline, before web.py
    added what happened in Drive, the import-limit note and the pictures
    result, so the copy in Drive, where the notes are read, lacked all three."""
    import json
    from dataclasses import replace

    from workspace_toolkit import web
    from workspace_toolkit.pipelines import resolve

    async def analysed(root, settings, fmt, **options):
        result = root / "result"
        result.mkdir(parents=True, exist_ok=True)
        (result / "pictures.json").write_text(
            json.dumps(
                {"picturesCompressed": [{"part": "p"}], "bytesBefore": 9_000_000, "bytesAfter": 1}
            ),
            encoding="utf-8",
        )
        return {"source": {"sha256": "abc"}}

    async def converted(root, manifest, google, progress, original_name=""):
        google.warnings.append({"code": "library_duplicated", "message": "two folders"})
        return {
            "status": "completed_with_warnings",
            "folderUrl": "https://drive.google.com/drive/folders/folder-1",
            "warnings": [{"code": "own"}],
        }

    uploaded: list[dict] = []

    async def upload(self, path, name, mime, parent, **options):
        assert (name, parent) == ("Conversion report.json", "folder-1")
        uploaded.append(json.loads(path.read_text(encoding="utf-8")))
        return {"id": "report-1"}

    monkeypatch.setattr(web, "preflight", analysed)
    monkeypatch.setattr(web, "resolve", lambda name: replace(resolve("x.pptx"), convert=converted))
    monkeypatch.setattr(web, "IMPORT_LIMITS", {"pptx": ("Google Slides", 1)})
    monkeypatch.setattr(web.Google, "upload", upload)
    response = signed_client(configured()).post(
        "/api/convert",
        content=pptx.read_bytes(),
        headers={
            "Content-Type": PPTX_MIME,
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
            "X-Source-SHA256": "abc",
            "X-Compress-Pictures": "1",
        },
    )
    assert response.status_code == 200, response.text
    shown = response.json()

    assert len(uploaded) == 1, "the report is saved once"
    saved = uploaded[0]
    codes = [w["code"] for w in saved["warnings"]]
    assert codes == ["own", "beyond_import_limit", "library_duplicated", "pictures_compressed"]
    assert saved["warnings"] == shown["warnings"]
    assert saved["pictures"] == shown["pictures"]
    # Only the report's own link is known after it is saved.
    assert shown["reportUrl"] == "https://drive.google.com/file/d/report-1/view"
    assert {k: v for k, v in shown.items() if k != "reportUrl"} == saved


def test_session_advertises_picker_availability():
    signed_in = signed_client(configured(picker_api_key="test-picker-key"))
    body = signed_in.get("/api/session").json()
    assert body["pickerEnabled"] is True
    key = body["pickerApiKey"]
    assert key == "test-picker-key"  # pragma: allowlist secret -- synthetic fixture
    # A drive.file-scoped file grant via Picker needs setAppId(), verified
    # live against a real GCP project on 2026-09-28 -- without it, a picked
    # file downloads as "drive_file_unavailable" even though Picker itself
    # works. Google always builds a client ID as "<project number>-...", so
    # this is derived rather than configured separately.
    assert body["pickerAppId"] == "test"
    not_configured = signed_client(configured())
    body = not_configured.get("/api/session").json()
    assert body["pickerEnabled"] is False
    assert body["pickerApiKey"] == ""
    assert body["pickerAppId"] == ""


def test_the_csp_allows_what_picker_actually_needs():
    """Verified live against a real GCP project (2026-09-28). gapi's own
    picker widget sets inline style="..." attributes on elements it creates
    in this page, not just inside its iframe -- style-src needed
    'unsafe-inline' too, which the original (reasoned-not-observed) version
    of this CSP was missing."""
    signed_in = signed_client(configured(picker_api_key="test-picker-key"))
    csp = signed_in.get("/api/session").headers["content-security-policy"]
    assert "script-src 'self' https://apis.google.com" in csp
    assert "style-src 'self' https://fonts.googleapis.com 'unsafe-inline'" in csp
    assert "frame-src https://docs.google.com" in csp
    assert "connect-src 'self' https://www.googleapis.com" in csp
    not_configured = signed_client(configured())
    csp = not_configured.get("/api/session").headers["content-security-policy"]
    assert csp == (
        "default-src 'self'; script-src 'self'; "
        "style-src 'self' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; img-src 'self'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    )


def test_picker_token_route_is_unavailable_without_configuration():
    client = signed_client(configured())
    response = client.get("/api/picker-token")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "picker_unavailable"


def test_picker_token_route_returns_the_session_access_token():
    client = signed_client(configured(picker_api_key="test-picker-key"))
    response = client.get("/api/picker-token")
    assert response.status_code == 200
    assert response.json() == {"accessToken": "not-a-real-token"}


def test_a_drive_file_id_is_refused_when_picker_is_not_configured():
    client = signed_client(configured())
    response = client.post(
        "/api/analyse",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
            "X-Drive-File-Id": "drive123",
        },
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "picker_unavailable"


async def unsized(self, file_id):
    """Google.size for a test that fakes the download: Drive gives no size."""
    return None


def test_convert_downloads_a_drive_picked_file_instead_of_the_request_body(monkeypatch, pptx):
    """A Drive pick sends no body at all -- the server fetches the bytes
    itself by id (see Google.download), so nothing about the source ever
    passes through the browser twice."""
    from dataclasses import replace

    from workspace_toolkit import web
    from workspace_toolkit.pipelines import resolve

    seen = {}

    async def fake_download(self, file_id, destination, max_bytes):
        seen["file_id"] = file_id
        seen["max_bytes"] = max_bytes
        destination.write_bytes(pptx.read_bytes())
        return destination.stat().st_size

    async def analysed(root, settings, fmt, **options):
        return {"source": {"sha256": "abc"}}

    async def converted(root, manifest, google, progress, original_name=""):
        return {"status": "completed"}

    pipeline = replace(resolve("x.pptx"), convert=converted)
    monkeypatch.setattr(web.Google, "download", fake_download)
    monkeypatch.setattr(web.Google, "size", unsized)
    monkeypatch.setattr(web, "preflight", analysed)
    monkeypatch.setattr(web, "resolve", lambda name: pipeline)
    client = signed_client(configured(picker_api_key="test-picker-key"))
    response = client.post(
        "/api/convert",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
            "X-Drive-File-Id": "drive123",
            "X-Source-SHA256": "abc",
        },
    )
    assert response.status_code == 200, response.text
    assert seen["file_id"] == "drive123"


def test_an_empty_drive_file_is_refused_the_same_way_as_an_empty_upload(monkeypatch):
    from workspace_toolkit import web
    from workspace_toolkit.pipelines import resolve

    async def fake_download(self, file_id, destination, max_bytes):
        destination.touch()
        return 0

    monkeypatch.setattr(web.Google, "download", fake_download)
    monkeypatch.setattr(web.Google, "size", unsized)
    monkeypatch.setattr(web, "resolve", lambda name: resolve("x.pptx"))
    client = signed_client(configured(picker_api_key="test-picker-key"))
    response = client.post(
        "/api/analyse",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
            "X-Drive-File-Id": "drive123",
        },
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "empty_upload"


# ------------------------------------------------ no fixed size limit (#36)


def test_the_browser_is_told_there_is_no_limit():
    body = TestClient(create_app(configured()), base_url="http://localhost:8080")
    assert body.get("/api/session").json()["maxUploadBytes"] is None


def test_a_file_beyond_googles_import_limit_is_warned_about_not_refused(monkeypatch, pptx):
    from workspace_toolkit import web

    monkeypatch.setitem(web.IMPORT_LIMITS, "pptx", ("Google Slides", 100))
    client = signed_client(configured())
    response = client.post(
        "/api/analyse",
        content=pptx.read_bytes(),
        headers={
            "Content-Type": PPTX_MIME,
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
        },
    )
    assert response.status_code == 200, response.text
    codes = [w["code"] for w in response.json()["warnings"]]
    assert "beyond_import_limit" in codes


def test_a_file_within_googles_import_limit_gets_no_such_warning(pptx):
    client = signed_client(configured())
    response = client.post(
        "/api/analyse",
        content=pptx.read_bytes(),
        headers={
            "Content-Type": PPTX_MIME,
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
        },
    )
    assert "beyond_import_limit" not in [w["code"] for w in response.json()["warnings"]]


def _drive_convert(monkeypatch, reported_size, expires_in):
    """A Drive pick whose download reports `reported_size` bytes."""
    from dataclasses import replace

    from workspace_toolkit import web
    from workspace_toolkit.pipelines import resolve

    async def fake_download(self, file_id, destination, max_bytes):
        destination.write_bytes(b"x")
        return reported_size

    async def analysed(root, settings, fmt, **options):
        return {"source": {"sha256": "abc"}}

    async def converted(root, manifest, google, progress, original_name=""):
        return {"status": "completed"}

    monkeypatch.setattr(web.Google, "download", fake_download)
    monkeypatch.setattr(web.Google, "size", unsized)
    monkeypatch.setattr(web, "preflight", analysed)
    monkeypatch.setattr(web, "resolve", lambda name: replace(resolve("x.pptx"), convert=converted))
    settings = configured(picker_api_key="test-picker-key")
    app = create_app(settings)
    client = TestClient(app, base_url=settings.base_url)
    data = {"access_token": "t", "expires": time.time() + expires_in, "csrf": "test-csrf"}
    client.cookies.set(SESSION, app.state.auth.seal(data))
    return client.post(
        "/api/convert",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
            "X-Drive-File-Id": "drive123",
            "X-Source-SHA256": "abc",
        },
    )


def test_a_large_drive_file_is_checked_against_the_sign_in_once_its_size_is_known(monkeypatch):
    # A Drive file's size is unknown until it is fetched; a 1 GiB file is
    # allowed about 38 minutes, which a sign-in with 16 minutes left cannot cover.
    response = _drive_convert(monkeypatch, 1024 * 1024 * 1024, expires_in=1000)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "session_expiring"


def test_a_small_drive_file_converts_with_the_same_sign_in(monkeypatch):
    response = _drive_convert(monkeypatch, 1000, expires_in=1000)
    assert response.status_code == 200, response.text


def test_the_import_limit_is_judged_on_what_google_receives(monkeypatch, pptx):
    # A deck over the limit only because of its video is fine: the video is
    # taken out before upload (issue #36, step 2).
    from workspace_toolkit import web

    monkeypatch.setitem(web.IMPORT_LIMITS, "pptx", ("Google Slides", pptx.stat().st_size - 1))
    client = signed_client(configured())
    response = client.post(
        "/api/analyse",
        content=pptx.read_bytes(),
        headers={
            "Content-Type": PPTX_MIME,
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
        },
    )
    assert response.status_code == 200, response.text
    assert "beyond_import_limit" not in [w["code"] for w in response.json()["warnings"]]


def test_a_file_converts_in_one_step_without_being_checked_first(monkeypatch, pptx):
    """Pick, then Convert (DECISIONS.md, 2026-09-29): no fingerprint from an
    earlier check is needed."""
    from dataclasses import replace

    from workspace_toolkit import web
    from workspace_toolkit.pipelines import resolve

    async def analysed(root, settings, fmt, **options):
        return {"source": {"sha256": "abc"}}

    async def converted(root, manifest, google, progress, original_name=""):
        return {"status": "completed", "url": "https://docs.google.com/presentation/d/x/edit"}

    monkeypatch.setattr(web, "preflight", analysed)
    monkeypatch.setattr(web, "resolve", lambda name: replace(resolve(name), convert=converted))
    client = signed_client(configured())
    headers = {
        "Content-Type": PPTX_MIME,
        "X-Upload-Filename": "x.pptx",
        "X-CSRF-Token": "test-csrf",
    }
    response = client.post("/api/convert", content=pptx.read_bytes(), headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "completed"


def test_a_drive_files_time_allowed_covers_its_download(monkeypatch):
    # A 146 MB deck picked from Drive stopped at exactly the base 240 s in the
    # live test: its size, and so its extra time, was only known once it had
    # all arrived. Drive now says the size first.
    import asyncio
    from dataclasses import replace

    from workspace_toolkit import web
    from workspace_toolkit.pipelines import resolve

    asked = []

    async def sized(self, file_id):
        asked.append(file_id)
        return 10_000

    async def slow_download(self, file_id, destination, max_bytes):
        await asyncio.sleep(1.5)  # longer than the base time allowed
        destination.write_bytes(b"x" * 10_000)
        return 10_000

    async def analysed(root, settings, fmt, **options):
        return {"source": {"sha256": "abc"}}

    async def converted(root, manifest, google, progress, original_name=""):
        return {"status": "completed"}

    monkeypatch.setattr(web.Google, "size", sized)
    monkeypatch.setattr(web.Google, "download", slow_download)
    monkeypatch.setattr(web, "preflight", analysed)
    monkeypatch.setattr(web, "resolve", lambda name: replace(resolve("x.pptx"), convert=converted))
    # 1 s base, plus 1 s per 2,500 bytes: 5 s for this file.
    settings = configured(
        picker_api_key="test-picker-key",  # pragma: allowlist secret -- synthetic fixture
        job_timeout=1,
        transfer_bytes_per_second=2_500,
    )
    response = signed_client(settings).post(
        "/api/convert",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Upload-Filename": "x.pptx",
            "X-CSRF-Token": "test-csrf",
            "X-Drive-File-Id": "drive123",
        },
    )
    assert response.status_code == 200, response.text
    assert asked == ["drive123"]


def test_the_privacy_policy_is_served_and_linked():
    settings = configured()
    client = TestClient(create_app(settings), base_url=settings.base_url)
    page = client.get("/privacy")
    assert page.status_code == 200
    # Google's review looks for this statement (API Services User Data Policy).
    assert "Limited Use requirements" in page.text
    assert 'href="/privacy"' in client.get("/").text

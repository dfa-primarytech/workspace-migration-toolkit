"""A web page saved with a .doc name (ticket 662136).

An exam-board tool exports its papers as a web archive (MIME, pictures
included) named `.doc`. Word opens it; it is not a Word file, so it was refused
as "not a valid .doc file". It is turned into one self-contained page for
Google to import.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest
from workspace_toolkit import doc
from workspace_toolkit.config import Settings
from workspace_toolkit.errors import ToolkitError

PICTURE = base64.b64encode(b"\x89PNG-not-really").decode()


def archive(*, header: bool = True) -> bytes:
    parts = [
        "Content-Location: file:///C://assets/img/logo.png\n"
        "Content-Transfer-Encoding: base64\nContent-Type: image/png\n\n" + PICTURE,
        "Content-Location: file:///C:/my_html.htm\nContent-Type: text/html; charset=utf-8\n\n"
        '<html><body><p>Question 1</p><img src="assets/img/logo.png" width="150" />'
        "<table><tr><td>A</td></tr></table></body></html>",
    ]
    if header:
        parts.append(
            "Content-Location: file:///C:/headerfooter.htm\nContent-Type: text/html\n\n"
            '<html><body><div style="mso-element:footer"><p>Page footer</p></div></body></html>'
        )
    boundary = "----=_NextPart_X"
    body = "".join(f"--{boundary}\n{part}\n\n" for part in parts) + f"--{boundary}--\n"
    return (
        f'MIME-Version: 1.0\nContent-Type: multipart/related; boundary="{boundary}"\n\n' + body
    ).encode()


def analyse(tmp_path: Path, data: bytes) -> tuple[dict, str]:
    source = tmp_path / "source.doc"
    source.write_bytes(data)
    output = tmp_path / "result"
    output.mkdir()
    manifest = doc.analyse(source, output, Settings())
    return manifest, source.read_text(encoding="utf-8")


def test_a_web_archive_saved_as_doc_becomes_one_page_with_its_pictures(tmp_path):
    manifest, page = analyse(tmp_path, archive())

    assert manifest["webPage"] is True
    assert "Question 1" in page and "<table>" in page
    assert f"data:image/png;base64,{PICTURE}" in page
    # Word's footer part is not the document.
    assert "Page footer" not in page


def test_the_check_still_reports_the_original_file(tmp_path):
    data = archive()
    manifest, _ = analyse(tmp_path, data)

    import hashlib

    assert manifest["source"]["sha256"] == hashlib.sha256(data).hexdigest()
    assert json.loads((tmp_path / "result" / "manifest.json").read_text())["webPage"] is True
    report = doc.analysis_report(manifest)
    assert [w["code"] for w in report["warnings"]] == ["doc_web_page"]


def test_plain_html_saved_as_doc_is_imported_as_it_is(tmp_path):
    manifest, page = analyse(tmp_path, b"\xef\xbb\xbf <!DOCTYPE html><html><body>Hi</body></html>")

    assert manifest["webPage"] is True
    assert "Hi" in page


def test_a_web_page_is_sent_to_google_as_html(tmp_path):
    import asyncio

    sent = {}

    class Google:
        async def request(self, *args, **kwargs):
            return {"importFormats": {"text/html": ["application/vnd.google-apps.document"]}}

        async def folder(self, name):
            return "folder"

        async def upload(self, path, name, mime, folder, **kwargs):
            sent["mime"] = mime
            return {"id": "doc1"}

    manifest, _ = analyse(tmp_path, archive())
    report = asyncio.run(doc.convert(tmp_path, manifest, Google(), {}, "CPU"))

    assert sent["mime"] == "text/html"
    assert report["documentId"] == "doc1"


def test_other_files_are_still_refused(tmp_path):
    with pytest.raises(ToolkitError) as error:
        analyse(tmp_path, b"not a compound file at all" * 100)
    assert error.value.code == "invalid_signature"

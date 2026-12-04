"""Legacy Word 97-2003 (.doc) files, imported by Google's own converter.

Nothing here repairs the layout: there is no .doc reader beyond checking the
file is a real Word document. Google's import is what makes the Google Doc, and
the report says so, so nobody takes it for the repaired conversion .docx gets.
A protected file is unlocked first (see protected.py, run in the worker).
"""

from __future__ import annotations

import base64
import email
import email.policy
import hashlib
import json
import re
import struct
from pathlib import Path
from urllib.parse import unquote

import olefile  # type: ignore[import-untyped, unused-ignore]

from .config import Settings
from .errors import ToolkitError
from .model import Compatibility as C
from .model import warning

DOC_MIME = "application/msword"
ENCRYPTED_FLAG = 0x0100  # in the FIB's flags word
HTML_MIME = "text/html"
BOM = b"\xef\xbb\xbf"
IMG_SRC = r"""(<img\b[^>]*?\bsrc\s*=\s*["'])([^"']*)(["'])"""
HTML_START = re.compile(rb"\s*(<!doctype\s+html|<html)", re.IGNORECASE)


def analyse(source: Path, output: Path, settings: Settings | None = None) -> dict:
    """Checks `source` is a Word document and writes `output/manifest.json`."""
    settings = settings or Settings()
    size = source.stat().st_size
    if settings.max_upload_bytes is not None and size > settings.max_upload_bytes:
        raise ToolkitError("upload_too_large", "This file exceeds the upload size limit.", 413)
    if size > settings.max_expanded_bytes:
        raise ToolkitError("upload_too_large", "This file is too large to convert here.", 413)
    if not olefile.isOleFile(str(source)):
        return _analyse_web_page(source, output, size)
    try:
        with olefile.OleFileIO(str(source)) as ole:
            if not ole.exists("WordDocument"):
                raise ToolkitError("invalid_signature", "This is not a Word document.")
            header = ole.openstream("WordDocument").read(12)
    except ToolkitError:
        raise
    except Exception:  # noqa: BLE001
        raise ToolkitError("invalid_signature", "This is not a valid .doc file.") from None
    flags = struct.unpack_from("<H", header, 10)[0] if len(header) >= 12 else 0
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    manifest = {
        "schemaVersion": "1.0",
        "source": {"type": "doc", "sha256": digest},
        "bytes": size,
        "stillProtected": bool(flags & ENCRYPTED_FLAG),
    }
    (output / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return manifest


def _analyse_web_page(source: Path, output: Path, size: int) -> dict:
    """A web page saved with a .doc name (exam-board tools do this): Word opens it.

    Not a Word file at all, but a web archive (MIME, with its pictures) or plain
    HTML. It is replaced, here in the sandbox, by one self-contained page that
    Google can import as a document.
    """
    data = source.read_bytes()
    page = web_page(data)
    if page is None:
        raise ToolkitError("invalid_signature", "This is not a valid .doc file.")
    source.write_bytes(page.encode("utf-8"))
    manifest = {
        "schemaVersion": "1.0",
        "source": {"type": "doc", "sha256": hashlib.sha256(data).hexdigest()},
        "bytes": size,
        "stillProtected": False,
        "webPage": True,
    }
    (output / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return manifest


def _key(location: str) -> str:
    """A picture's address with its scheme, drive and leading slashes removed."""
    location = unquote(location.strip()).replace("\\", "/").split("#")[0].split("?")[0]
    location = re.sub(r"^[a-z][a-z0-9+.-]*:", "", location, flags=re.IGNORECASE)
    return re.sub(r"^/*([A-Za-z]:)?/*", "", location).lower()


def web_page(data: bytes) -> str | None:
    """One self-contained HTML page from a web archive or HTML file, else None."""
    head = data[:4096].removeprefix(BOM).lstrip()
    if HTML_START.match(head):
        return data.decode("utf-8-sig", "replace")
    if not (b"MIME-Version" in head[:200] and b"multipart/related" in head.lower()):
        return None
    try:
        message = email.message_from_bytes(data, policy=email.policy.default)
    except Exception:  # noqa: BLE001
        return None
    pages: list[str] = []
    pictures: dict[str, tuple[str, bytes]] = {}
    for part in message.walk():
        if part.is_multipart():
            continue
        kind = part.get_content_type()
        payload = part.get_payload(decode=True)
        body = payload if isinstance(payload, bytes) else b""
        if kind == HTML_MIME:
            charset = part.get_content_charset() or "utf-8"
            text = body.decode(charset, "replace")
            # Word's header and footer part is not the document.
            if "mso-element:header" not in text and "mso-element:footer" not in text:
                pages.append(text)
        elif kind.startswith("image/"):
            for name in (part.get("Content-Location"), part.get("Content-ID")):
                if name:
                    pictures[_key(name.strip("<>").removeprefix("cid:"))] = (kind, body)
    if not pages:
        return None
    return _with_pictures(pages[0], pictures)


def _with_pictures(page: str, pictures: dict[str, tuple[str, bytes]]) -> str:
    def inline(match: re.Match) -> str:
        source = match.group(2)
        if source.startswith("data:"):
            return match.group(0)
        wanted = _key(source.removeprefix("cid:"))
        for key, (kind, body) in pictures.items():
            if wanted and (
                key == wanted or key.endswith("/" + wanted) or wanted.endswith("/" + key)
            ):
                encoded = base64.b64encode(body).decode("ascii")
                return f"{match.group(1)}data:{kind};base64,{encoded}{match.group(3)}"
        return match.group(0)

    return re.sub(IMG_SRC, inline, page, flags=re.IGNORECASE)


def analysis_report(manifest: dict) -> dict:
    """The "Check file" summary: all there is to say before Google opens it."""
    if manifest.get("webPage"):
        return {
            "schemaVersion": "1.0",
            "status": "analysed",
            "sourceSha256": manifest["source"]["sha256"],
            "warnings": [_web_page()],
            "verification": "not_converted",
            "classificationBasis": "A web page saved as .doc is imported by Google as it is.",
        }
    return {
        "schemaVersion": "1.0",
        "status": "analysed",
        "sourceSha256": manifest["source"]["sha256"],
        "warnings": [_unrepaired()],
        "verification": "not_converted",
        "classificationBasis": "A legacy .doc is imported by Google as it is.",
    }


def _web_page() -> dict:
    return warning(
        "doc_web_page",
        "This .doc is really a web page saved with a Word name (some exam-board and "
        "school tools do this). It is converted by Google's own import: check its "
        "tables, pictures and page layout afterwards.",
        classification=C.UNSUPPORTED,
    )


def _unrepaired() -> dict:
    return warning(
        "doc_not_repaired",
        "This older Word format is converted by Google's own import, without the layout "
        "repairs .docx files get. Check text boxes, pictures and tables afterwards.",
        classification=C.UNSUPPORTED,
    )


async def convert(
    root: Path,
    manifest: dict,
    google,
    progress: dict | None = None,
    original_name: str = "",
    settings: Settings | None = None,
) -> dict:
    """Uploads the file for Google to import as a document."""
    return await import_document(
        root,
        manifest,
        google,
        progress,
        original_name,
        source="source.doc",
        mime=HTML_MIME if manifest.get("webPage") else DOC_MIME,
        describe=analysis_report,
    )


async def import_document(
    root: Path,
    manifest: dict,
    google,
    progress: dict | None,
    original_name: str,
    *,
    source: str,
    mime: str,
    describe,
) -> dict:
    """Hands `root/source` to Google to import as a Google Doc (shared with .rtf)."""
    # imported here to avoid a cycle
    from .google import DOCS_MIME, DRIVE, SEPARATOR, clean_name

    name = clean_name(original_name)
    output_name = f"{name}{SEPARATOR}converted" if name else "Converted document"
    report = progress if progress is not None else {}
    report.update(describe(manifest))
    report.update(status="converting", outputs=[], assetOutputs=[])
    try:
        formats = await google.request("GET", DRIVE + "/about", params={"fields": "importFormats"})
        if DOCS_MIME not in formats.get("importFormats", {}).get(mime, []):
            raise ToolkitError(
                "conversion_unavailable",
                "Google does not currently offer this conversion for this account.",
                422,
            )
        folder = await google.folder(output_name)
        report["folderUrl"] = "https://drive.google.com/drive/folders/" + folder
        uploaded = await google.upload(
            root / source, output_name, mime, folder, convert=True, target=DOCS_MIME
        )
        report["outputs"].append({"kind": "document", "id": uploaded["id"]})
        report["documentId"] = uploaded["id"]
        report["url"] = "https://docs.google.com/document/d/" + uploaded["id"] + "/edit"
        report["verification"] = "imported_by_google"
        report["status"] = "completed_with_warnings"
    except ToolkitError as exc:
        report["status"] = "failed_with_partial_outputs" if report.get("folderUrl") else "failed"
        report.setdefault("warnings", []).append(
            warning(exc.code, exc.message, classification=C.UNSUPPORTED)
        )
        report["verification"] = "incomplete"
    return report

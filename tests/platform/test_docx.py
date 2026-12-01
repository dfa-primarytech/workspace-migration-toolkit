import asyncio
import json
import zipfile
from collections import Counter

import pytest
from workspace_toolkit.config import Settings
from workspace_toolkit.docs import Ids, render, send_behind_text, transform
from workspace_toolkit.docx import NS, analysis_report, local, parse, q
from workspace_toolkit.errors import ToolkitError
from workspace_toolkit.package import CONTENT_NS, DOCX, DOCX_MAIN_MIME, REL_NS, Package

GROUP_URI = "http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"
CHART_URI = "http://schemas.openxmlformats.org/drawingml/2006/chart"
DIAGRAM_URI = "http://schemas.openxmlformats.org/drawingml/2006/diagram"

XMLNS = " ".join(f'xmlns:{p}="{u}"' for p, u in NS.items())


def run(body, *, h=None, v=None, cx=3000000, cy=1000000, dist="", behind="0"):
    position = ""
    for axis, spec in (("H", h), ("V", v)):
        if spec is None:
            continue
        frame, inner = spec
        position += f'<wp:position{axis} relativeFrom="{frame}">{inner}</wp:position{axis}>'
    return (
        f'<w:r><w:drawing><wp:anchor behindDoc="{behind}" {dist}>'
        f"{position}"
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f"<wp:docPr/>"
        f"{body}"
        f"</wp:anchor></w:drawing></w:r>"
    )


def para(*runs):
    return "<w:p>" + "".join(runs) + "</w:p>"


def anchor(*args, **kwargs):
    """One anchor in its own paragraph -- the common case."""
    return para(run(*args, **kwargs))


def offset(value):
    return f"<wp:posOffset>{value}</wp:posOffset>"


def align(keyword):
    return f"<wp:align>{keyword}</wp:align>"


TEXTBOX = (
    '<a:graphic><a:graphicData uri="x"><wps:wsp><wps:spPr>'
    '<a:solidFill><a:srgbClr val="FFE599"/></a:solidFill></wps:spPr>'
    "<wps:txbx><w:txbxContent><w:p><w:r><w:t>Card text</w:t></w:r></w:p></w:txbxContent>"
    "</wps:txbx></wps:wsp></a:graphicData></a:graphic>"
)
# A picture as Word actually writes one. The short form this used to carry --
# uri="pic" wrapping a bare <a:blip> -- is not renderable DrawingML, so every
# picture test passed against a shape no reader would draw.
PICTURE = (
    '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
    '<pic:pic><pic:nvPicPr><pic:cNvPr id="1" name="Picture"/><pic:cNvPicPr/></pic:nvPicPr>'
    '<pic:blipFill><a:blip r:embed="rId1"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
    '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="3000000" cy="1000000"/></a:xfrm>'
    '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
    "</a:graphicData></a:graphic>"
)
INK = "<w14:contentPart/>"


def graphic(uri):
    return f'<a:graphic><a:graphicData uri="{uri}"/></a:graphic>'


def document(body):
    return f"<w:document {XMLNS}><w:body>{body}</w:body></w:document>"


SECTION = '<w:p><w:pPr><w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr></w:pPr></w:p>'


MEDIA_TYPES = {"png": "image/png", "emf": "image/x-emf", "wav": "audio/wav"}


def docx_parts(body, media=None):
    media = {"image1.png": b"\x89PNG\r\n\x1a\nfixture", **(media or {})}
    defaults = "".join(
        f'<Default Extension="{extension}" ContentType="{MEDIA_TYPES[extension]}"/>'
        for extension in sorted({name.rsplit(".", 1)[1] for name in media})
    )
    return {
        "[Content_Types].xml": (
            f'<Types xmlns="{CONTENT_NS}">'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
            'relationships+xml"/>'
            f"{defaults}"
            f'<Override PartName="/word/document.xml" ContentType="{DOCX_MAIN_MIME}"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            f'<Relationships xmlns="{REL_NS}"><Relationship Id="root" '
            f'Type="{NS["r"]}/officeDocument" Target="word/document.xml"/></Relationships>'
        ),
        "word/document.xml": document(body),
        **{"word/media/" + name: data for name, data in media.items()},
    }


def write_docx(path, body, media=None):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in docx_parts(body, media).items():
            archive.writestr(name, content)
    return path


def open_package(tmp_path, body, name="sample.docx"):
    return Package(write_docx(tmp_path / name, body), Settings(), DOCX)


def parse_body(tmp_path, body):
    package = open_package(tmp_path, body)
    try:
        return parse(package, "sample.docx", "sha")
    finally:
        package.close()


def transform_body(tmp_path, body):
    package = open_package(tmp_path, body)
    try:
        root = package.xml(DOCX.main_part)
        report = transform(root, Ids())
        return root, report
    finally:
        package.close()


# ---------------------------------------------------------------- parser


def test_package_rejects_a_pptx_shaped_file(tmp_path):
    path = tmp_path / "wrong.docx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", f'<Types xmlns="{CONTENT_NS}"/>')
        archive.writestr("ppt/presentation.xml", "<p/>")
    with pytest.raises(ToolkitError) as excinfo:
        Package(path, Settings(), DOCX)
    assert excinfo.value.code == "invalid_package"


def test_anchors_are_classified_and_never_silently_unknown(tmp_path):
    body = (
        anchor(TEXTBOX, h=("column", offset(-457200)), v=("paragraph", offset(914400)))
        + anchor(PICTURE, h=("page", offset(0)), v=("page", offset(0)))
        + anchor(INK)
        + anchor(graphic(GROUP_URI))
        + anchor(graphic(CHART_URI))
        + anchor(graphic(DIAGRAM_URI))
        + SECTION
    )
    manifest = parse_body(tmp_path, body)
    elements = manifest["pages"][0]["elements"]
    assert [e["kind"] for e in elements] == [
        "textbox",
        "picture",
        "ink",
        "unsupported",
        "unsupported",
        "unsupported",
    ]
    assert [e["label"] for e in elements[3:]] == ["grouped shape", "chart", "SmartArt diagram"]
    assert [e["type"] for e in elements[:3]] == ["text", "image", "shape"]


def test_a_smartart_fallback_picture_is_not_mistaken_for_a_picture(tmp_path):
    # SmartArt commonly carries a fallback <a:blip>. Without an explicit entry
    # it would classify as a picture and could be dropped as a backing image.
    body = (
        f'<w:p><w:r><w:drawing><wp:anchor><wp:extent cx="1" cy="1"/>'
        f'<a:graphic><a:graphicData uri="{DIAGRAM_URI}"><a:blip r:embed="rId9"/>'
        f"</a:graphicData></a:graphic></wp:anchor></w:drawing></w:r></w:p>" + SECTION
    )
    manifest = parse_body(tmp_path, body)
    element = manifest["pages"][0]["elements"][0]
    assert element["kind"] == "unsupported"
    assert element["compatibility"] == "UNSUPPORTED"


def test_bounds_and_page_size_are_reported_in_points(tmp_path):
    body = anchor(TEXTBOX, h=("column", offset(914400)), v=("paragraph", offset(457200))) + SECTION
    manifest = parse_body(tmp_path, body)
    page = manifest["pages"][0]
    assert page["widthPt"] == pytest.approx(595.3)
    assert page["heightPt"] == pytest.approx(841.9)
    box = page["elements"][0]["bounds"]
    assert box["x"] == 72 and box["y"] == 36
    assert box["width"] == pytest.approx(236.22, abs=0.01)
    assert box["height"] == pytest.approx(78.74, abs=0.01)


def test_an_unpositioned_text_box_is_flagged_not_dropped(tmp_path):
    manifest = parse_body(tmp_path, anchor(TEXTBOX) + SECTION)
    element = manifest["pages"][0]["elements"][0]
    assert element["bounds"]["x"] is None
    assert {w["code"] for w in element["warnings"]} == {"textbox_unpositioned"}


def test_elements_are_assigned_to_their_section(tmp_path):
    body = anchor(PICTURE) + SECTION + anchor(PICTURE) + SECTION
    manifest = parse_body(tmp_path, body)
    assert manifest["document"]["pageCount"] == 2
    assert [len(p["elements"]) for p in manifest["pages"]] == [1, 1]


def test_a_section_break_inside_a_content_control_is_counted(tmp_path):
    """A block-level w:sdt can wrap the paragraph that ends a section.

    page_sizes used to walk body.iter(sectPr), which found this one, but
    section_index only looked at direct body children, so a picture after
    the break was attributed to the wrong (earlier) section's page size.
    """
    wrapped_break = f"<w:sdt><w:sdtContent>{SECTION}</w:sdtContent></w:sdt>"
    body = anchor(PICTURE) + wrapped_break + anchor(PICTURE) + SECTION
    manifest = parse_body(tmp_path, body)
    assert manifest["document"]["pageCount"] == 2
    assert [len(p["elements"]) for p in manifest["pages"]] == [1, 1]


def test_a_tracked_change_s_previous_section_properties_are_not_counted(tmp_path):
    """w:sectPrChange keeps the *previous* page setup, not a live break.

    page_sizes used to walk body.iter(sectPr), which finds this nested copy
    too, over-counting sections and measuring later anchors against the
    wrong page size.
    """
    tracked = (
        "<w:p><w:pPr><w:sectPr>"
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:sectPrChange w:id="1"><w:sectPr><w:pgSz w:w="16838" w:h="11906"/></w:sectPr>'
        "</w:sectPrChange>"
        "</w:sectPr></w:pPr></w:p>"
    )
    body = anchor(PICTURE) + tracked
    manifest = parse_body(tmp_path, body)
    assert manifest["document"]["pageCount"] == 1


# ---------------------------------------------------------------- renderer


def test_a_text_box_becomes_a_table_positioned_where_it_was(tmp_path):
    body = anchor(TEXTBOX, h=("column", offset(-457200)), v=("paragraph", offset(914400))) + SECTION
    root, report = transform_body(tmp_path, body)
    assert report["textboxes"] == 1
    table = root.find(".//" + q("w", "tbl"))
    assert table is not None
    position = table.find(q("w", "tblPr") + "/" + q("w", "tblpPr"))
    assert position.get(q("w", "tblpX")) == "-720"
    assert position.get(q("w", "tblpY")) == "1440"
    assert position.get(q("w", "horzAnchor")) == "text"
    assert position.get(q("w", "vertAnchor")) == "text"
    # The text survives, still editable, inside the cell.
    assert table.find(".//" + q("w", "t")).text == "Card text"
    # And the shape's fill becomes cell shading.
    assert table.find(".//" + q("w", "shd")).get(q("w", "fill")) == "FFE599"


def test_schema_order_inside_tblPr_is_respected(tmp_path):
    body = anchor(TEXTBOX, h=("margin", align("center")), v=("paragraph", offset(0))) + SECTION
    root, _ = transform_body(tmp_path, body)
    names = [c.tag.rsplit("}", 1)[-1] for c in root.find(".//" + q("w", "tblPr"))]
    assert names[:3] == ["tblpPr", "tblOverlap", "tblW"]


def test_align_keywords_become_specs_not_coordinates(tmp_path):
    body = anchor(TEXTBOX, h=("margin", align("right")), v=("page", align("top"))) + SECTION
    root, _ = transform_body(tmp_path, body)
    position = root.find(".//" + q("w", "tblpPr"))
    assert position.get(q("w", "tblpXSpec")) == "right"
    assert position.get(q("w", "tblpYSpec")) == "top"
    assert position.get(q("w", "tblpX")) is None
    assert position.get(q("w", "horzAnchor")) == "margin"


def test_a_positionless_text_box_yields_an_inline_table(tmp_path):
    root, _ = transform_body(tmp_path, anchor(TEXTBOX) + SECTION)
    table = root.find(".//" + q("w", "tbl"))
    assert table is not None
    assert table.find(q("w", "tblPr") + "/" + q("w", "tblpPr")) is None


def test_wrap_gaps_come_from_the_anchor_defaulting_to_180(tmp_path):
    body = (
        anchor(
            TEXTBOX,
            h=("column", offset(0)),
            v=("paragraph", offset(0)),
            dist='distL="228600"',
        )
        + SECTION
    )
    root, _ = transform_body(tmp_path, body)
    position = root.find(".//" + q("w", "tblpPr"))
    assert position.get(q("w", "leftFromText")) == "360"
    assert position.get(q("w", "rightFromText")) == "180"


def test_each_text_box_gets_its_own_table_never_a_merged_row(tmp_path):
    same = dict(v=("paragraph", offset(0)))
    body = (
        anchor(TEXTBOX, h=("column", offset(-457200)), **same)
        + anchor(TEXTBOX, h=("column", offset(3000000)), **same)
        + SECTION
    )
    root, report = transform_body(tmp_path, body)
    tables = root.findall(".//" + q("w", "tbl"))
    assert report["textboxes"] == 2
    assert len(tables) == 2
    for table in tables:
        assert len(table.findall(".//" + q("w", "tc"))) == 1


def test_a_backing_picture_is_kept_and_pushed_behind_the_text(tmp_path):
    # Word anchors a card's text box and its artwork to the same paragraph.
    # Coincidence is only meaningful there: vertical offsets are
    # paragraph-relative, so comparing them across paragraphs is nonsense.
    same = dict(h=("column", offset(100000)), v=("paragraph", offset(200000)))
    body = para(run(TEXTBOX, **same), run(PICTURE, **same)) + SECTION
    root, report = transform_body(tmp_path, body)
    assert report["pictures"] == 1
    remaining = root.find(".//" + q("wp", "anchor"))
    assert remaining is not None, "the artwork must not be deleted"
    assert remaining.get("behindDoc") == "1"
    assert remaining.find(q("wp", "wrapNone")) is not None


def test_a_picture_elsewhere_is_left_exactly_as_it_was(tmp_path):
    body = (
        para(
            run(TEXTBOX, h=("column", offset(0)), v=("paragraph", offset(0))),
            run(PICTURE, h=("column", offset(5000000)), v=("paragraph", offset(0))),
        )
        + SECTION
    )
    root, _ = transform_body(tmp_path, body)
    picture = root.find(".//" + q("wp", "anchor"))
    assert picture.get("behindDoc") == "0"
    assert picture.find(q("wp", "wrapNone")) is None


def test_wrap_elements_are_replaced_in_place_before_docPr(tmp_path):
    from xml.etree.ElementTree import Element, SubElement  # nosec B405

    anchor_el = Element(q("wp", "anchor"))
    SubElement(anchor_el, q("wp", "wrapSquare"))
    SubElement(anchor_el, q("wp", "docPr"))
    send_behind_text(anchor_el)
    # CT_Anchor forbids a wrap element after docPr.
    assert [c.tag.rsplit("}", 1)[-1] for c in anchor_el] == ["wrapNone", "docPr"]


def test_ink_is_removed_and_unsupported_objects_are_kept(tmp_path):
    body = anchor(INK) + anchor(graphic(CHART_URI)) + anchor(graphic(GROUP_URI)) + SECTION
    root, report = transform_body(tmp_path, body)
    assert report["ink"] == 1
    assert report["unsupported"] == {"chart": 1, "grouped shape": 1}
    assert len(root.findall(".//" + q("wp", "anchor"))) == 2, "unsupported must survive"


def test_fallback_branches_are_dropped_and_choice_promoted(tmp_path):
    body = (
        "<w:p><mc:AlternateContent>"
        "<mc:Choice Requires='wps'><w:r><w:t>kept</w:t></w:r></mc:Choice>"
        "<mc:Fallback><w:r><w:t>discarded</w:t></w:r></mc:Fallback>"
        "</mc:AlternateContent></w:p>" + SECTION
    )
    root, _ = transform_body(tmp_path, body)
    texts = [t.text for t in root.iter(q("w", "t"))]
    assert texts == ["kept"]
    assert root.find(".//" + q("mc", "AlternateContent")) is None


def test_the_section_properties_paragraph_is_never_removed(tmp_path):
    root, _ = transform_body(tmp_path, SECTION)
    assert root.find(".//" + q("w", "sectPr")) is not None, "page setup would be lost"


def test_render_writes_a_package_google_can_import(tmp_path):
    body = anchor(TEXTBOX, h=("column", offset(-457200)), v=("paragraph", offset(0))) + SECTION
    package = open_package(tmp_path, body)
    try:
        report = render(package, tmp_path / "out" / "converted.docx")
    finally:
        package.close()
    assert report["textboxes"] == 1

    out = tmp_path / "out" / "converted.docx"
    with zipfile.ZipFile(out) as archive:
        names = set(archive.namelist())
        document_xml = archive.read("word/document.xml").decode()
        # Media and every other part must survive the round trip untouched.
        assert archive.read("word/media/image1.png").startswith(b"\x89PNG")
    assert names == set(docx_parts(body))
    assert document_xml.startswith('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>')
    assert "w:tblpPr" in document_xml, "conventional prefixes must be preserved"

    # The output must still open as a valid package through the same guards.
    again = Package(out, Settings(), DOCX)
    try:
        assert again.xml(DOCX.main_part) is not None
    finally:
        again.close()


# ---------------------------------------------------------------- pipeline


def test_pipeline_selection_is_driven_by_the_filename():
    from workspace_toolkit.pipelines import resolve

    assert resolve("term plan.docx").fmt.key == "docx"
    assert resolve("assembly.PPTX").fmt.key == "pptx"
    # Spreadsheets became supported when the XLSX pipeline landed; this
    # previously asserted they were not, which is how the capability change
    # announced itself.
    assert resolve("budget.xlsx").fmt.key == "xlsx"
    assert resolve("budget.xlsm").fmt.key == "xlsm"
    assert resolve("newsletter.pub").fmt.key == "pub"
    with pytest.raises(ToolkitError) as excinfo:
        resolve("accounts.csv")
    assert excinfo.value.code == "unsupported_type"


def test_each_pipeline_uses_its_own_job_filename():
    from workspace_toolkit.pipelines import resolve

    assert resolve("a.docx").source_name == "source.docx"
    assert resolve("a.pptx").source_name == "source.pptx"


def test_preflight_produces_a_manifest_and_a_rendered_package(tmp_path):
    # Exercises the real subprocess path: analyse and render both happen in the
    # sandboxed worker, which never holds credentials.
    body = anchor(TEXTBOX, h=("column", offset(-457200)), v=("paragraph", offset(0))) + SECTION
    root = tmp_path / "job"
    root.mkdir()
    write_docx(root / "source.docx", body)

    from workspace_toolkit.jobs import preflight
    from workspace_toolkit.package import DOCX as DOCX_FORMAT

    manifest = asyncio.run(preflight(root, Settings(), DOCX_FORMAT))
    assert manifest["source"]["type"] == "docx"
    assert manifest["pages"][0]["elements"][0]["kind"] == "textbox"
    assert (root / "result" / "converted.docx").exists()

    render_report = json.loads((root / "result" / "render.json").read_text(encoding="utf-8"))
    assert render_report["textboxes"] == 1
    assert render_report["tokens"] == {"Card": 1, "text": 1}

    with zipfile.ZipFile(root / "result" / "converted.docx") as archive:
        assert "w:tblpPr" in archive.read("word/document.xml").decode()


def test_media_is_extracted_for_recovery(tmp_path):
    root = tmp_path / "job"
    root.mkdir()
    write_docx(root / "source.docx", anchor(PICTURE) + SECTION)
    from workspace_toolkit.docx import analyse

    manifest = analyse(root / "source.docx", root / "result", Settings())
    assets = list(manifest["assets"].values())
    assert [a["kind"] for a in assets] == ["image"]
    assert (root / "result" / assets[0]["path"]).read_bytes().startswith(b"\x89PNG")


# ---------------------------------------------------------------- conversion


class FakeGoogle:
    """Stands in for Drive. Records what would have been sent."""

    def __init__(self, exported="Card text", importable=True, refuse_assets=False):
        self.exported = exported
        self.importable = importable
        self.refuse_assets = refuse_assets
        self.uploads = []

    async def request(self, method, url, **kwargs):
        from workspace_toolkit.google import DOCS_MIME
        from workspace_toolkit.package import DOCX_MIME

        return {"importFormats": {DOCX_MIME: [DOCS_MIME]} if self.importable else {}}

    async def folder(self, job_name="Conversion"):
        return "folder-id"

    async def upload(self, path, name, mime, parent, convert=False, target=None, retry=False):
        if retry and self.refuse_assets:
            # `retry=True` marks the private asset copies, never the document.
            from workspace_toolkit.errors import ToolkitError

            raise ToolkitError("upload_uncertain", "refused", 502, detail="http_429")
        self.uploads.append(
            {"path": path, "name": name, "mime": mime, "convert": convert, "target": target}
        )
        return {"id": f"file-{len(self.uploads)}"}

    async def export_text(self, file_id):
        return self.exported

    async def document(self, document_id):
        return {"body": {"content": []}}

    async def export_pdf(self, file_id):
        return b""


def converted_job(tmp_path, body, media=None, **kwargs):
    root = tmp_path / "job"
    root.mkdir()
    write_docx(root / "source.docx", body, media)
    manifest = asyncio.run(preflight_manifest(root))
    google = FakeGoogle(**kwargs)
    from workspace_toolkit.docs import convert
    from workspace_toolkit.google import save_report

    async def run():
        # As web.py does: convert, then save the finished report once (#121).
        report = await convert(root, manifest, google, original_name="Worksheet")
        await save_report(root, report, google)
        return report

    return asyncio.run(run()), google


async def preflight_manifest(root):
    from workspace_toolkit.jobs import preflight
    from workspace_toolkit.package import DOCX as DOCX_FORMAT

    return await preflight(root, Settings(), DOCX_FORMAT)


def test_conversion_uploads_the_repaired_package_not_the_original(tmp_path):
    body = anchor(TEXTBOX, h=("column", offset(0)), v=("paragraph", offset(0))) + SECTION
    report, google = converted_job(tmp_path, body)

    document = google.uploads[0]
    assert document["path"].name == "converted.docx", "the repairs are the whole point"
    assert document["convert"] is True
    assert document["target"] == "application/vnd.google-apps.document"
    assert report["url"].startswith("https://docs.google.com/document/d/")
    assert report["status"] == "completed_with_warnings"
    assert report["verification"] == "text_checked"


def test_missing_text_is_reported_as_a_count_never_as_content(tmp_path):
    # A distinctive canary so "did the document's own words leak into the
    # report?" has an unambiguous answer. The report is saved to Drive, so it
    # must carry counts only.
    canary = "Quokka-Marmalade-7781"
    box = TEXTBOX.replace("Card text", canary)
    body = anchor(box, h=("column", offset(0)), v=("paragraph", offset(0))) + SECTION
    report, _ = converted_job(tmp_path, body, exported="")
    mismatch = [w for w in report["warnings"] if w["code"] == "text_mismatch"]
    assert mismatch and mismatch[0]["missingTokenCount"] == 1
    assert canary not in json.dumps(report)


def test_layout_always_needs_a_human_even_when_text_matches(tmp_path):
    body = anchor(TEXTBOX, h=("column", offset(0)), v=("paragraph", offset(0))) + SECTION
    report, _ = converted_job(tmp_path, body)
    assert not [w for w in report["warnings"] if w["code"] == "text_mismatch"]
    assert [w for w in report["warnings"] if w["code"] == "visual_review_required"]


def test_an_account_without_word_import_fails_before_uploading(tmp_path):
    body = anchor(TEXTBOX, h=("column", offset(0)), v=("paragraph", offset(0))) + SECTION
    report, google = converted_job(tmp_path, body, importable=False)
    assert google.uploads == []
    assert report["status"] == "failed"
    assert [w for w in report["warnings"] if w["code"] == "conversion_unavailable"]


def test_a_picture_the_importer_keeps_is_not_copied_out_beside_the_document(tmp_path):
    """The copies are for what the import drops, not for what it carries.

    A worksheet of 65 photographs produced 65 uploads, 65 files to scroll past
    and 65 chances to be throttled -- all for pictures that had already arrived
    inside the document safely.
    """
    body = anchor(PICTURE) + SECTION
    report, google = converted_job(tmp_path, body)

    assert report["assetOutputs"] == [], "an ordinary PNG needs no second copy"
    assert report["assetsNotCopied"] == 1, "and the report should say one was skipped"
    assert google.uploads[-1]["name"] == "Conversion report.json"


def test_media_the_importer_drops_is_copied_out_and_named(tmp_path):
    """Sound on a slide, an OLE object, a picture format no browser draws."""
    body = anchor(PICTURE) + SECTION
    report, google = converted_job(tmp_path, body, media={"clip.wav": b"RIFF\x00\x00\x00\x00WAVE"})

    saved = [u["name"] for u in google.uploads[1:-1]]
    # Named after the document, with a suffix, rather than left as a digest. A
    # document gets no page number: nothing in its manifest links a picture to
    # one, and its "pages" are section breaks rather than printed pages.
    assert saved == ["Worksheet – audio 1.wav"], saved
    assert report["assetOutputs"][0]["kind"] == "audio"
    assert report["assetOutputs"][0]["name"] == "Worksheet – audio 1.wav"
    assert report["assetsNotCopied"] == 1, "the PNG beside it is still skipped"


def test_fallback_duplicates_are_not_counted_as_separate_objects(tmp_path):
    """Word writes a shape twice: mc:Choice and a legacy mc:Fallback.

    Counting both makes a text box's own fallback look like a separate picture
    sitting exactly beneath it -- indistinguishable from a real card layout.
    Measured on real worksheets: 6 of 18 anchors in one, 4 of 15 in another.
    """
    inner = run(TEXTBOX, h=("column", offset(0)), v=("paragraph", offset(0)))
    fallback = run(PICTURE, h=("column", offset(0)), v=("paragraph", offset(0)))
    body = (
        "<w:p><mc:AlternateContent>"
        f"<mc:Choice Requires='wps'>{inner}</mc:Choice>"
        f"<mc:Fallback>{fallback}</mc:Fallback>"
        "</mc:AlternateContent></w:p>" + SECTION
    )
    manifest = parse_body(tmp_path, body)
    kinds = [e["kind"] for e in manifest["pages"][0]["elements"]]
    assert kinds == ["textbox"], "the fallback restatement is not extra content"

    # And the renderer agrees: the fallback is discarded before anchors are read.
    root, report = transform_body(tmp_path, body)
    assert report == {
        "textboxes": 1,
        "pictures": 0,
        "picturesInlined": 0,
        "blankLinesReclaimed": 0,
        "picturesPlaced": 0,
        "picturesUnplaced": 0,
        "picturesGeometryUncertain": 0,
        "positionsPageSideUncertain": 0,
        "tablesNarrowed": 0,
        "picturesShrunk": 0,
        "rowsProtected": 0,
        "ink": 0,
        "arrows": 0,
        "legacyPictures": 0,
        "unsupported": {},
    }


def test_parser_and_renderer_agree_on_what_is_in_the_document(tmp_path):
    # These two run over different trees (the parser never sees the transform),
    # so a disagreement means the manifest is describing a document the
    # renderer is not producing.
    body = (
        anchor(TEXTBOX, h=("column", offset(-457200)), v=("paragraph", offset(0)))
        + anchor(PICTURE, h=("column", offset(3000000)), v=("paragraph", offset(0)))
        + anchor(graphic(CHART_URI))
        + SECTION
    )
    manifest = parse_body(tmp_path, body)
    counted = Counter(e["kind"] for e in manifest["pages"][0]["elements"])
    _, report = transform_body(tmp_path, body)
    assert counted["textbox"] == report["textboxes"]
    assert counted["picture"] == report["pictures"]
    assert counted["unsupported"] == sum(report["unsupported"].values())


# ---------------------------------------------------------------- legacy VML


def pict(style, rid="rId1", alt=None, wrapper="r"):
    attr = f' alt="{alt}"' if alt else ""
    shape = f'<v:shape style="{style}"{attr}><v:imagedata r:id="{rid}"/></v:shape>'
    return f"<w:p><w:{wrapper}><w:pict>{shape}</w:pict></w:{wrapper}></w:p>"


def test_a_vml_only_picture_becomes_an_inline_drawing(tmp_path):
    # Google's importer ignores <w:pict> entirely, so without this the image
    # simply disappears from the converted document.
    body = pict("width:117.4pt;height:78.3pt", alt="Reward stamp") + SECTION
    root, report = transform_body(tmp_path, body)
    assert report["legacyPictures"] == 1
    assert root.find(".//" + q("w", "pict")) is None

    extent = root.find(".//" + q("wp", "extent"))
    assert extent.get("cx") == str(round(117.4 * 12700))
    assert extent.get("cy") == str(round(78.3 * 12700))
    assert root.find(".//" + q("a", "blip")).get(q("r", "embed")) == "rId1"
    assert root.find(".//" + q("wp", "docPr")).get("name") == "Reward stamp"
    # Inline, not anchored: a VML shape's position is not recoverable.
    assert root.find(".//" + q("wp", "inline")) is not None


def test_vml_sizes_are_read_in_every_unit_word_writes(tmp_path):
    for style, cx in (
        ("width:1in;height:1in", 914400),
        ("width:2.54cm;height:1in", 914400),
        ("width:25.4mm;height:1in", 914400),
        ("width:96px;height:1in", 914400),
        ("width:6pc;height:1in", 914400),
    ):
        root, report = transform_body(tmp_path, pict(style) + SECTION)
        assert report["legacyPictures"] == 1, style
        assert root.find(".//" + q("wp", "extent")).get("cx") == str(cx), style


def test_an_unmeasurable_vml_picture_is_left_alone_not_deleted(tmp_path):
    body = pict("width:auto;height:auto") + SECTION
    root, report = transform_body(tmp_path, body)
    assert report["legacyPictures"] == 0
    assert root.find(".//" + q("w", "pict")) is not None, "content must survive"


def test_a_pict_outside_a_run_is_not_rewritten(tmp_path):
    # <w:drawing> is not a legal child of <w:object>.
    body = pict("width:10pt;height:10pt", wrapper="object") + SECTION
    root, report = transform_body(tmp_path, body)
    assert report["legacyPictures"] == 0
    assert root.find(".//" + q("w", "pict")) is not None


def test_generated_drawing_ids_are_unique(tmp_path):
    body = pict("width:10pt;height:10pt") + pict("width:20pt;height:20pt", rid="rId2") + SECTION
    root, _ = transform_body(tmp_path, body)
    ids = [e.get("id") for e in root.iter(q("wp", "docPr"))]
    assert len(ids) == 2 and len(set(ids)) == 2


# ---------------------------------------------------------------- headers


def docx_with_header(path, body, header, footer=None):
    parts = dict(docx_parts(body))
    parts["word/header1.xml"] = document(header).replace("w:document", "w:hdr")
    if footer is not None:
        parts["word/footer1.xml"] = document(footer).replace("w:document", "w:ftr")
    parts["[Content_Types].xml"] = parts["[Content_Types].xml"].replace(
        "</Types>",
        '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-'
        'officedocument.wordprocessingml.header+xml"/></Types>',
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in parts.items():
            archive.writestr(name, content)
    return path


def render_with_header(tmp_path, body, header, footer=None):
    source = docx_with_header(tmp_path / "sample.docx", body, header, footer)
    package = Package(source, Settings(), DOCX)
    try:
        report = render(package, tmp_path / "out.docx")
    finally:
        package.close()
    with zipfile.ZipFile(tmp_path / "out.docx") as archive:
        parts = {n: archive.read(n).decode() for n in archive.namelist() if n.endswith(".xml")}
    return report, parts


def parse_with_header(tmp_path, body, header, footer=None):
    source = docx_with_header(tmp_path / "sample.docx", body, header, footer)
    package = Package(source, Settings(), DOCX)
    try:
        return parse(package, "sample.docx", "sha")
    finally:
        package.close()


def test_the_preflight_manifest_counts_header_and_footer_elements_too(tmp_path):
    """render() transforms every header and footer; parse() must not skip them.

    Otherwise a picture or text box living only in a letterhead or title block
    is converted but never appears in the report a reviewer sees beforehand.
    """
    header = anchor(TEXTBOX, h=("margin", offset(0)), v=("paragraph", offset(0)))
    footer = anchor(PICTURE, h=("margin", offset(0)), v=("paragraph", offset(0)))
    manifest = parse_with_header(tmp_path, SECTION, header, footer)
    found = {(e["part"], e["kind"]) for e in manifest["headerFooterElements"]}
    assert found == {("word/header1.xml", "textbox"), ("word/footer1.xml", "picture")}
    # Not attributed to any numbered page: a header or footer's own page
    # range is not something this model computes.
    assert all(len(page["elements"]) == 0 for page in manifest["pages"])


def test_the_reviewer_facing_report_counts_header_and_footer_elements(tmp_path):
    """analysis_report is what a reviewer actually sees before converting.

    Counting them in the manifest but not here would still under-report --
    the person deciding whether to convert never sees the letterhead's own
    text box or its warnings.
    """
    header = anchor(TEXTBOX)  # unpositioned, so it carries its own warning
    manifest = parse_with_header(tmp_path, SECTION, header)
    report = analysis_report(manifest)
    assert report["elementCounts"]["text"] == 1
    matches = [w for w in report["warnings"] if w["code"] == "textbox_unpositioned"]
    assert len(matches) == 1
    assert matches[0]["part"] == "word/header1.xml"


def test_headers_get_the_same_structural_passes_as_the_body(tmp_path):
    # Branded letterheads put their content in headers. Converting the body
    # while leaving the header broken is the worst of both worlds.
    header = anchor(TEXTBOX, h=("margin", offset(0)), v=("paragraph", offset(0)))
    report, parts = render_with_header(tmp_path, SECTION, header)
    assert report["parts"] == ["word/document.xml", "word/header1.xml"]
    assert report["textboxes"] == 1
    assert "<w:tbl>" in parts["word/header1.xml"]
    assert "tblpPr" in parts["word/header1.xml"]


def test_footers_are_transformed_too_and_counts_are_merged(tmp_path):
    header = pict("width:10pt;height:10pt")
    footer = anchor(INK)
    report, parts = render_with_header(tmp_path, SECTION, header, footer)
    assert set(report["parts"]) == {
        "word/document.xml",
        "word/header1.xml",
        "word/footer1.xml",
    }
    assert report["legacyPictures"] == 1
    assert report["ink"] == 1


def test_header_text_is_not_counted_for_verification(tmp_path):
    # Drive's plain-text export does not reliably include headers, so counting
    # their text would report a mismatch on every document that has one.
    body = "<w:p><w:r><w:t>Body words</w:t></w:r></w:p>" + SECTION
    header = "<w:p><w:r><w:t>Letterhead</w:t></w:r></w:p>"
    report, _ = render_with_header(tmp_path, body, header)
    assert report["tokens"] == {"Body": 1, "words": 1}


def test_every_other_part_survives_the_multi_part_rewrite(tmp_path):
    header = anchor(TEXTBOX, h=("margin", offset(0)), v=("paragraph", offset(0)))
    source = docx_with_header(tmp_path / "sample.docx", SECTION, header)
    package = Package(source, Settings(), DOCX)
    try:
        render(package, tmp_path / "out.docx")
        original = set(package.names)
    finally:
        package.close()
    with zipfile.ZipFile(tmp_path / "out.docx") as archive:
        assert set(archive.namelist()) == original
        assert archive.read("word/media/image1.png").startswith(b"\x89PNG")


def test_an_empty_text_box_produces_no_table(tmp_path):
    """Found in a real worksheet: four boxes of a quarter-inch square, empty.

    Word leaves these behind while a document is edited. Converting one gives
    a floating table wrapping an empty cell, plus the empty paragraphs that
    keep tables apart -- clutter that takes up space on the page and can
    displace what is around it, in exchange for nothing, because there is no
    text to make editable.
    """
    empty = TEXTBOX.replace("<w:p><w:r><w:t>Card text</w:t></w:r></w:p>", "")
    root, report = transform_body(
        tmp_path, anchor(empty, h=("column", offset(0)), v=("paragraph", offset(0))) + SECTION
    )
    assert report["textboxes"] == 0
    assert root.find(".//" + q("w", "tbl")) is None


def test_a_box_holding_only_a_picture_is_still_converted(tmp_path):
    """The emptiness test must not discard content that simply is not text."""
    with_picture = TEXTBOX.replace(
        "<w:p><w:r><w:t>Card text</w:t></w:r></w:p>",
        '<w:p><w:r><w:drawing><wp:inline><wp:extent cx="100" cy="100"/>'
        '<a:graphic><a:graphicData uri="pic"><a:blip r:embed="rId1"/>'
        "</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>",
    )
    root, report = transform_body(
        tmp_path,
        anchor(with_picture, h=("column", offset(0)), v=("paragraph", offset(0))) + SECTION,
    )
    assert report["textboxes"] == 1, "a box holding a picture was treated as empty"
    assert root.find(".//" + q("w", "tbl")) is not None


def test_a_box_holding_only_a_table_is_still_converted(tmp_path):
    """A term-dates legend is a table in a text box, ended by Word's empty paragraph.

    Judged by its paragraphs alone the box looked empty and was dropped, so the
    legend vanished from the converted document.
    """
    with_table = TEXTBOX.replace(
        "<w:p><w:r><w:t>Card text</w:t></w:r></w:p>",
        '<w:tbl><w:tblPr/><w:tblGrid><w:gridCol w:w="1000"/></w:tblGrid>'
        '<w:tr><w:tc><w:tcPr><w:tcW w:w="1000" w:type="dxa"/></w:tcPr>'
        "<w:p><w:r><w:t>Autumn 35</w:t></w:r></w:p></w:tc></w:tr></w:tbl><w:p/>",
    )
    root, report = transform_body(
        tmp_path,
        anchor(with_table, h=("column", offset(0)), v=("paragraph", offset(0))) + SECTION,
    )
    assert report["textboxes"] == 1, "a box holding a table was treated as empty"
    assert "Autumn 35" in "".join(t.text or "" for t in root.iter(q("w", "t")))


def test_a_refused_asset_copy_still_leaves_the_document_verified(tmp_path):
    """The private asset copies are a fallback, not the deliverable.

    Measured on a real worksheet: 27 of 65 copies uploaded, the 28th was
    refused, and that one refusal abandoned the other 37 *and* skipped the
    document's own verification -- reporting a good conversion as failed.
    """
    body = anchor(PICTURE) + SECTION
    report, google = converted_job(
        tmp_path, body, media={"clip.wav": b"RIFF\x00\x00\x00\x00WAVE"}, refuse_assets=True
    )

    assert report["status"] == "completed_with_warnings", "the document itself uploaded fine"
    assert report["verification"] == "text_checked", "verification must not be skipped"
    assert report["documentId"], "the document is still the deliverable"

    incomplete = [w for w in report["warnings"] if w["code"] == "asset_copies_incomplete"]
    assert incomplete, "a person should still be told the copies are missing"
    assert incomplete[0]["saved"] == 0
    assert incomplete[0]["attempted"] >= 1
    assert incomplete[0]["reasons"] == ["http_429"], "the report should say which way it failed"
    assert google.uploads[-1]["name"] == "Conversion report.json", "the report is still saved"


def in_cell(inner):
    """One table with a single cell holding `inner`."""
    return (
        "<w:tbl><w:tblPr/><w:tblGrid><w:gridCol w:w='5000'/></w:tblGrid>"
        f"<w:tr><w:tc><w:tcPr/>{inner}</w:tc></w:tr></w:tbl>"
    )


def transformed(tmp_path, body):
    root = parse_xml(document(body))
    report = transform(root)
    return root, report


# A4 is 11906 twips wide. With 1440 twip margins, 9026 are printable.
A4_SECTION = (
    "<w:p><w:pPr><w:sectPr>"
    '<w:pgSz w:w="11906" w:h="16838"/>'
    '<w:pgMar w:left="1440" w:right="1440" w:top="1440" w:bottom="1440"/>'
    "</w:sectPr></w:pPr></w:p>"
)


def wide_table(inner="", columns=(6000, 6000)):
    grid = "".join(f"<w:gridCol w:w='{w}'/>" for w in columns)
    # `inner` goes in the first cell only, so counts are not silently doubled.
    cells = "".join(
        f"<w:tc><w:tcPr><w:tcW w:w='{w}' w:type='dxa'/></w:tcPr>{inner if n == 0 else ''}</w:tc>"
        for n, w in enumerate(columns)
    )
    return f"<w:tbl><w:tblPr/><w:tblGrid>{grid}</w:tblGrid><w:tr>{cells}</w:tr></w:tbl>"


def parse_xml(text):
    from defusedxml.ElementTree import fromstring

    return fromstring(text)


def test_a_picture_floating_inside_a_cell_becomes_cell_content(tmp_path):
    """A floating picture is positioned against the page, never its cell.

    So the row stays as short as its text and the picture is drawn across the
    borders. Inline content contributes to the cell's height instead.
    """
    body = in_cell(anchor(PICTURE, h=("column", offset(0)), v=("paragraph", offset(0)))) + SECTION
    root, report = transformed(tmp_path, body)

    assert root.find(".//" + q("wp", "anchor")) is None, "it must stop floating"
    inline = root.find(".//" + q("wp", "inline"))
    assert inline is not None, "it should become inline cell content"
    assert report["picturesInlined"] == 1

    # The picture itself must survive intact, not be rebuilt from guesses.
    assert inline.find(".//" + q("a", "blip")).get(q("r", "embed")) == "rId1"
    assert inline.find(q("wp", "extent")).get("cx") == "3000000"

    names = [local(child.tag) for child in inline]
    assert names == sorted(names, key=["extent", "effectExtent", "docPr", "graphic"].index), names


def test_a_row_that_gains_an_inline_picture_is_protected_from_splitting(tmp_path):
    """#55: a row #34 just made taller must not split across a page break."""
    body = in_cell(anchor(PICTURE, h=("column", offset(0)), v=("paragraph", offset(0)))) + SECTION
    root, report = transformed(tmp_path, body)
    assert report["rowsProtected"] == 1
    row = root.find(".//" + q("w", "tr"))
    cant_split = row.find(q("w", "trPr") + "/" + q("w", "cantSplit"))
    assert cant_split is not None


TINY_PAGE = (
    "<w:p><w:pPr><w:sectPr>"
    '<w:pgSz w:w="11906" w:h="1000"/>'
    '<w:pgMar w:left="0" w:right="0" w:top="0" w:bottom="0"/>'
    "</w:sectPr></w:pPr></w:p>"
)


def test_a_picture_taller_than_the_page_leaves_its_row_unprotected(tmp_path):
    """Word cannot honour w:cantSplit on a row already taller than a page."""
    body = in_cell(anchor(PICTURE, h=("column", offset(0)), v=("paragraph", offset(0)))) + TINY_PAGE
    root, report = transformed(tmp_path, body)
    assert report["rowsProtected"] == 0
    row = root.find(".//" + q("w", "tr"))
    trPr = row.find(q("w", "trPr"))
    assert trPr is None or trPr.find(q("w", "cantSplit")) is None


def test_a_picture_floating_outside_any_cell_is_left_alone(tmp_path):
    """A logo in a letterhead belongs where its author put it.

    Recovering which cell an image *visually* sits in, when the anchor says
    otherwise, needs geometry. Guessing is worse than leaving it.
    """
    body = anchor(PICTURE, h=("page", offset(0)), v=("page", offset(0))) + SECTION
    root, report = transformed(tmp_path, body)

    assert root.find(".//" + q("wp", "anchor")) is not None, "it should still float"
    assert root.find(".//" + q("wp", "inline")) is None
    assert report["picturesInlined"] == 0


def test_a_picture_sent_behind_the_text_stays_floating(tmp_path):
    """A backdrop is deliberate. Inlining it would push the text down a page."""
    body = in_cell(anchor(PICTURE, behind="1", h=("page", offset(0)))) + SECTION
    root, report = transformed(tmp_path, body)

    assert root.find(".//" + q("wp", "anchor")) is not None
    assert report["picturesInlined"] == 0


def widths(root):
    return [int(c.get(q("w", "w"))) for c in root.iter(q("w", "gridCol"))]


def test_a_table_wider_than_the_paper_is_brought_within_the_margins():
    """Word lets a table state more columns than the page can hold.

    Measured on a real worksheet: about 575pt of columns in about 523pt of
    printable width, so every row crossed the right margin whatever the
    images did.
    """
    root = parse_xml(document(wide_table() + A4_SECTION))
    report = transform(root)

    assert sum(widths(root)) <= 9026, "the table must fit between the margins"
    assert widths(root) == [4513, 4513], "columns keep their proportions"
    assert report["tablesNarrowed"] == 1

    stated = [int(c.get(q("w", "w"))) for c in root.iter(q("w", "tcW"))]
    assert stated == [4513, 4513], "the cells must agree with the grid they sit in"


def test_a_table_that_already_fits_is_left_exactly_as_it_was():
    root = parse_xml(document(wide_table(columns=(4000, 4000)) + A4_SECTION))
    report = transform(root)

    assert widths(root) == [4000, 4000], "nothing to fix means nothing to change"
    assert report["tablesNarrowed"] == 0


def test_a_picture_comes_down_with_the_column_that_holds_it():
    """A picture sized for the old column would overflow the narrowed one."""
    # Built here rather than from PICTURE: this needs the <a:ext> geometry a
    # real picture carries, so the outer frame and inner shape can be compared.
    picture = (
        "<w:p><w:r><w:drawing><wp:inline>"
        "<wp:extent cx='3810000' cy='1905000'/><wp:docPr/>"
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        "<pic:pic><pic:blipFill><a:blip r:embed='rId1'/></pic:blipFill>"
        "<pic:spPr><a:xfrm><a:ext cx='3810000' cy='1905000'/></a:xfrm></pic:spPr></pic:pic>"
        "</a:graphicData></a:graphic>"
        "</wp:inline></w:drawing></w:r></w:p>"
    )
    root = parse_xml(document(wide_table(picture) + A4_SECTION))
    report = transform(root)

    extent = root.find(".//" + q("wp", "extent"))
    column = widths(root)[0]
    limit = (column - 216) * 635  # both default cell margins
    assert int(extent.get("cx")) <= limit, "the picture must fit its cell"
    assert report["picturesShrunk"] == 1

    # Shape is preserved: the inner geometry moves with the outer frame.
    assert int(extent.get("cy")) < 1905000
    inner = root.find(".//" + q("a", "ext"))
    assert int(inner.get("cx")) == int(extent.get("cx")), "frame and geometry must agree"


def test_a_nested_table_is_measured_against_its_cell_not_the_page():
    """A nested table is bounded by its cell. Shrinking it against the page
    would compound with the shrink its parent already took."""
    inner = wide_table(columns=(6000, 6000))
    root = parse_xml(document(wide_table(inner) + A4_SECTION))
    report = transform(root)

    assert report["tablesNarrowed"] == 1, "only the outer table is measured"
    assert widths(root)[2:] == [6000, 6000], "the nested grid is left alone"


def inline_picture(cx, cy):
    return (
        "<w:p><w:r><w:drawing><wp:inline>"
        f"<wp:extent cx='{cx}' cy='{cy}'/><wp:docPr/>"
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f"<pic:pic><pic:spPr><a:xfrm><a:ext cx='{cx}' cy='{cy}'/></a:xfrm></pic:spPr></pic:pic>"
        "</a:graphicData></a:graphic>"
        "</wp:inline></w:drawing></w:r></w:p>"
    )


def test_a_tracked_page_setup_change_is_measured_by_the_current_page():
    """w:sectPrChange keeps the previous properties inside the current ones,
    after them in document order. Measuring those would use the old page."""
    body_section = (
        "<w:sectPr><w:pgSz w:w='11906' w:h='16838'/>"
        "<w:pgMar w:left='1440' w:right='1440' w:top='1440' w:bottom='1440'/>"
        "<w:sectPrChange w:id='1' w:author='a'><w:sectPr>"
        "<w:pgSz w:w='16838' w:h='11906'/>"
        "<w:pgMar w:left='720' w:right='720' w:top='720' w:bottom='720'/>"
        "</w:sectPr></w:sectPrChange></w:sectPr>"
    )
    root = parse_xml(document(wide_table() + body_section))
    report = transform(root)

    assert report["tablesNarrowed"] == 1
    assert sum(widths(root)) <= 9026, "measured against the current A4 page, not the old one"


def test_the_tables_own_stated_width_is_narrowed_with_its_grid():
    table = wide_table().replace(
        "<w:tblPr/>", "<w:tblPr><w:tblW w:w='12000' w:type='dxa'/></w:tblPr>"
    )
    root = parse_xml(document(table + A4_SECTION))
    transform(root)

    stated = int(root.find(".//" + q("w", "tblW")).get(q("w", "w")))
    assert stated == sum(widths(root)), "the table must not claim a width its grid no longer has"


def test_a_nested_tables_cells_keep_the_widths_its_grid_still_has():
    inner = wide_table(columns=(6000, 6000))
    root = parse_xml(document(wide_table(inner) + A4_SECTION))
    transform(root)

    nested = root.findall(".//" + q("w", "tbl"))[1]
    cells = [int(w.get(q("w", "w"))) for w in nested.iter(q("w", "tcW"))]
    assert cells == [6000, 6000], "nested cells must still agree with their untouched grid"


def test_a_picture_in_a_merged_cell_is_measured_by_every_column_it_spans():
    # The picture fits the two narrowed columns together, so it must not shrink.
    table = (
        "<w:tbl><w:tblPr/><w:tblGrid><w:gridCol w:w='6000'/><w:gridCol w:w='6000'/></w:tblGrid>"
        f"<w:tr><w:tc><w:tcPr><w:gridSpan w:val='2'/></w:tcPr>{inline_picture(4500000, 2250000)}"
        "</w:tc></w:tr>"
        "<w:tr><w:tc><w:p/></w:tc><w:tc><w:p/></w:tc></w:tr></w:tbl>"
    )
    root = parse_xml(document(table + A4_SECTION))
    report = transform(root)

    assert report["tablesNarrowed"] == 1
    assert int(root.find(".//" + q("wp", "extent")).get("cx")) == 4500000
    assert report["picturesShrunk"] == 0


def test_a_cell_that_cannot_be_placed_on_the_grid_keeps_its_picture():
    # Three cells over a two-column grid: the third has no column to measure.
    # Big enough that shrinking it against a guessed width would show.
    table = (
        "<w:tbl><w:tblPr/><w:tblGrid><w:gridCol w:w='6000'/><w:gridCol w:w='6000'/></w:tblGrid>"
        "<w:tr><w:tc><w:p/></w:tc><w:tc><w:p/></w:tc>"
        f"<w:tc>{inline_picture(5000000, 2500000)}</w:tc></w:tr></w:tbl>"
    )
    root = parse_xml(document(table + A4_SECTION))
    report = transform(root)

    assert int(root.find(".//" + q("wp", "extent")).get("cx")) == 5000000
    assert report["picturesShrunk"] == 0


def test_a_width_word_wrote_as_a_decimal_is_still_a_width():
    """Word writes `w:w="11504.0"`, and the schema allows it.

    Read as an integer it measured as nothing at all, so the table's own width
    survived a narrowing that moved every column under it. A real worksheet
    came out declaring itself three quarters of an inch wider than the paper
    while its grid said otherwise, and the two then disagreed for the importer
    to settle however it liked.
    """
    table = wide_table().replace(
        "<w:tblPr/>", "<w:tblPr><w:tblW w:w='12000.0' w:type='dxa'/></w:tblPr>"
    )
    root = parse_xml(document(table + A4_SECTION))
    report = transform(root)

    assert report["tablesNarrowed"] == 1
    stated = root.find(".//" + q("w", "tblW")).get(q("w", "w"))
    assert stated == str(sum(widths(root))), "the table must not claim a width its grid lost"
    assert "." not in stated, "a width is written back as a whole number of twips"


def test_the_layout_passes_say_what_they_did_in_the_report(tmp_path):
    """Counters that never reach the report cannot measure anything.

    `picturesInlined`, `tablesNarrowed` and `picturesShrunk` were added to
    diagnose a real document and were dropped twice on the way out -- once by
    the per-part aggregation and once by the report's own whitelist. A
    conversion run made to measure them reported none of them.
    """
    body = in_cell(anchor(PICTURE)) + SECTION
    report, _ = converted_job(tmp_path, body)
    for key in ("picturesInlined", "tablesNarrowed", "picturesShrunk"):
        assert key in report["conversion"], f"{key} never reaches the report"
    assert report["conversion"]["picturesInlined"] == 1


def test_a_replaced_typeface_is_named_in_the_report(tmp_path):
    """PROJECT.md: every change is reported.

    A family swapped under #27 was applied silently on the Docs path, though
    the Slides path had always shown it. "Baskerville became Libre
    Baskerville" is exactly the kind of thing a person can check; a document
    that quietly changed typeface is not.
    """
    body = para("<w:r><w:rPr><w:rFonts w:ascii='Baskerville'/></w:rPr><w:t>Hello</w:t></w:r>")
    report, _ = converted_job(tmp_path, body + SECTION)

    substitutions = report["conversion"]["fontSubstitutions"]
    assert substitutions == {"Baskerville -> Libre Baskerville": 1}, substitutions


# ------------------------------------------- pictures anchored above a table


def question_table(rows=2, columns=(5752, 5752), heading="Can I count to ten?"):
    """A worksheet table: a heading row, then numbered rows with empty cells."""
    grid = "".join(f"<w:gridCol w:w='{w}'/>" for w in columns)
    head = "".join(f"<w:tc><w:p><w:r><w:t>{heading}</w:t></w:r></w:p></w:tc>" for _ in columns)
    body = "".join(
        "<w:tr>"
        + "".join(f"<w:tc><w:p><w:r><w:t>{n + 1}.</w:t></w:r></w:p></w:tc>" for _ in columns)
        + "</w:tr>"
        for n in range(rows)
    )
    return f"<w:tbl><w:tblPr/><w:tblGrid>{grid}</w:tblGrid><w:tr>{head}</w:tr>{body}</w:tbl>"


def floating(across, down, cx=2000000, frame_h="column", frame_v="paragraph"):
    return run(PICTURE, h=(frame_h, offset(across)), v=(frame_v, offset(down)), cx=cx, cy=1000000)


def placed_pictures(body):
    root = parse_xml(document(body + A4_SECTION))
    report = transform(root)
    cells = [
        [
            "".join(t.text or "" for t in cell.iter(q("w", "t"))).strip(),
            len(list(cell.iter(q("wp", "inline")))),
        ]
        for cell in root.iter(q("w", "tc"))
    ]
    return report, cells


def test_a_picture_floating_above_a_table_lands_in_the_cell_it_was_drawn_over():
    """Measured on a real worksheet: 45 question pictures were anchored to the
    paragraph above their table, positioned so they appeared over its cells.
    Google places those against the page, so they land across the borders."""
    body = para(
        floating(200000, 100000),  # left column, first row
        floating(4000000, 100000),  # right column, first row
        floating(200000, 2000000),  # left column, second row
        floating(4000000, 2000000),  # right column, second row
    ) + question_table(rows=2)
    report, cells = placed_pictures(body)

    assert report["picturesPlaced"] == 4
    assert report["picturesUnplaced"] == 0
    # The heading row is untouched; each numbered cell gains exactly one picture.
    assert cells == [
        ["Can I count to ten?", 0],
        ["Can I count to ten?", 0],
        ["1.", 1],
        ["1.", 1],
        ["2.", 1],
        ["2.", 1],
    ], cells


def test_pictures_stacked_in_separate_paragraphs_above_a_table_are_placed():
    """A worksheet often gives each question picture its own paragraph rather
    than several inside one. See #55: the walk above the table has to cross
    every paragraph that holds nothing but pictures, not just the last one.
    """
    body = (
        para(floating(200000, 100000))
        + para(floating(4000000, 100000))
        + para(floating(200000, 2000000))
        + para(floating(4000000, 2000000))
        + question_table(rows=2)
    )
    report, cells = placed_pictures(body)

    assert report["picturesPlaced"] == 4
    assert report["picturesUnplaced"] == 0
    assert cells == [
        ["Can I count to ten?", 0],
        ["Can I count to ten?", 0],
        ["1.", 1],
        ["1.", 1],
        ["2.", 1],
        ["2.", 1],
    ], cells


def test_a_blank_paragraph_between_stacked_pictures_is_walked_through():
    """An author's own spacer line between two picture paragraphs is not
    content that should stop the walk -- it is exactly what #42 protects."""
    body = (
        para(floating(200000, 100000))
        + "<w:p/>"
        + para(floating(4000000, 100000))
        + question_table(rows=1, columns=(5752, 5752))
    )
    report, cells = placed_pictures(body)
    assert report["picturesPlaced"] == 2
    assert report["picturesUnplaced"] == 0


def test_text_between_stacked_pictures_stops_the_walk():
    """A paragraph carrying real content -- a question's own instructions --
    is not a picture placeholder, so the walk above the table must not cross
    it. The picture on the far side of it is left exactly as it was found.
    """
    body = (
        para(floating(200000, 100000))
        + "<w:p><w:r><w:t>Read the question first.</w:t></w:r></w:p>"
        + para(floating(4000000, 100000))
        + question_table(rows=1, columns=(5752, 5752))
    )
    report, cells = placed_pictures(body)
    # Only the picture after the text (directly above the table) is placed.
    assert report["picturesPlaced"] == 1
    assert report["picturesUnplaced"] == 0
    assert [c for c in cells if c[1]] == [["1.", 1]]


def positioned_table(x, y, row_heights, columns=(3000, 3000), horz="page", vert="page"):
    """A table pinned to an exact page position, every row an exact height --
    the only shape #55's geometry pass can measure without guessing."""
    grid = "".join(f"<w:gridCol w:w='{w}'/>" for w in columns)
    rows = "".join(
        f"<w:tr><w:trPr><w:trHeight w:val='{h}' w:hRule='exact'/></w:trPr>"
        + "".join("<w:tc><w:p/></w:tc>" for _ in columns)
        + "</w:tr>"
        for h in row_heights
    )
    return (
        f"<w:tbl><w:tblPr><w:tblpPr w:horzAnchor='{horz}' w:vertAnchor='{vert}' "
        f"w:tblpX='{x}' w:tblpY='{y}'/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{rows}</w:tbl>"
    )


# Keeps every geometry test out of reach of the order-based pass above --
# that pass claims any picture anchored in the paragraph immediately before
# a table, which would leave these tests unable to tell which pass actually
# placed anything. A real paragraph of text in between stops it (see
# test_text_between_stacked_pictures_stops_the_walk) without affecting
# geometry, which doesn't care about document order at all.
NOT_ADJACENT_TO_TABLE = "<w:p><w:r><w:t>Something unrelated in between.</w:t></w:r></w:p>"


def test_a_picture_anchored_anywhere_is_placed_by_table_geometry():
    """#55's second half: geometry reaches a picture the order-based pass
    never would, because nothing connects it to the table in the XML."""
    table = positioned_table(1000, 1000, [2000], columns=(3000, 3000))
    body = (
        anchor(
            PICTURE, h=("page", offset(800000)), v=("page", offset(700000)), cx=500000, cy=500000
        )
        + NOT_ADJACENT_TO_TABLE
        + table
        + A4_SECTION
    )
    root = parse_xml(document(body))
    report = transform(root)
    assert report["picturesPlaced"] == 1
    assert report["picturesGeometryUncertain"] == 0
    cell = root.find(".//" + q("w", "tc"))
    assert list(cell.iter(q("wp", "inline"))), "the picture should have landed in the first cell"
    assert not list(root.iter(q("wp", "anchor"))), "nothing should still be floating"


def test_a_picture_straddling_two_cells_is_left_alone_and_reported():
    """Ambiguous is reported, never guessed -- even with exact geometry."""
    table = positioned_table(1000, 1000, [2000], columns=(3000, 3000))
    body = (
        anchor(
            PICTURE, h=("page", offset(2300000)), v=("page", offset(700000)), cx=600000, cy=500000
        )
        + NOT_ADJACENT_TO_TABLE
        + table
        + A4_SECTION
    )
    root = parse_xml(document(body))
    report = transform(root)
    assert report["picturesPlaced"] == 0
    assert report["picturesGeometryUncertain"] == 1
    assert list(root.iter(q("wp", "anchor"))), "the picture must still be floating, untouched"


def test_a_picture_nowhere_near_a_measurable_table_is_left_unreported():
    """Out of this pass's reach entirely -- a letterhead logo, say -- is
    simply not its business, not a defect to report."""
    table = positioned_table(1000, 1000, [2000], columns=(3000, 3000))
    body = (
        anchor(
            PICTURE, h=("page", offset(9000000)), v=("page", offset(9000000)), cx=500000, cy=500000
        )
        + NOT_ADJACENT_TO_TABLE
        + table
        + A4_SECTION
    )
    root = parse_xml(document(body))
    report = transform(root)
    assert report["picturesPlaced"] == 0
    assert report["picturesGeometryUncertain"] == 0
    assert list(root.iter(q("wp", "anchor")))


def test_a_placed_picture_is_centred_rather_than_given_a_recovered_offset():
    # The offset described a position on the page. Inside a cell it would mean
    # something else entirely, so it is deliberately not carried across.
    body = para(floating(200000, 100000), floating(4000000, 100000)) + question_table(rows=1)
    root = parse_xml(document(body + A4_SECTION))
    transform(root)

    holder = next(p for p in root.iter(q("w", "p")) if list(p.iter(q("wp", "inline"))))
    assert holder.find(q("w", "pPr") + "/" + q("w", "jc")).get(q("w", "val")) == "center"
    assert not list(root.iter(q("wp", "anchor"))), "nothing should still be floating"


def test_more_pictures_than_rows_is_reported_rather_than_guessed():
    """The stack says how the pictures are ordered, not which row is which."""
    body = para(
        floating(200000, 100000), floating(200000, 2000000), floating(200000, 4000000)
    ) + question_table(rows=2)
    report, cells = placed_pictures(body)

    assert report["picturesPlaced"] == 0
    assert report["picturesUnplaced"] == 3
    assert all(count == 0 for _, count in cells), "every cell is left as it was"


def test_two_vertical_origins_are_not_ranked_against_each_other():
    """Offsets from different origins differ by a constant, and sorting them
    together orders the pictures arbitrarily.

    A page origin can be resolved against a paragraph one when the paragraph
    starts the text area, because the constant is then the top margin exactly.
    Nothing else can: a margin origin moves with the section's own geometry.
    """
    body = para(
        floating(200000, 100000),
        floating(200000, 2000000, frame_v="margin"),
    ) + question_table(rows=2, columns=(5752,))
    report, _ = placed_pictures(body)

    assert report["picturesPlaced"] == 0
    assert report["picturesUnplaced"] == 2


def test_a_page_relative_offset_is_measured_from_the_margin_not_the_paper():
    # Exact arithmetic rather than a guess, so it is worth recovering: the A4
    # section's left margin (1440 twips) comes off before the offset means
    # anything. It was once written here as 457200, half that, and the test
    # still passed only because a picture's centre used to choose its column.
    margin = 1440 * 635
    body = para(
        floating(200000 + margin, 100000, frame_h="page"),
        floating(4000000 + margin, 100000, frame_h="page"),
    ) + question_table(rows=1)
    report, cells = placed_pictures(body)

    assert report["picturesPlaced"] == 2, report
    assert cells == [["Can I count to ten?", 0], ["Can I count to ten?", 0], ["1.", 1], ["1.", 1]]


def test_a_cell_that_already_holds_content_is_not_treated_as_free():
    body = para(floating(200000, 100000)) + question_table(rows=1, columns=(5752,)).replace(
        "<w:tc><w:p><w:r><w:t>1.</w:t></w:r></w:p></w:tc>",
        "<w:tc><w:p><w:r><w:t>Write your answer here</w:t></w:r></w:p></w:tc>",
    )
    report, _ = placed_pictures(body)

    assert report["picturesPlaced"] == 0
    assert report["picturesUnplaced"] == 1


def inline_in_cell(cx=1500000):
    return (
        f'<w:p><w:r><w:drawing><wp:inline><wp:extent cx="{cx}" cy="500000"/>'
        f"<wp:docPr/>{PICTURE}</wp:inline></w:drawing></w:r></w:p>"
    )


def paired_table(rows=2, columns=(5752, 5752)):
    """A table whose every question cell already holds one picture."""
    grid = "".join(f"<w:gridCol w:w='{w}'/>" for w in columns)
    head = "".join("<w:tc><w:p><w:r><w:t>Can I count?</w:t></w:r></w:p></w:tc>" for _ in columns)
    body = "".join(
        "<w:tr>"
        + "".join(
            f"<w:tc><w:p><w:r><w:t>{n + 1}.</w:t></w:r></w:p>{inline_in_cell()}</w:tc>"
            for _ in columns
        )
        + "</w:tr>"
        for n in range(rows)
    )
    return f"<w:tbl><w:tblPr/><w:tblGrid>{grid}</w:tblGrid><w:tr>{head}</w:tr>{body}</w:tbl>"


def test_a_second_picture_is_appended_when_every_cell_already_holds_one():
    """A worksheet often gives each question two pictures -- one in the cell
    and one floating over it. Once #34 has inlined the first, every cell is
    full, and appending is the only reading that places anything at all."""
    body = para(
        floating(200000, 100000),
        floating(4000000, 100000),
        floating(200000, 2000000),
        floating(4000000, 2000000),
    ) + paired_table(rows=2)
    root = parse_xml(document(body + A4_SECTION))
    report = transform(root)

    assert report["picturesPlaced"] == 4
    assert report["picturesUnplaced"] == 0
    per_cell = [len(list(tc.iter(q("wp", "inline")))) for tc in root.iter(q("w", "tc"))]
    assert per_cell == [0, 0, 2, 2, 2, 2], per_cell


def test_a_page_offset_is_ranked_with_a_paragraph_offset_when_the_top_is_known():
    """The constant between the two is the top margin, exactly -- but only
    when the paragraph starts the text area."""
    top = 914400  # the A4 fixture's 1440 dxa top margin
    body = para(
        floating(200000, top + 100000, frame_v="page"),
        floating(200000, 2000000),
    ) + question_table(rows=2, columns=(5752,))
    root = parse_xml(document(body + A4_SECTION))
    report = transform(root)

    assert report["picturesPlaced"] == 2, report
    assert report["picturesUnplaced"] == 0
    per_cell = [len(list(tc.iter(q("wp", "inline")))) for tc in root.iter(q("w", "tc"))]
    assert per_cell == [0, 1, 1]


def test_a_page_offset_is_still_refused_when_the_paragraph_is_not_at_the_top():
    # Anything above it moves the paragraph down by an unknown amount, so the
    # two origins cannot be ranked against each other.
    body = (
        para("<w:r><w:t>A heading</w:t></w:r>")
        + para(
            floating(200000, 1014400, frame_v="page"),
            floating(200000, 2000000),
        )
        + question_table(rows=2, columns=(5752,))
    )
    root = parse_xml(document(body + A4_SECTION))
    report = transform(root)

    assert report["picturesPlaced"] == 0
    assert report["picturesUnplaced"] == 2


# ------------------------------- blank lines that were holding a place (#42 x #34)

BLANK = "<w:p/>"


def cell_paragraphs(root):
    cell = root.find(".//" + q("w", "tc"))
    return [
        "picture"
        if list(p.iter(q("wp", "inline")))
        else ("".join(t.text or "" for t in p.iter(q("w", "t"))) or "blank")
        for p in cell.findall(q("w", "p"))
    ]


def test_blank_lines_that_were_holding_a_pictures_place_are_reclaimed():
    """A worksheet reserves room for a picture floating over a cell by typing
    blank lines inside it. Since #34 the picture is inside the cell and brings
    its own height, so keeping both counts the same space twice -- measured at
    9.7in of blank on top of 63.8in of picture across 32 cells."""
    body = in_cell(para("<w:r><w:t>1.</w:t></w:r>") + BLANK * 3 + anchor(PICTURE)) + A4_SECTION
    root = parse_xml(document(body))
    report = transform(root)

    assert report["picturesInlined"] == 1
    assert report["blankLinesReclaimed"] == 3
    assert cell_paragraphs(root) == ["1.", "picture"], cell_paragraphs(root)


def test_a_cell_that_gains_no_picture_keeps_every_blank_line():
    """#42's rule is untouched wherever there is no picture to account for."""
    body = in_cell(para("<w:r><w:t>Name</w:t></w:r>") + BLANK * 3) + A4_SECTION
    root = parse_xml(document(body))
    report = transform(root)

    assert report["blankLinesReclaimed"] == 0
    assert cell_paragraphs(root) == ["Name", "blank", "blank", "blank"]


def test_a_cell_that_already_held_a_picture_keeps_its_blank_lines():
    # Nothing moved into this cell, so nothing in it was reserving space.
    inline = '<w:p><w:r><w:drawing><wp:inline><wp:extent cx="900000" cy="900000"/>'
    inline += f"<wp:docPr/>{PICTURE}</wp:inline></w:drawing></w:r></w:p>"
    body = in_cell(inline + BLANK * 2) + A4_SECTION
    root = parse_xml(document(body))
    report = transform(root)

    assert report["blankLinesReclaimed"] == 0
    assert cell_paragraphs(root) == ["picture", "blank", "blank"]


def test_reclaiming_never_empties_a_cell():
    # OOXML requires a cell to end with a paragraph; the picture's own
    # paragraph is what satisfies that here.
    body = in_cell(BLANK * 2 + anchor(PICTURE)) + A4_SECTION
    root = parse_xml(document(body))
    transform(root)

    cell = root.find(".//" + q("w", "tc"))
    assert cell.findall(q("w", "p")), "a cell must still hold a paragraph"
    assert local(list(cell)[-1].tag) == "p", "and must end with one"


# --------------------------------------------------- legacy VML (issue #48)


def wrapped_pict(inner):
    """A <w:pict> holding whatever VML the test wants, unlike `pict` above
    which always builds a single bare shape."""
    return f"<w:p><w:r><w:pict>{inner}</w:pict></w:r></w:p>"


def vml_shape(style="width:100pt;height:50pt", inner=""):
    return f"<v:shape style='{style}'><v:imagedata r:id='rId1'/>{inner}</v:shape>"


def test_a_captioned_legacy_photo_keeps_its_caption():
    """A v:group holding a picture and a text box is what a document that
    began life as a .doc is full of. The old rule took the picture and threw
    the caption away, then counted it as a successful conversion."""
    caption = "<v:textbox><w:txbxContent><w:p><w:r><w:t>Fig 1</w:t></w:r></w:p></w:txbxContent></v:textbox>"
    body = (
        wrapped_pict(f"<v:group>{vml_shape()}<v:shape>{caption}</v:shape></v:group>") + A4_SECTION
    )
    root = parse_xml(document(body))
    report = transform(root)

    text = "".join(t.text or "" for t in root.iter(q("w", "t")))
    assert "Fig 1" in text, "the caption must survive"
    assert report["legacyPictures"] == 0, "nothing was safely converted"
    assert report["unsupported"] == {"grouped legacy shape": 1}, report["unsupported"]


def test_a_picture_watermark_is_not_turned_into_inline_content():
    """Word's watermark is an absolutely positioned shape with a negative
    z-index. Inline it stops being a backdrop and pushes the page down."""
    style = "position:absolute;width:451pt;height:600pt;z-index:-251658752"
    root = parse_xml(document(wrapped_pict(vml_shape(style)) + A4_SECTION))
    report = transform(root)

    assert not list(root.iter(q("wp", "inline"))), "a watermark must stay where it is"
    assert root.find(".//" + q("v", "shape")) is not None, "and must not be deleted"
    assert report["unsupported"] == {"legacy watermark or background": 1}


def test_a_plain_legacy_picture_is_still_converted():
    root = parse_xml(document(wrapped_pict(vml_shape()) + A4_SECTION))
    report = transform(root)

    assert report["legacyPictures"] == 1
    assert report["unsupported"] == {}
    extent = root.find(".//" + q("wp", "extent"))
    assert int(extent.get("cx")) == 1270000, "100pt"


def test_a_size_is_read_from_the_right_property():
    # Unanchored, "width" also matches inside mso-width-percent, and the
    # picture is rebuilt at whatever number happened to come first.
    style = "mso-wrap-width:900pt;width:100pt;mso-wrap-height:9pt;height:50pt"
    root = parse_xml(document(wrapped_pict(vml_shape(style)) + A4_SECTION))
    transform(root)

    extent = root.find(".//" + q("wp", "extent"))
    assert (int(extent.get("cx")), int(extent.get("cy"))) == (1270000, 635000)


# ------------------------------------------------ schema validity (issue #44)


def declared_prefixes(data: bytes) -> set[str]:
    """The xmlns prefixes the serialised root actually declares."""
    import re as _re

    head = data.decode("utf-8")[: data.decode("utf-8").index(">") + 1]
    return set(_re.findall(r"xmlns:([A-Za-z0-9_.-]+)=", head))


def test_ignorable_never_names_a_prefix_the_output_does_not_declare():
    """Markup Compatibility requires an Ignorable prefix to be declared.

    ElementTree declares only the namespaces something in the tree uses, so a
    root carrying mc:Ignorable="w14 w15 wp14 w16se" came out still naming
    prefixes whose xmlns declaration had gone -- and the CLI hands that file to
    people to open in Word.
    """
    from workspace_toolkit.docs import serialise

    body = "<w:p><w:r><w:t>Hello</w:t></w:r></w:p>" + SECTION
    root = parse_xml(
        f'<w:document {XMLNS} mc:Ignorable="w14 w15 wp14 w16se w16cid">'
        f"<w:body>{body}</w:body></w:document>"
    )
    data = serialise(root)
    text = data.decode("utf-8")
    stated = (
        text[text.index("mc:Ignorable=") + 14 :].split('"')[0].split()
        if "mc:Ignorable=" in text
        else []
    )

    assert set(stated) <= declared_prefixes(data), f"{stated} vs {declared_prefixes(data)}"


def test_a_prefix_that_is_still_used_keeps_its_name_and_its_declaration():
    # w14 is used by the ink marker, so it must survive both the pruning and
    # the prefix mapping -- ns0 would break the Ignorable text just as badly.
    from workspace_toolkit.docs import serialise

    body = f"<w:p><w:r>{INK}</w:r></w:p>" + SECTION
    root = parse_xml(
        f'<w:document {XMLNS} mc:Ignorable="w14 w15"><w:body>{body}</w:body></w:document>'
    )
    data = serialise(root)
    text = data.decode("utf-8")

    assert 'mc:Ignorable="w14"' in text, text[:400]
    assert "xmlns:w14=" in text
    assert "ns0" not in text


def test_a_converted_text_box_never_leaves_a_cell_ending_in_a_table():
    """Word requires a cell's last block to be a paragraph. A text box whose
    last block is a table left the cell ending in w:tbl."""
    inner = "<w:tbl><w:tblPr/><w:tblGrid><w:gridCol w:w='2000'/></w:tblGrid>"
    inner += "<w:tr><w:tc><w:p><w:r><w:t>Cell</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
    textbox = (
        '<a:graphic><a:graphicData uri="x"><wps:wsp><wps:spPr/>'
        f"<wps:txbx><w:txbxContent><w:p><w:r><w:t>Lead</w:t></w:r></w:p>{inner}"
        "</w:txbxContent></wps:txbx></wps:wsp></a:graphicData></a:graphic>"
    )
    body = anchor(textbox, h=("column", offset(0)), v=("paragraph", offset(0))) + A4_SECTION
    root = parse_xml(document(body))
    report = transform(root)

    assert report["textboxes"] == 1
    outer = root.find(".//" + q("w", "tc"))
    assert local(list(outer)[-1].tag) == "p", [local(c.tag) for c in outer]


# ------------------------------------------------- a stretched flat image


def png(width, height):
    """A valid PNG header at a stated pixel size; the pixels never get read."""
    import struct

    ihdr = struct.pack(">II", width, height) + b"\x08\x06\x00\x00\x00"
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + ihdr + b"\x00" * 4


def picture_rels():
    return (
        f'<Relationships xmlns="{REL_NS}">'
        f'<Relationship Id="rId1" Type="{NS["r"]}/image" Target="media/image1.png"/>'
        "</Relationships>"
    )


def analysed(tmp_path, body, media, name="flat.docx"):
    from workspace_toolkit.docx import analyse

    path = tmp_path / name
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for part, content in docx_parts(body, media).items():
            archive.writestr(part, content)
        archive.writestr("word/_rels/document.xml.rels", picture_rels())
    return analyse(path, tmp_path / "out", Settings())


def test_one_pixel_stretched_across_a_page_is_reported(tmp_path):
    """A concern form arrived as a single 1x1 PNG drawn at 7.5 x 11.2 inches,
    with the form's own tables and text gone. Word showed an empty document and
    we reported nothing at all."""
    body = anchor(PICTURE, cx=6858000, cy=10248265) + SECTION
    manifest = analysed(tmp_path, body, {"image1.png": png(1, 1)})

    flat = [w for w in manifest["warnings"] if w["code"] == "flat_image"]
    assert len(flat) == 1, [w["code"] for w in manifest["warnings"]]
    assert flat[0]["storedPixels"] == [1, 1]
    # Nothing is lost by the conversion; what is in the file is what converts.
    # Whether that is what the author put there is a question for a person.
    assert flat[0]["classification"] == "IGNORED"


def test_a_real_picture_is_not_reported(tmp_path):
    body = anchor(PICTURE, cx=6858000, cy=10248265) + SECTION
    manifest = analysed(tmp_path, body, {"image1.png": png(1200, 1600)})
    assert not [w for w in manifest["warnings"] if w["code"] == "flat_image"]


def test_a_small_image_drawn_small_is_ordinary(tmp_path):
    # A few pixels drawn at a few pixels is a spacer or a rule, not a loss.
    body = anchor(PICTURE, cx=90000, cy=90000) + SECTION
    manifest = analysed(tmp_path, body, {"image1.png": png(1, 1)})
    assert not [w for w in manifest["warnings"] if w["code"] == "flat_image"]


def test_an_unreadable_image_format_says_nothing_either_way(tmp_path):
    body = anchor(PICTURE, cx=6858000, cy=10248265) + SECTION
    manifest = analysed(tmp_path, body, {"image1.png": b"not an image at all"})
    assert not [w for w in manifest["warnings"] if w["code"] == "flat_image"]


def test_every_image_header_word_writes_is_measured():
    import struct

    from workspace_toolkit.docx import pixel_size

    assert pixel_size(png(7, 9)) == (7, 9)
    assert pixel_size(b"GIF89a" + struct.pack("<HH", 11, 13)) == (11, 13)
    assert pixel_size(b"BM" + b"\x00" * 16 + struct.pack("<ii", 17, 19)) == (17, 19)
    jpeg = b"\xff\xd8" + b"\xff\xc0" + struct.pack(">H", 17) + b"\x08" + struct.pack(">HH", 23, 21)
    assert pixel_size(jpeg + b"\x00" * 10) == (21, 23), "JPEG states height before width"
    assert pixel_size(b"nonsense") is None

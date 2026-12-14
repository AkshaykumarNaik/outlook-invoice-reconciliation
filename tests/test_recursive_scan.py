import io
import zipfile

from outlook_invoice_reconciliation.models import AttachmentKind, AttachmentSource, ProcessingStatus
from outlook_invoice_reconciliation.recursive_scan import RecursiveAttachmentScanner


def root_source() -> AttachmentSource:
    return AttachmentSource(
        message_id="m1",
        attachment_id="a1",
        original_filename="bundle.bin",
        declared_mime_type="application/octet-stream",
        declared_size=None,
        attachment_kind=AttachmentKind.FILE,
        is_inline=False,
    )


def make_zip() -> bytes:
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("nested/invoice.dat", b"%PDF-1.7\ninvoice")
    return stream.getvalue()


def test_nested_pdf_is_discovered_even_with_wrong_name():
    results = RecursiveAttachmentScanner().scan(root_source(), make_zip())

    assert len(results) == 2
    child = results[1].metadata
    assert child.source.original_filename == "nested/invoice.dat"
    assert child.detected_file_type == "pdf"
    assert child.is_pdf_candidate is True


def test_depth_limit_is_recorded():
    scanner = RecursiveAttachmentScanner(max_depth=0)
    results = scanner.scan(root_source(), make_zip())

    assert results[0].metadata.status is ProcessingStatus.EXTRACTION_LIMIT


def test_unsafe_member_is_not_extracted():
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("../outside.dat", b"%PDF-1.7")

    results = RecursiveAttachmentScanner().scan(root_source(), stream.getvalue())

    assert results[-1].metadata.status is ProcessingStatus.MANUAL_REVIEW
    assert results[-1].content == b""


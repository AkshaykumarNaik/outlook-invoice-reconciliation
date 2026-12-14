from outlook_invoice_reconciliation.detection import AttachmentInspector
from outlook_invoice_reconciliation.models import AttachmentKind, AttachmentSource, ProcessingStatus


def source(name: str, mime: str | None = None) -> AttachmentSource:
    return AttachmentSource(
        message_id="m1",
        attachment_id="a1",
        original_filename=name,
        declared_mime_type=mime,
        declared_size=None,
        attachment_kind=AttachmentKind.FILE,
        is_inline=False,
    )


def test_pdf_with_dat_extension_is_candidate():
    metadata = AttachmentInspector().inspect(source("invoice.dat", "application/octet-stream"), b"%PDF-1.7\nbody")

    assert metadata.detected_file_type == "pdf"
    assert metadata.is_pdf_candidate is True
    assert metadata.declared_extension == ".dat"
    assert metadata.status is ProcessingStatus.PDF_CANDIDATE


def test_zip_signature_is_container_candidate():
    metadata = AttachmentInspector().inspect(source("documents.bin"), b"PK\x03\x04" + b"x")

    assert metadata.detected_file_type == "zip"
    assert metadata.is_container_candidate is True
    assert metadata.status is ProcessingStatus.CONTAINER


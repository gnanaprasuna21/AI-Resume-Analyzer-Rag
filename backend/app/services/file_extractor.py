"""In-memory PDF and DOCX validation and text extraction service."""

from __future__ import annotations

import io
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Optional

import fitz  # PyMuPDF

from app.config import settings

SUPPORTED_EXTENSIONS = {".pdf", ".docx"}
PDF_MAGIC_BYTES = b"%PDF-"
ZIP_MAGIC_BYTES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
MAX_DOCX_XML_BYTES = 20 * 1024 * 1024  # Guard against zip bombs (20 MB)
WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class ResumeFileError(Exception):
    """Raised when an uploaded resume file is invalid or unreadable."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class ExtractedDocument:
    """Result of validating and extracting text from an uploaded resume."""

    text: str
    file_type: str  # "pdf" or "docx"
    page_count: Optional[int] = None


def _get_extension(filename: str) -> str:
    lower = (filename or "").strip().lower()
    if "." not in lower:
        return ""
    return "." + lower.rsplit(".", 1)[1]


def _clean_text(raw_text: str) -> str:
    """Normalize line endings and trim excessive blank lines while preserving layout."""
    lines = [line.rstrip() for line in raw_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    cleaned_lines: list[str] = []
    blank_streak = 0
    for line in lines:
        if line.strip():
            blank_streak = 0
            cleaned_lines.append(line.strip())
        else:
            blank_streak += 1
            if blank_streak <= 1:
                cleaned_lines.append("")
    return "\n".join(cleaned_lines).strip()


def _extract_pdf_text(file_bytes: bytes) -> ExtractedDocument:
    """Validate PDF signature and extract text in memory using PyMuPDF."""
    # Allow leading whitespace rarely seen before %PDF- in some generators
    header = file_bytes[:1024]
    if PDF_MAGIC_BYTES not in header:
        raise ResumeFileError(
            "Invalid PDF file content. The uploaded file does not appear to be a real PDF.",
            status_code=400,
        )

    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as pdf_doc:
            if pdf_doc.is_encrypted:
                raise ResumeFileError(
                    "Password-protected PDFs are not supported. Please upload an unlocked PDF.",
                    status_code=400,
                )
            page_count = pdf_doc.page_count
            pages_text = [page.get_text("text") or "" for page in pdf_doc]
    except ResumeFileError:
        raise
    except Exception as exc:
        raise ResumeFileError(
            "Could not read the uploaded PDF file. It may be corrupted.",
            status_code=400,
        ) from exc

    combined = _clean_text("\n\n".join(pages_text))
    if not combined:
        raise ResumeFileError(
            "No extractable text was found in this PDF. It looks like a scanned or image-based PDF. "
            "OCR support is not available yet — please upload a text-based PDF or DOCX file.",
            status_code=422,
        )

    return ExtractedDocument(text=combined, file_type="pdf", page_count=page_count)


def _extract_docx_text(file_bytes: bytes) -> ExtractedDocument:
    """Validate DOCX archive and extract paragraphs/tables using Python stdlib only."""
    if not file_bytes.startswith(ZIP_MAGIC_BYTES):
        raise ResumeFileError(
            "Invalid DOCX file content. The uploaded file does not appear to be a valid Word (.docx) document.",
            status_code=400,
        )

    try:
        with zipfile.ZipFile(io.BytesIO(file_bytes)) as archive:
            names = set(archive.namelist())
            if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                raise ResumeFileError(
                    "Invalid DOCX structure. Please upload a standard Microsoft Word (.docx) resume.",
                    status_code=400,
                )

            info = archive.getinfo("word/document.xml")
            if info.file_size > MAX_DOCX_XML_BYTES:
                raise ResumeFileError(
                    "DOCX content exceeds safe processing limits.",
                    status_code=413,
                )

            xml_bytes = archive.read("word/document.xml")
            if len(xml_bytes) > MAX_DOCX_XML_BYTES:
                raise ResumeFileError(
                    "DOCX content exceeds safe processing limits.",
                    status_code=413,
                )
    except ResumeFileError:
        raise
    except zipfile.BadZipFile as exc:
        raise ResumeFileError(
            "Could not read the uploaded DOCX file. It may be corrupted.",
            status_code=400,
        ) from exc

    # Reject DTD/entity declarations before parsing XML (basic XXE / entity-bomb guard).
    upper_sample = xml_bytes[:4096].upper()
    if b"<!DOCTYPE" in upper_sample or b"<!ENTITY" in upper_sample:
        raise ResumeFileError(
            "Unsafe XML constructs detected in the uploaded DOCX file.",
            status_code=400,
        )

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise ResumeFileError(
            "Could not parse the text inside the uploaded DOCX file.",
            status_code=400,
        ) from exc

    paragraphs: list[str] = []
    # Collect text from every paragraph element (covers body paragraphs and table cells).
    for paragraph in root.iter(f"{WORD_NS}p"):
        parts: list[str] = []
        for elem in paragraph.iter():
            if elem.tag == f"{WORD_NS}t" and elem.text:
                parts.append(elem.text)
            elif elem.tag == f"{WORD_NS}tab":
                parts.append("\t")
            elif elem.tag == f"{WORD_NS}br":
                parts.append("\n")
        line = "".join(parts).strip()
        if line:
            paragraphs.append(line)

    combined = _clean_text("\n".join(paragraphs))
    if not combined:
        raise ResumeFileError(
            "No extractable text was found in this DOCX file. Please upload a text-based resume.",
            status_code=422,
        )

    return ExtractedDocument(text=combined, file_type="docx", page_count=None)


def extract_resume_text(filename: str, file_bytes: bytes) -> ExtractedDocument:
    """Validate uploaded file metadata & content and extract resume text in memory."""
    extension = _get_extension(filename)
    if extension not in SUPPORTED_EXTENSIONS:
        raise ResumeFileError(
            "Unsupported file type. Please upload a PDF (.pdf) or Word (.docx) resume.",
            status_code=415,
        )

    if not file_bytes or len(file_bytes) == 0:
        raise ResumeFileError(
            "The uploaded file is empty. Please choose a valid PDF or DOCX resume.",
            status_code=400,
        )

    if len(file_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise ResumeFileError(
            f"File is too large. Maximum allowed upload size is {settings.MAX_UPLOAD_SIZE_MB} MB.",
            status_code=413,
        )

    if extension == ".pdf":
        return _extract_pdf_text(file_bytes)
    return _extract_docx_text(file_bytes)

from io import BytesIO


class DocumentError(ValueError):
    pass


async def extract_text(file_name: str, content: bytes) -> str:
    suffix = file_name.lower().rsplit(".", 1)[-1] if "." in file_name else ""
    if suffix not in {"pdf", "docx"}:
        raise DocumentError("Upload a PDF or DOCX resume.")
    if not content:
        raise DocumentError("The uploaded resume is empty.")
    if suffix == "pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(BytesIO(content))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as exc:
            raise DocumentError("We could not read this PDF.") from exc
    else:
        try:
            from docx import Document

            document = Document(BytesIO(content))
            text = "\n".join(paragraph.text for paragraph in document.paragraphs)
        except Exception as exc:
            raise DocumentError("We could not read this DOCX.") from exc
    if len(text.strip()) < 40:
        raise DocumentError("The resume did not contain enough readable text.")
    return text.strip()
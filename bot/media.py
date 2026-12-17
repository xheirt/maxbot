"""Attachment download and document text extraction."""
import io
from pathlib import Path
from typing import Any
import httpx
from docx import Document
from pypdf import PdfReader
from bot.config import MAX_FILE_BYTES


def attachment_url(item: dict[str, Any]) -> str | None:
    payload = item.get("payload") or {}
    for key in ("url", "download_url", "file_url"):
        value = payload.get(key) or item.get(key)
        if isinstance(value, str) and value.startswith("https://"):
            return value
    return None


async def download_file(url: str) -> tuple[bytes, str]:
    async with httpx.AsyncClient(timeout=90, follow_redirects=True) as client:
        async with client.stream("GET", url) as response:
            response.raise_for_status()
            size = int(response.headers.get("content-length", "0") or 0)
            if size > MAX_FILE_BYTES:
                raise ValueError("Файл больше разрешённого лимита.")
            data = bytearray()
            async for block in response.aiter_bytes():
                data.extend(block)
                if len(data) > MAX_FILE_BYTES:
                    raise ValueError("Файл больше разрешённого лимита.")
            mime = response.headers.get("content-type", "application/octet-stream").split(";")[0]
    return bytes(data), mime


def extract_text(data: bytes, filename: str, mime: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf" or mime == "application/pdf":
        pdf = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in pdf.pages).strip()
    if suffix == ".docx" or "wordprocessingml" in mime:
        document = Document(io.BytesIO(data))
        return "\n".join(p.text for p in document.paragraphs if p.text.strip()).strip()
    if suffix in {".txt", ".md", ".csv", ".json"} or mime.startswith("text/"):
        return data.decode("utf-8-sig", errors="replace").strip()
    raise ValueError("Поддерживаются PDF, DOCX, TXT, MD, CSV и JSON.")

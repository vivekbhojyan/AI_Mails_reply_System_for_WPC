import os
import re
import hashlib
import logging
from typing import List, Dict, Any, Tuple
import pymupdf as fitz
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.core.config import settings

logger = logging.getLogger(__name__)

class PDFProcessor:
    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )

    @staticmethod
    def calculate_checksum(file_path_or_bytes) -> str:
        md5 = hashlib.md5()
        if isinstance(file_path_or_bytes, str):
            with open(file_path_or_bytes, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    md5.update(chunk)
        else:
            md5.update(file_path_or_bytes)
        return md5.hexdigest()

    def clean_text(self, text: str) -> str:
        """Clean and normalize extracted PDF text."""
        if not text:
            return ""
        # Normalize whitespace and newlines
        text = re.sub(r'\r\n|\r', '\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def extract_from_file(
        self,
        file_path: str,
        document_name: str = None,
        drive_file_id: str = None
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Extracts text page-by-page from a PDF file using PyMuPDF and creates chunks.
        Returns: (chunks_list, metadata_dict)
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found: {file_path}")

        filename = os.path.basename(file_path)
        doc_name = document_name or os.path.splitext(filename)[0].replace("_", " ")
        checksum = self.calculate_checksum(file_path)
        file_size = os.path.getsize(file_path)

        chunks: List[Dict[str, Any]] = []
        total_pages = 0

        try:
            doc = fitz.open(file_path)
        except Exception as e:
            logger.error(f"Failed to open PDF {file_path}: {e}")
            raise ValueError(f"Corrupted or invalid PDF document: {e}")

        try:
            if doc.is_encrypted:
                raise ValueError("PDF document is password-protected and cannot be processed.")

            total_pages = doc.page_count
            if total_pages == 0:
                raise ValueError("PDF document contains no pages.")

            for page_num in range(total_pages):
                page = doc.load_page(page_num)
                raw_text = page.get_text("text")
                cleaned = self.clean_text(raw_text)
                
                # Check if page is empty or requires OCR note
                if not cleaned:
                    logger.warning(f"Page {page_num + 1} of {filename} has no extractable text.")
                    continue

                page_chunks = self.text_splitter.split_text(cleaned)
                
                for idx, chunk_text in enumerate(page_chunks):
                    chunk_id = f"{drive_file_id or filename}_p{page_num + 1}_c{idx}"
                    chunks.append({
                        "chunk_id": chunk_id,
                        "text": chunk_text,
                        "source": filename,
                        "page": page_num + 1,
                        "drive_file_id": drive_file_id or "",
                        "document_name": doc_name,
                        "metadata": {
                            "source": filename,
                            "page": page_num + 1,
                            "drive_file_id": drive_file_id or "",
                            "document_name": doc_name,
                            "chunk_index": idx,
                            "total_pages": total_pages
                        }
                    })

        finally:
            doc.close()

        if not chunks:
            raise ValueError("No extractable text found in PDF (may be scanned or empty).")

        summary = {
            "file_name": filename,
            "document_name": doc_name,
            "drive_file_id": drive_file_id,
            "total_pages": total_pages,
            "total_chunks": len(chunks),
            "file_size": file_size,
            "checksum": checksum
        }

        return chunks, summary

pdf_processor = PDFProcessor()

from typing import List, Dict, Any
import os
import html
import re
from pypdf import PdfReader
from docx import Document as DocxDocument
from bs4 import BeautifulSoup


class DocumentService:
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def extract_text(self, file_path: str) -> str:
        """Extract text from various file formats"""
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()

        if ext == '.pdf':
            return self._extract_from_pdf(file_path)
        elif ext == '.docx':
            return self._extract_from_docx(file_path)
        elif ext == '.txt':
            return self._extract_from_txt(file_path)
        else:
            raise ValueError(f"Unsupported file format: {ext}")

    def _extract_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF"""
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text

    def _extract_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX"""
        doc = DocxDocument(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text

    def _extract_from_txt(self, file_path: str) -> str:
        """Extract text from TXT, removing HTML tags if present"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if content contains HTML tags
        if re.search(r'<[^>]+>', content):
            # Parse HTML and extract text only
            soup = BeautifulSoup(content, 'html.parser')
            # Get text and decode HTML entities
            text = soup.get_text(separator='\n', strip=True)
            # Decode any remaining HTML entities
            text = html.unescape(text)
            # Clean up multiple newlines
            text = re.sub(r'\n{3,}', '\n\n', text)
            return text
        
        return content

    def chunk_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks"""
        if not text:
            return []

        chunks = []
        words = text.split()

        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk_words = words[i:i + self.chunk_size]
            chunk = " ".join(chunk_words)
            chunks.append(chunk)

            # Stop if we've reached the end
            if i + self.chunk_size >= len(words):
                break

        return chunks

    def process_document(
        self,
        file_path: str,
        document_id: int,
        filename: str
    ) -> Dict[str, Any]:
        """Process a document: extract text and create chunks"""
        text = self.extract_text(file_path)
        chunks = self.chunk_text(text)

        # Create metadata for each chunk
        chunk_data = []
        for i, chunk in enumerate(chunks):
            chunk_data.append({
                "text": chunk,
                "metadata": {
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_index": i,
                    "total_chunks": len(chunks)
                }
            })

        return {
            "text": text,
            "chunks": chunk_data,
            "chunk_count": len(chunks)
        }

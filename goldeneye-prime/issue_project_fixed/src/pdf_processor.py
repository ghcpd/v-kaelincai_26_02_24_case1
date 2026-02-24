"""
PDF Processor Module

This module handles PDF document processing including metadata extraction
and attachment extraction. 

WARNING: This implementation contains a deliberate path traversal vulnerability
for educational purposes.
"""

import os
import json
from typing import Dict, List, Any
from pathlib import Path


class PDFAttachment:
    """Represents a PDF embedded file attachment."""
    
    def __init__(self, filename: str, content: bytes, description: str = ""):
        self.filename = filename
        self.content = content
        self.description = description
    
    def __repr__(self):
        return f"PDFAttachment(filename='{self.filename}', size={len(self.content)})"


class PDFDocument:
    """
    Simplified PDF document representation.
    In real scenarios, this would parse actual PDF binary format.
    For this demo, we use a simple structure to focus on the vulnerability.
    """
    
    def __init__(self, metadata: Dict[str, Any], attachments: List[PDFAttachment]):
        self.metadata = metadata
        self.attachments = attachments
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PDFDocument':
        """Create PDFDocument from dictionary representation."""
        metadata = data.get('metadata', {})
        attachments = []
        
        for att_data in data.get('attachments', []):
            attachment = PDFAttachment(
                filename=att_data['filename'],
                content=att_data['content'].encode('utf-8'),
                description=att_data.get('description', '')
            )
            attachments.append(attachment)
        
        return cls(metadata, attachments)


class PDFProcessor:
    """
    PDF processing service that extracts metadata and attachments.

    ✅ FIXED: `extract_attachments` now validates and sanitizes filenames to
    prevent path traversal. Only paths anchored within `output_base_dir` are
    allowed. Absolute paths, drive letters, and `..` segments are rejected.
    """

    def __init__(self, output_base_dir: str = "output/attachments"):
        self.output_base_dir = output_base_dir
        os.makedirs(output_base_dir, exist_ok=True)

    @staticmethod
    def _sanitize_attachment_path(base_dir: Path, output_subdir: str, filename: str) -> Path:
        """
        Build a safe, normalized path for an attachment, ensuring it stays
        within the intended output directory.

        Rules:
        - `filename` must be relative and MUST NOT contain `..` segments.
        - Windows-style backslashes are normalized automatically.
        - Drive letters / UNC / absolute paths are rejected.
        - If input is dangerous, raise ValueError.
        """
        # Normalize base and subdir to absolute paths
        base_dir = Path(base_dir).resolve()
        # Join base with optional subdir (subdir may include safe nested dirs)
        target_root = (base_dir / output_subdir).resolve() if output_subdir else base_dir

        # Parse the provided filename safely
        candidate = Path(filename)

        # Reject absolute paths (including Windows drive letters/UNC)
        if candidate.is_absolute():
            raise ValueError(f"Attachment filename must be relative, got absolute path: {filename}")

        # Break into parts and reject any traversal attempts
        safe_parts = []
        for part in candidate.parts:
            if part in ("", "."):
                continue  # skip no-op segments
            if part == "..":
                raise ValueError(f"Path traversal detected in filename: {filename}")
            # On Windows, part might include colon if malicious (e.g., 'C:evil')
            if ":" in part:
                raise ValueError(f"Invalid path segment containing drive specifier: {part}")
            safe_parts.append(part)

        if not safe_parts:
            raise ValueError("Attachment filename cannot be empty after sanitization")

        safe_relative = Path(*safe_parts)
        resolved = (target_root / safe_relative).resolve()

        # Ensure the resolved path is inside the intended root
        try:
            resolved.relative_to(target_root)
        except ValueError as exc:
            raise ValueError(f"Resolved path escapes output directory: {resolved}") from exc

        return resolved

    def extract_metadata(self, pdf_doc: PDFDocument) -> Dict[str, Any]:
        """
        Extract metadata from PDF document.

        Args:
            pdf_doc: PDFDocument instance

        Returns:
            Dictionary containing metadata
        """
        return {
            'title': pdf_doc.metadata.get('title', 'Untitled'),
            'author': pdf_doc.metadata.get('author', 'Unknown'),
            'created_date': pdf_doc.metadata.get('created_date', ''),
            'page_count': pdf_doc.metadata.get('page_count', 0)
        }

    def extract_attachments(self, pdf_doc: PDFDocument, output_subdir: str = "") -> List[str]:
        """
        Extract embedded attachments from PDF document safely.

        Args:
            pdf_doc: PDFDocument instance
            output_subdir: Optional subdirectory within base output directory

        Returns:
            List of extracted file paths
        """
        extracted_files = []

        # Determine output directory root
        base_output_path = Path(self.output_base_dir).resolve()
        if output_subdir:
            output_dir = (base_output_path / output_subdir).resolve()
        else:
            output_dir = base_output_path

        os.makedirs(output_dir, exist_ok=True)

        for attachment in pdf_doc.attachments:
            try:
                safe_output_path = self._sanitize_attachment_path(base_output_path, output_subdir, attachment.filename)
            except ValueError:
                # Skip unsafe attachments rather than propagating, to ensure
                # processing continues safely without writing outside base.
                # In a real system, we would also log/alert.
                continue

            # Ensure parent directories exist inside output
            safe_output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(safe_output_path, 'wb') as f:
                f.write(attachment.content)

            extracted_files.append(str(safe_output_path))

        return extracted_files
    
    def process_document(self, pdf_doc: PDFDocument, doc_id: str) -> Dict[str, Any]:
        """
        Process a complete PDF document.
        
        Args:
            pdf_doc: PDFDocument instance
            doc_id: Unique document identifier
            
        Returns:
            Processing result summary
        """
        metadata = self.extract_metadata(pdf_doc)
        extracted_files = self.extract_attachments(pdf_doc, output_subdir=doc_id)
        
        return {
            'doc_id': doc_id,
            'metadata': metadata,
            'attachments_count': len(extracted_files),
            'extracted_files': extracted_files
        }


def load_pdf_from_file(filepath: str) -> PDFDocument:
    """
    Load a PDF document from a JSON file (simplified format).
    
    In a real system, this would parse actual PDF binary format.
    For demo purposes, we use JSON to represent PDF structure.
    
    Args:
        filepath: Path to JSON file representing PDF
        
    Returns:
        PDFDocument instance
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return PDFDocument.from_dict(data)

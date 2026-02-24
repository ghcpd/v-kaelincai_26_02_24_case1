"""
PDF Processor Module

This module handles PDF document processing including metadata extraction
and attachment extraction. 

This fixed implementation removes the deliberate path traversal vulnerability
that existed in the educational version.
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

    This fixed implementation prevents path traversal by sanitizing
    attachment filenames and ensuring extracted files stay within
    the configured output directory.
    """

    def __init__(self, output_base_dir: str = "output/attachments"):
        self.output_base_dir = output_base_dir
        os.makedirs(output_base_dir, exist_ok=True)

    def extract_metadata(self, pdf_doc: PDFDocument) -> Dict[str, Any]:
        """Extract metadata from PDF document."""
        return {
            'title': pdf_doc.metadata.get('title', 'Untitled'),
            'author': pdf_doc.metadata.get('author', 'Unknown'),
            'created_date': pdf_doc.metadata.get('created_date', ''),
            'page_count': pdf_doc.metadata.get('page_count', 0)
        }

    def _sanitize_attachment_name(self, filename: str) -> Path:
        """Return a safe, relative Path for an attachment filename.

        - Normalizes Windows/Posix separators.
        - Drops any absolute path, drive letter, or '..' traversal.
        - Falls back to basename if suspicious.
        """
        if not filename:
            return Path("attachment.bin")

        # Normalize separators and strip null bytes
        cleaned = str(filename).replace("\\", "/").replace("\x00", "")
        rel_path = Path(cleaned)

        # If absolute, contains drive letter, or has traversal, keep only basename.
        has_drive = bool(rel_path.drive) or (len(rel_path.parts) > 0 and ":" in rel_path.parts[0])
        has_traversal = any(part == ".." for part in rel_path.parts)

        if rel_path.is_absolute() or has_drive or has_traversal:
            rel_path = Path(rel_path.name)

        # Remove empty / current-dir segments.
        safe_parts = [p for p in rel_path.parts if p not in ("", ".", "/", "\\")]
        rel_path = Path(*safe_parts) if safe_parts else Path("attachment.bin")

        return rel_path

    def extract_attachments(self, pdf_doc: PDFDocument, output_subdir: str = "") -> List[str]:
        """Extract embedded attachments from PDF document safely."""
        extracted_files: List[str] = []

        # Determine output directory
        output_dir = os.path.join(self.output_base_dir, output_subdir) if output_subdir else self.output_base_dir
        base_dir = Path(output_dir).resolve()
        os.makedirs(base_dir, exist_ok=True)

        for attachment in pdf_doc.attachments:
            safe_rel = self._sanitize_attachment_name(attachment.filename)
            output_path = (base_dir / safe_rel).resolve()

            # Final safety check: if something still escaped, force basename.
            try:
                output_path.relative_to(base_dir)
            except ValueError:
                output_path = (base_dir / safe_rel.name).resolve()

            os.makedirs(output_path.parent, exist_ok=True)
            with open(output_path, 'wb') as f:
                f.write(attachment.content)

            extracted_files.append(str(output_path))

        return extracted_files

    def process_document(self, pdf_doc: PDFDocument, doc_id: str) -> Dict[str, Any]:
        """Process a complete PDF document."""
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

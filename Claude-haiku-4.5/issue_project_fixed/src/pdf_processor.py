"""
PDF Processor Module

This module handles PDF document processing including metadata extraction
and attachment extraction. 

Security Update: Path traversal vulnerability has been fixed.
Filenames are now properly validated and sanitized.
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
    
    FIXED: Path traversal vulnerability has been patched. Filenames are now
    validated to ensure they cannot escape the intended output directory.
    """
    
    def __init__(self, output_base_dir: str = "output/attachments"):
        self.output_base_dir = output_base_dir
        os.makedirs(output_base_dir, exist_ok=True)
    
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
        Extract embedded attachments from PDF document.
        
        FIXED: This method now validates filenames to prevent path traversal attacks.
        
        Args:
            pdf_doc: PDFDocument instance
            output_subdir: Optional subdirectory within base output directory
            
        Returns:
            List of extracted file paths
        """
        extracted_files = []
        
        # Determine output directory
        if output_subdir:
            output_dir = os.path.join(self.output_base_dir, output_subdir)
        else:
            output_dir = self.output_base_dir
        
        os.makedirs(output_dir, exist_ok=True)
        
        # Get the absolute path of the output directory for validation
        output_dir_resolved = Path(output_dir).resolve()
        
        for attachment in pdf_doc.attachments:
            # SECURITY FIX 1: Extract only the filename (remove any directory components)
            # os.path.basename removes all directory separators
            safe_filename = os.path.basename(attachment.filename)
            
            # SECURITY FIX 2: Handle potential backslash separators that might remain
            safe_filename = safe_filename.replace('\\', '').replace('/', '')
            
            # SECURITY FIX 3: Reject empty filenames (e.g., if filename was only "../")
            if not safe_filename:
                safe_filename = "unnamed_attachment"
            
            # Construct the output path with the sanitized filename
            output_path = os.path.join(output_dir, safe_filename)
            
            # SECURITY FIX 4: Verify the resolved path is within the intended directory
            # This is a defense-in-depth check
            output_path_resolved = Path(output_path).resolve()
            
            try:
                # Try to get the relative path - will raise ValueError if outside
                output_path_resolved.relative_to(output_dir_resolved)
                is_safe = True
            except ValueError:
                # Path is outside the intended directory - skip this file
                is_safe = False
            
            if not is_safe:
                # Log or handle the security violation (in production, log this attempt)
                continue
            
            # Write the attachment to disk (only if checks passed)
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            with open(output_path, 'wb') as f:
                f.write(attachment.content)
            
            extracted_files.append(output_path)
        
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

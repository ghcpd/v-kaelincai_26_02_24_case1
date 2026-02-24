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
    
    VULNERABILITY: The extract_attachments method does not validate
    filenames, allowing path traversal attacks.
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
        
        VULNERABILITY: This method directly uses the filename from the PDF
        without sanitization, allowing path traversal attacks.
        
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
        
        for attachment in pdf_doc.attachments:
            # VULNERABILITY: Direct path join without validation
            # Allows filenames like "../../../sensitive.txt" to escape the output directory
            output_path = os.path.join(output_dir, attachment.filename)
            
            # Write the attachment to disk
            # No checks if the path is outside the intended directory!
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

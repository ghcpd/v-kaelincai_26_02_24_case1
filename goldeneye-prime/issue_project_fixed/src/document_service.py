"""
Document Service Module

High-level service layer for document management operations.
"""

import os
import uuid
from typing import Dict, Any
from pathlib import Path

from .pdf_processor import PDFProcessor, PDFDocument, load_pdf_from_file


class DocumentService:
    """
    High-level document management service.
    Provides business logic layer on top of PDF processor.
    """
    
    def __init__(self, upload_dir: str = "data/uploads", 
                 output_dir: str = "output/attachments"):
        self.upload_dir = upload_dir
        self.output_dir = output_dir
        self.processor = PDFProcessor(output_base_dir=output_dir)
        
        # Ensure directories exist
        os.makedirs(upload_dir, exist_ok=True)
        os.makedirs(output_dir, exist_ok=True)
    
    def upload_and_process(self, pdf_data: Dict[str, Any], 
                          filename: str = None) -> Dict[str, Any]:
        """
        Upload a PDF document and process it.
        
        Args:
            pdf_data: Dictionary representation of PDF
            filename: Optional filename for the upload
            
        Returns:
            Processing result
        """
        # Generate unique document ID
        doc_id = str(uuid.uuid4())
        
        # Create PDF document object
        pdf_doc = PDFDocument.from_dict(pdf_data)
        
        # Process the document (vulnerable to path traversal!)
        result = self.processor.process_document(pdf_doc, doc_id)
        
        result['original_filename'] = filename
        return result
    
    def process_uploaded_file(self, filepath: str) -> Dict[str, Any]:
        """
        Process an already uploaded PDF file.
        
        Args:
            filepath: Path to the uploaded PDF JSON file
            
        Returns:
            Processing result
        """
        doc_id = str(uuid.uuid4())
        pdf_doc = load_pdf_from_file(filepath)
        
        return self.processor.process_document(pdf_doc, doc_id)
    
    def get_attachment_path(self, doc_id: str, attachment_name: str) -> str:
        """
        Get the expected path for an attachment.

        Args:
            doc_id: Document identifier
            attachment_name: Name of the attachment

        Returns:
            Full path to attachment (always within `self.output_dir`)
        """
        # Reuse the PDFProcessor sanitization to ensure consistency
        safe_path = self.processor._sanitize_attachment_path(
            base_dir=self.output_dir,
            output_subdir=doc_id,
            filename=attachment_name,
        )
        return str(safe_path)

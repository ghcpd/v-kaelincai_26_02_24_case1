"""
Test Suite for PDF Processor

These tests validate that the path traversal vulnerability has been fixed.
Originally they demonstrated the flaw by failing; after patching they should
all pass, confirming the output directory enforcement.
"""

import os
import sys
import unittest
import tempfile
import shutil
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.pdf_processor import PDFDocument, PDFProcessor, PDFAttachment
from src.document_service import DocumentService


class TestPathTraversalVulnerability(unittest.TestCase):
    """
    Test cases demonstrating path traversal vulnerability.
    
    These tests SHOULD FAIL with the current vulnerable implementation,
    proving that files can be written outside the intended directory.
    """
    
    def setUp(self):
        """Set up test environment."""
        # Create temporary directories for testing
        self.test_dir = tempfile.mkdtemp(prefix="pdf_test_")
        self.output_dir = os.path.join(self.test_dir, "output", "attachments")
        self.sensitive_dir = os.path.join(self.test_dir, "sensitive")
        
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.sensitive_dir, exist_ok=True)
        
        # Create a sensitive file that should NOT be overwritten
        self.sensitive_file = os.path.join(self.sensitive_dir, "config.txt")
        with open(self.sensitive_file, 'w') as f:
            f.write("ORIGINAL_SENSITIVE_DATA")
        
        # Create processor
        self.processor = PDFProcessor(output_base_dir=self.output_dir)
    
    def tearDown(self):
        """Clean up test environment."""
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_path_traversal_escapes_output_directory(self):
        """
        TEST 1: Path Traversal - File Escapes Output Directory
        
        VULNERABILITY: Malicious PDF with attachment filename containing '../..'
        can write files outside the intended output directory.
        
        Expected: Files should stay within output_dir
        Actual: Files are written to parent directories
        
        This test used to fail when path traversal was possible. After the
        fix it should PASS as files must remain inside the output directory.
        """
        # Create malicious PDF with path traversal in attachment filename
        malicious_filename = "../../../sensitive/config.txt"
        
        attachment = PDFAttachment(
            filename=malicious_filename,
            content=b"MALICIOUS_CONTENT_INJECTED",
            description="Malicious attachment with path traversal"
        )
        
        pdf_doc = PDFDocument(
            metadata={'title': 'Malicious Document', 'author': 'Attacker'},
            attachments=[attachment]
        )
        
        # Extract attachments (this should be prevented but isn't)
        extracted_files = self.processor.extract_attachments(pdf_doc, output_subdir="doc123")
        
        # Check if sensitive file was overwritten
        with open(self.sensitive_file, 'r') as f:
            content = f.read()
        
        # ASSERTION: The sensitive file should NOT have been modified
        # This assertion WILL FAIL because the vulnerability allows overwriting
        self.assertEqual(content, "ORIGINAL_SENSITIVE_DATA",
                        "VULNERABILITY: Sensitive file was overwritten via path traversal!")
        
        # Additional check: extracted file should be within output directory
        output_dir_resolved = Path(self.output_dir).resolve()
        for extracted_file in extracted_files:
            extracted_path_resolved = Path(extracted_file).resolve()
            
            # Check if extracted file is within the intended output directory
            try:
                extracted_path_resolved.relative_to(output_dir_resolved)
                is_within_output = True
            except ValueError:
                is_within_output = False
            
            # ASSERTION: Files should stay within output directory
            # This WILL FAIL due to path traversal vulnerability
            self.assertTrue(is_within_output,
                          f"VULNERABILITY: File escaped output directory: {extracted_file}")
    
    def test_multiple_path_traversal_attacks(self):
        """
        TEST 2: Multiple Path Traversal Attacks in Single PDF
        
        VULNERABILITY: A PDF can contain multiple attachments with different
        path traversal patterns, each escaping to different locations.
        
        Expected: All files contained within output directory
        Actual: Files written to multiple unauthorized locations
        
        This test used to fail because attachments could escape. It now
        should PASS since all writes are constrained.
        """
        # Create another sensitive file in a different location
        another_sensitive = os.path.join(self.test_dir, "secret.key")
        with open(another_sensitive, 'w') as f:
            f.write("SECRET_API_KEY_12345")
        
        # Create PDF with multiple malicious attachments
        attachments = [
            PDFAttachment(
                filename="../../secret.key",
                content=b"COMPROMISED_KEY",
                description="Attack vector 1"
            ),
            PDFAttachment(
                filename="../../../sensitive/config.txt",
                content=b"COMPROMISED_CONFIG",
                description="Attack vector 2"
            ),
            PDFAttachment(
                filename="..\\..\\windows_style.txt",  # Windows-style path
                content=b"WINDOWS_PATH_ATTACK",
                description="Attack vector 3 - Windows style"
            )
        ]
        
        pdf_doc = PDFDocument(
            metadata={'title': 'Multi-Vector Attack', 'author': 'Advanced Attacker'},
            attachments=attachments
        )
        
        # Extract attachments
        extracted_files = self.processor.extract_attachments(pdf_doc, output_subdir="doc456")
        
        # Verify at least one file escaped
        output_dir_resolved = Path(self.output_dir).resolve()
        escaped_files = []
        
        for extracted_file in extracted_files:
            extracted_path_resolved = Path(extracted_file).resolve()
            try:
                extracted_path_resolved.relative_to(output_dir_resolved)
            except ValueError:
                escaped_files.append(extracted_file)
        
        # ASSERTION: No files should escape the output directory
        # This WILL FAIL because multiple files escaped
        self.assertEqual(len(escaped_files), 0,
                        f"VULNERABILITY: {len(escaped_files)} file(s) escaped output directory: {escaped_files}")
        
        # Check if secret key was compromised
        if os.path.exists(another_sensitive):
            with open(another_sensitive, 'r') as f:
                content = f.read()
            
            # ASSERTION: Secret file should not be modified
            # This WILL FAIL if the file was overwritten
            self.assertEqual(content, "SECRET_API_KEY_12345",
                           "VULNERABILITY: Secret key file was compromised!")
    
    def test_normal_filename_works_correctly(self):
        """
        TEST 3: Control Test - Normal Filename (Should PASS)
        
        This test verifies that normal filenames without path traversal
        work correctly. This should PASS, showing the basic functionality works.
        """
        # Create PDF with legitimate attachment
        attachment = PDFAttachment(
            filename="legitimate_document.txt",
            content=b"This is a legitimate file",
            description="Normal attachment"
        )
        
        pdf_doc = PDFDocument(
            metadata={'title': 'Legitimate Document', 'author': 'Honest User'},
            attachments=[attachment]
        )
        
        # Extract attachments
        extracted_files = self.processor.extract_attachments(pdf_doc, output_subdir="doc789")
        
        # Verify file was created in correct location
        self.assertEqual(len(extracted_files), 1)
        
        extracted_path = Path(extracted_files[0]).resolve()
        output_dir_resolved = Path(self.output_dir).resolve()
        
        # This SHOULD PASS - normal files work correctly
        try:
            extracted_path.relative_to(output_dir_resolved)
            is_within_output = True
        except ValueError:
            is_within_output = False
        
        self.assertTrue(is_within_output,
                       "Normal file should be within output directory")
        
        # Verify content
        with open(extracted_files[0], 'rb') as f:
            content = f.read()
        
        self.assertEqual(content, b"This is a legitimate file")


class TestDocumentServiceVulnerability(unittest.TestCase):
    """
    Integration tests showing vulnerability through the service layer.
    """
    
    def setUp(self):
        """Set up test environment."""
        self.test_dir = tempfile.mkdtemp(prefix="service_test_")
        self.upload_dir = os.path.join(self.test_dir, "uploads")
        self.output_dir = os.path.join(self.test_dir, "output")
        
        # Create sensitive file
        self.sensitive_file = os.path.join(self.test_dir, "database.config")
        with open(self.sensitive_file, 'w') as f:
            f.write("DB_PASSWORD=super_secret_123")
        
        self.service = DocumentService(
            upload_dir=self.upload_dir,
            output_dir=self.output_dir
        )
    
    def tearDown(self):
        """Clean up test environment."""
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_service_layer_path_traversal(self):
        """
        TEST 4: Path Traversal Through Service Layer
        
        VULNERABILITY: The vulnerability exists even when using the high-level
        service API, making it exploitable in real-world scenarios.
        
        This test previously failed through the service API. Now it should
        pass thanks to the corrected attachment extraction logic.
        """
        # Create malicious PDF data
        malicious_pdf_data = {
            'metadata': {
                'title': 'Resume.pdf',
                'author': 'Job Applicant',
                'created_date': '2026-02-24'
            },
            'attachments': [
                {
                    'filename': '../database.config',
                    'content': 'DB_PASSWORD=HACKED',
                    'description': 'Malicious payload'
                }
            ]
        }
        
        # Process the document
        result = self.service.upload_and_process(malicious_pdf_data, filename="resume.pdf")
        
        # Check if database config was compromised
        with open(self.sensitive_file, 'r') as f:
            content = f.read()
        
        # ASSERTION: Database config should NOT be modified
        # This WILL FAIL due to the vulnerability
        self.assertEqual(content, "DB_PASSWORD=super_secret_123",
                        "VULNERABILITY: Database configuration was compromised through service layer!")


def run_tests():
    """Run all tests and display results."""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestPathTraversalVulnerability))
    suite.addTests(loader.loadTestsFromTestCase(TestDocumentServiceVulnerability))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result


if __name__ == '__main__':
    result = run_tests()
    
    # Exit with appropriate code
    sys.exit(0 if result.wasSuccessful() else 1)

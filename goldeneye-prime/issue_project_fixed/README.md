# PDF Document Management System - Security Vulnerability Demo (✅ Patched in `issue_project_fixed`)

## Overview

This repo now contains a **patched** implementation that previously demonstrated a **path traversal vulnerability** in PDF attachment extraction functionality. The project still simulates a document management system that processes PDF files and extracts embedded attachments—but with proper path validation.

> ℹ️ **NOTE**: The original vulnerable project lives under `issue_project/`. This fixed version is in `issue_project_fixed/`.

## Vulnerability Category

**Security → Dependency Security → Third-party Library Vulnerabilities**

This project demonstrates how vulnerabilities in PDF processing libraries (or improper usage of them) can lead to path traversal attacks, allowing attackers to write files outside intended directories.

## Scenario

An enterprise document management system allows users to upload PDF documents for processing. The system:
- Extracts PDF metadata (title, author, date)
- Extracts embedded file attachments from PDFs
- Stores attachments in a designated output directory

### The Vulnerability

The `PDFProcessor.extract_attachments()` method does **NOT validate** attachment filenames, allowing path traversal sequences like `../../../sensitive.txt` to escape the intended output directory.

**Attack Vector**: An attacker uploads a malicious PDF containing attachments with filenames like:
- `../../../etc/passwd` (Unix/Linux)
- `..\..\..\..\windows\system32\config\secret.txt` (Windows)
- `../../database.config`

**Impact**: Files can be written to arbitrary locations on the server, potentially:
- Overwriting configuration files
- Injecting malicious code
- Accessing/modifying sensitive data

## Project Structure

```
issue_project/
├── src/
│   ├── __init__.py
│   ├── pdf_processor.py      # Core PDF processing (CONTAINS VULNERABILITY)
│   └── document_service.py   # Service layer
├── tests/
│   ├── __init__.py
│   └── test_pdf_processor.py # Test cases (4 tests, 3 EXPECTED TO FAIL)
├── data/
│   └── .gitkeep
├── output/
│   └── attachments/
│       └── .gitkeep
├── requirements.txt          # Dependencies (minimal - uses stdlib only)
├── README.md                 # This file
├── KNOWN_ISSUE.md           # Detailed issue analysis and fix suggestions
└── run_tests.ps1            # PowerShell script to run tests
```

## Requirements

- **Python 3.8+**
- **Windows 11** (or any OS with Python 3.8+)
- **No external dependencies** - uses Python standard library only

## Quick Start

### 1. Install Dependencies

Since this project uses only Python standard library, no package installation is needed. However, you can run:

```powershell
# Optional - verify Python is installed
python --version
```

### 2. Run Tests

**Option A: Using PowerShell script (Recommended)**

```powershell
.\run_tests.ps1
```

**Option B: Direct Python execution**

```powershell
python -m pytest tests/ -v
# OR using unittest
python -m unittest discover tests -v
# OR run test file directly
python tests\test_pdf_processor.py
```

### 3. Expected Results (Patched)

**Expected Test Results:**
- ✅ TEST 1: `test_path_traversal_escapes_output_directory` - **PASS** (path traversal blocked)
- ✅ TEST 2: `test_multiple_path_traversal_attacks` - **PASS** (multiple attack patterns blocked)
- ✅ TEST 3: `test_normal_filename_works_correctly` - **PASS** (control test still passes)
- ✅ TEST 4: `test_service_layer_path_traversal` - **PASS** (service layer now safe)

**Summary**: 4 passed, 0 failed (fix verified)

## Understanding the Tests

### Test 1: Basic Path Traversal
Creates a PDF with attachment filename `../../../sensitive/config.txt` and verifies that:
- The file escapes the intended output directory
- A sensitive file outside the output directory is overwritten

### Test 2: Multiple Attack Vectors
Creates a PDF with multiple malicious attachments using different path traversal patterns:
- Unix-style: `../../secret.key`
- Nested: `../../../sensitive/config.txt`
- Windows-style: `..\\..\\windows_style.txt`

### Test 3: Control Test (Should Pass)
Verifies that legitimate filenames without path traversal work correctly.

### Test 4: Service Layer Exploit
Demonstrates the vulnerability is exploitable through the high-level `DocumentService` API, simulating a real-world attack scenario.

## Problem Details

### Problem Type
**Path Traversal / Directory Traversal Vulnerability (CWE-22)**

### Trigger Conditions
1. User uploads a PDF containing embedded attachments
2. Attachment filename contains path traversal sequences (`../`, `..\\`)
3. System calls `PDFProcessor.extract_attachments()` to extract files
4. Files are written to locations outside the intended directory

### Expected vs Actual Behavior

| Expected | Actual |
|----------|--------|
| Attachments extracted to `output/attachments/{doc_id}/` | Attachments written to any filesystem location |
| Filename validation prevents `../` sequences | No validation - path traversal sequences processed as-is |
| Sensitive files remain protected | Sensitive files can be overwritten |

## Code Location of Vulnerability

**File**: [src/pdf_processor.py](src/pdf_processor.py#L67-L95)

**Method**: `PDFProcessor.extract_attachments()`

**Vulnerable Code** (lines 78-82):
```python
# VULNERABILITY: Direct path join without validation
output_path = os.path.join(output_dir, attachment.filename)

# No checks if the path is outside the intended directory!
os.makedirs(os.path.dirname(output_path), exist_ok=True)
with open(output_path, 'wb') as f:
    f.write(attachment.content)
```

## Real-World Implications

This type of vulnerability has been found in real PDF processing libraries:
- **CVE-2022-24859**: PyPDF2 path traversal vulnerability
- **CVE-2021-23214**: pdf-parse XXE injection
- **CVE-2020-28710**: Apache PDFBox path traversal

## Security Best Practices (Not Implemented Here)

To fix this vulnerability, implement:
1. **Filename sanitization** - strip path separators and `..` sequences
2. **Path validation** - ensure resolved path is within output directory
3. **Whitelist validation** - only allow safe characters in filenames
4. **Sandboxing** - process PDFs in isolated environments
5. **Regular dependency updates** - keep PDF libraries patched

See [KNOWN_ISSUE.md](KNOWN_ISSUE.md) for detailed fix suggestions.

## Learning Objectives

After studying this project, you should understand:
1. How path traversal attacks work
2. Why input validation is critical for file operations
3. How to write security tests that prove vulnerabilities
4. The importance of dependency security auditing
5. Common pitfalls in file handling code

## Additional Resources

- [OWASP Path Traversal](https://owasp.org/www-community/attacks/Path_Traversal)
- [CWE-22: Improper Limitation of a Pathname](https://cwe.mitre.org/data/definitions/22.html)
- [Python Secure Coding Guidelines](https://wiki.python.org/moin/SecureCoding)

## License

This is an educational demonstration project. Use at your own risk.

## Contributing

This is a demonstration project. Intentionally **do not** submit fixes for the vulnerability - it's meant to be broken for educational purposes.

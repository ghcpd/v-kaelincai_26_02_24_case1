# Known Issue: Path Traversal Vulnerability in PDF Attachment Extraction

## Issue Summary

**Severity**: � **RESOLVED** (was 🔴 Critical)  \
**Category**: Security - Path Traversal (CWE-22)  \
**Component**: `src/pdf_processor.py` - `PDFProcessor.extract_attachments()`  \
**Status**: ✅ **FIXED** (see `issue_project_fixed`)

## Patch Summary (Fixed in `issue_project_fixed`)

**Approach implemented**:
- Introduced `PDFProcessor._sanitize_attachment_path(...)` using `pathlib.Path.resolve()` and `relative_to` checks to guarantee writes remain inside `output_base_dir`.
- Reject absolute paths, drive-letter segments, and any `..` traversal attempts; normalize Windows and POSIX separators.
- Gracefully skip unsafe attachments (log-worthy) without halting processing.
- `DocumentService.get_attachment_path` now reuses the same sanitization logic for consistency.

**Key snippet** (see `src/pdf_processor.py`):
```python
safe_output_path = self._sanitize_attachment_path(base_output_path, output_subdir, attachment.filename)
safe_output_path.parent.mkdir(parents=True, exist_ok=True)
with open(safe_output_path, 'wb') as f:
    f.write(attachment.content)
```

## Problem Description

The PDF attachment extraction functionality does not validate or sanitize filenames before writing files to disk. This allows attackers to include path traversal sequences (e.g., `../`, `..\\`) in attachment filenames, enabling them to write files to arbitrary locations on the filesystem.

### Vulnerable Code Location

**File**: `src/pdf_processor.py`  
**Method**: `PDFProcessor.extract_attachments()`  
**Lines**: 78-87

```python
for attachment in pdf_doc.attachments:
    # VULNERABILITY: Direct path join without validation
    output_path = os.path.join(output_dir, attachment.filename)
    
    # No checks if the path is outside the intended directory!
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    with open(output_path, 'wb') as f:
        f.write(attachment.content)
```

## Attack Vectors

### Vector 1: Overwrite Configuration Files
```python
# Attacker creates PDF with attachment:
filename = "../../../config/database.yml"
content = "malicious_config_here"
```
**Impact**: Application configuration compromised, leading to privilege escalation or data breach.

### Vector 2: Arbitrary File Read (Indirect)
```python
# Attacker overwrites application logs or error files
filename = "../../logs/error.log"
content = "inject error messages to leak info"
```
**Impact**: Information disclosure through error messages.

### Vector 3: Code Injection
```python
# Attacker overwrites Python module files
filename = "../../../src/pdf_processor.py"
content = "malicious_python_code"
```
**Impact**: Remote code execution when module is reloaded.

### Vector 4: Denial of Service
```python
# Attacker fills disk by writing to system directories
filename = "../../../../../tmp/huge_file.bin"
content = "A" * 1000000000  # 1GB of data
```
**Impact**: Disk space exhaustion, service unavailable.

## Root Cause Analysis

### Technical Root Cause
The code uses `os.path.join()` which does NOT prevent path traversal:

```python
>>> import os
>>> output_dir = "output/attachments"
>>> malicious_filename = "../../../etc/passwd"
>>> os.path.join(output_dir, malicious_filename)
'output/attachments/../../../etc/passwd'  # Not prevented!

>>> import os.path
>>> os.path.normpath(os.path.join(output_dir, malicious_filename))
'etc/passwd'  # Escapes output_dir!
```

### Why Standard Library Functions Don't Help
- `os.path.join()` - concatenates paths but doesn't validate
- `os.path.normpath()` - normalizes but doesn't restrict to directory
- `os.makedirs()` - creates any directory without validation
- `open()` - opens any file path without restriction

### Design Flaw
The code **trusts user input** (PDF attachment filename) without validation. This violates the security principle of "never trust user input."

## Impact Assessment

### Confidentiality Impact: HIGH
- Attackers can read sensitive files via overwriting readable locations
- Configuration files with credentials can be compromised

### Integrity Impact: CRITICAL
- Attackers can modify or overwrite any file the application can write to
- Code injection possible by overwriting Python modules
- Configuration tampering leads to system compromise

### Availability Impact: HIGH
- Service can be disrupted by overwriting critical files
- Disk space can be exhausted
- Application crashes possible via corrupted files

### CVSS Score (Estimated)
**CVSS v3.1**: 9.8 (Critical)
- Attack Vector: Network
- Attack Complexity: Low
- Privileges Required: None
- User Interaction: None
- Scope: Changed
- Confidentiality Impact: High
- Integrity Impact: High
- Availability Impact: High

## Proof of Concept

See `tests/test_pdf_processor.py` for working exploits:

```python
# PoC: Overwrite sensitive file
malicious_pdf = {
    'metadata': {'title': 'Resume.pdf'},
    'attachments': [{
        'filename': '../../../sensitive/database.config',
        'content': 'DB_PASSWORD=HACKED'
    }]
}

# Process PDF - vulnerability exploited!
service.upload_and_process(malicious_pdf)
# Result: database.config is now compromised
```

## Fix Strategies

### Strategy 1: Filename Sanitization (Minimal Fix)

**Approach**: Strip dangerous characters from filenames.

```python
import os

def sanitize_filename(filename: str) -> str:
    """Remove path traversal sequences from filename."""
    # Get basename only (removes all path components)
    safe_name = os.path.basename(filename)
    
    # Additional cleanup
    safe_name = safe_name.replace('..', '')
    safe_name = safe_name.replace('/', '')
    safe_name = safe_name.replace('\\', '')
    
    # Ensure not empty
    if not safe_name:
        safe_name = 'unnamed_attachment'
    
    return safe_name

# Usage in extract_attachments:
safe_filename = sanitize_filename(attachment.filename)
output_path = os.path.join(output_dir, safe_filename)
```

**Pros**: Simple, easy to implement  
**Cons**: May still have edge cases, loses original directory structure

### Strategy 2: Path Validation (Recommended)

**Approach**: Validate that resolved path stays within output directory.

```python
from pathlib import Path

def extract_attachments_safe(self, pdf_doc, output_subdir=""):
    """Safely extract attachments with path validation."""
    extracted_files = []
    
    if output_subdir:
        output_dir = os.path.join(self.output_base_dir, output_subdir)
    else:
        output_dir = self.output_base_dir
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Resolve output directory to absolute path
    output_dir_resolved = Path(output_dir).resolve()
    
    for attachment in pdf_doc.attachments:
        # Sanitize filename first
        safe_filename = os.path.basename(attachment.filename)
        
        # Build output path
        output_path = output_dir_resolved / safe_filename
        output_path_resolved = output_path.resolve()
        
        # CRITICAL: Validate path is within output directory
        try:
            output_path_resolved.relative_to(output_dir_resolved)
        except ValueError:
            # Path is outside output directory - REJECT!
            raise ValueError(
                f"Invalid attachment filename: {attachment.filename}. "
                f"Path traversal detected."
            )
        
        # Safe to write now
        with open(output_path_resolved, 'wb') as f:
            f.write(attachment.content)
        
        extracted_files.append(str(output_path_resolved))
    
    return extracted_files
```

**Pros**: Secure, prevents all path traversal attacks  
**Cons**: Slightly more complex, requires Python 3.4+ (Path.resolve())

### Strategy 3: Whitelist Validation (Most Secure)

**Approach**: Only allow specific safe characters in filenames.

```python
import re

def validate_filename(filename: str) -> str:
    """Validate filename against whitelist pattern."""
    # Only allow alphanumeric, dash, underscore, period
    safe_pattern = r'^[a-zA-Z0-9_\-\.]+$'
    
    clean_name = os.path.basename(filename)
    
    if not re.match(safe_pattern, clean_name):
        raise ValueError(f"Invalid filename: {filename}")
    
    # Additional length check
    if len(clean_name) > 255:
        raise ValueError("Filename too long")
    
    # Prevent hidden files (starting with .)
    if clean_name.startswith('.'):
        raise ValueError("Hidden files not allowed")
    
    return clean_name
```

**Pros**: Most secure, rejects any suspicious filename  
**Cons**: May reject legitimate filenames with special characters

### Strategy 4: Sandboxing (Defense in Depth)

**Approach**: Process PDFs in isolated environment with restricted filesystem access.

```python
# Use Docker container or chroot jail
# Limit filesystem access using OS-level controls
# Run process with minimal privileges

# Example: Use tempfile for isolation
import tempfile

def process_in_sandbox(pdf_doc):
    with tempfile.TemporaryDirectory() as sandbox_dir:
        # Process PDF in isolated directory
        processor = PDFProcessor(output_base_dir=sandbox_dir)
        result = processor.extract_attachments(pdf_doc)
        
        # Copy validated files to final destination
        for extracted_file in result:
            # Validate before copying out of sandbox
            validate_and_copy(extracted_file, final_destination)
```

**Pros**: Additional security layer, limits blast radius  
**Cons**: Complex, requires infrastructure changes

## Recommended Fix (Complete Solution)

**Combine multiple strategies for defense in depth:**

1. **Input Validation**: Whitelist safe characters
2. **Path Validation**: Ensure resolved path stays in output directory
3. **Least Privilege**: Run process with minimal filesystem permissions
4. **Logging**: Log all attachment extraction attempts for auditing
5. **Rate Limiting**: Limit number of attachments per PDF

### Complete Fixed Implementation

```python
import os
import re
import logging
from pathlib import Path
from typing import List

logger = logging.getLogger(__name__)

class SecurePDFProcessor:
    """Secure PDF processor with path traversal protection."""
    
    MAX_FILENAME_LENGTH = 255
    MAX_ATTACHMENTS_PER_PDF = 50
    SAFE_FILENAME_PATTERN = r'^[a-zA-Z0-9_\-\.]+$'
    
    def sanitize_filename(self, filename: str) -> str:
        """
        Sanitize and validate attachment filename.
        
        Raises:
            ValueError: If filename is invalid or suspicious
        """
        # Step 1: Get basename only
        clean_name = os.path.basename(filename)
        
        # Step 2: Check length
        if len(clean_name) > self.MAX_FILENAME_LENGTH:
            raise ValueError(f"Filename too long: {len(clean_name)} chars")
        
        # Step 3: Whitelist validation
        if not re.match(self.SAFE_FILENAME_PATTERN, clean_name):
            raise ValueError(f"Invalid characters in filename: {filename}")
        
        # Step 4: Additional checks
        if clean_name.startswith('.'):
            raise ValueError("Hidden files not allowed")
        
        if clean_name.lower() in ['con', 'prn', 'aux', 'nul']:  # Windows reserved
            raise ValueError("Reserved filename not allowed")
        
        return clean_name
    
    def extract_attachments(self, pdf_doc, output_subdir="") -> List[str]:
        """
        Securely extract PDF attachments with validation.
        """
        # Step 1: Validate attachment count
        if len(pdf_doc.attachments) > self.MAX_ATTACHMENTS_PER_PDF:
            raise ValueError(f"Too many attachments: {len(pdf_doc.attachments)}")
        
        extracted_files = []
        
        # Step 2: Prepare output directory
        if output_subdir:
            output_dir = os.path.join(self.output_base_dir, output_subdir)
        else:
            output_dir = self.output_base_dir
        
        os.makedirs(output_dir, exist_ok=True)
        output_dir_resolved = Path(output_dir).resolve()
        
        # Step 3: Process each attachment
        for attachment in pdf_doc.attachments:
            try:
                # Sanitize filename
                safe_filename = self.sanitize_filename(attachment.filename)
                
                # Build and validate path
                output_path = output_dir_resolved / safe_filename
                output_path_resolved = output_path.resolve()
                
                # Critical: Verify path is within output directory
                output_path_resolved.relative_to(output_dir_resolved)
                
                # Check if file already exists (prevent overwrites)
                if output_path_resolved.exists():
                    logger.warning(f"File already exists: {output_path_resolved}")
                    # Option: add counter suffix or skip
                    continue
                
                # Safe to write
                with open(output_path_resolved, 'wb') as f:
                    f.write(attachment.content)
                
                extracted_files.append(str(output_path_resolved))
                logger.info(f"Extracted attachment: {safe_filename}")
                
            except ValueError as e:
                # Log security event
                logger.error(f"Security violation detected: {e}")
                # Don't extract this file, continue with others
                continue
        
        return extracted_files
```

## Verification Steps

After implementing the fix, verify with:

1. **Run existing tests** - All 4 tests should now FAIL in the opposite way:
   - Tests expecting path traversal should fail because it's now prevented
   - Need to update tests to verify security controls work

2. **Add new security tests**:
```python
def test_path_traversal_prevented(self):
    """Verify path traversal is now blocked."""
    malicious_pdf = create_malicious_pdf()
    
    with self.assertRaises(ValueError):
        processor.extract_attachments(malicious_pdf)
```

3. **Manual testing**:
   - Try various path traversal patterns
   - Test edge cases (Windows vs Unix paths)
   - Verify legitimate files still work

4. **Security scanning**:
   - Run `bandit` static analysis
   - Use `safety` to check dependencies
   - Perform penetration testing

## Prevention for Future Development

### Code Review Checklist
- [ ] All file operations validate paths before writing
- [ ] User input is never directly used in file paths
- [ ] Path validation uses `Path.resolve()` and `relative_to()`
- [ ] Whitelist validation for filenames
- [ ] Logging for security events

### Development Guidelines
1. **Never trust user input** - Always validate and sanitize
2. **Use Path objects** - Safer than string manipulation
3. **Validate after construction** - Check final resolved path
4. **Fail securely** - Reject suspicious input, don't try to fix it
5. **Log security events** - Track attempted attacks

### Testing Requirements
- Every file operation must have security tests
- Test both positive (valid) and negative (malicious) cases
- Include path traversal tests in CI/CD pipeline

## References

- [CWE-22: Improper Limitation of a Pathname to a Restricted Directory](https://cwe.mitre.org/data/definitions/22.html)
- [OWASP Path Traversal](https://owasp.org/www-community/attacks/Path_Traversal)
- [CVE-2022-24859: PyPDF2 Path Traversal](https://nvd.nist.gov/vuln/detail/CVE-2022-24859)
- [Python Security Best Practices](https://python.readthedocs.io/en/stable/library/security_warnings.html)

## Timeline

- **2026-02-24**: Vulnerability identified and documented
- **Status**: Unfixed (intentional for educational demonstration)
- **Fix ETA**: N/A (demonstration project)

---

**Remember**: This is an educational project. In a real system, this would be a P0 critical security issue requiring immediate patching.

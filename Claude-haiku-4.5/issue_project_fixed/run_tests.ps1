# PDF Document Management System - Test Runner
# PowerShell script to run vulnerability demonstration tests

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "PDF Path Traversal Vulnerability Demo" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python installation
Write-Host "[1/4] Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "  ✓ Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "  ✗ Error: Python not found. Please install Python 3.8+" -ForegroundColor Red
    exit 1
}

# Verify Python version
$versionMatch = $pythonVersion -match "Python (\d+)\.(\d+)"
if ($versionMatch) {
    $majorVersion = [int]$Matches[1]
    $minorVersion = [int]$Matches[2]
    
    if ($majorVersion -lt 3 -or ($majorVersion -eq 3 -and $minorVersion -lt 8)) {
        Write-Host "  ✗ Error: Python 3.8+ required, found $pythonVersion" -ForegroundColor Red
        exit 1
    }
}

# Check project structure
Write-Host ""
Write-Host "[2/4] Verifying project structure..." -ForegroundColor Yellow

$requiredPaths = @(
    "src\pdf_processor.py",
    "src\document_service.py",
    "tests\test_pdf_processor.py"
)

$allPathsExist = $true
foreach ($path in $requiredPaths) {
    if (Test-Path $path) {
        Write-Host "  ✓ Found: $path" -ForegroundColor Green
    } else {
        Write-Host "  ✗ Missing: $path" -ForegroundColor Red
        $allPathsExist = $false
    }
}

if (-not $allPathsExist) {
    Write-Host ""
    Write-Host "Error: Missing required files. Please ensure you're in the project root directory." -ForegroundColor Red
    exit 1
}

# Clean previous test artifacts
Write-Host ""
Write-Host "[3/4] Cleaning previous test artifacts..." -ForegroundColor Yellow
if (Test-Path "output\attachments") {
    Remove-Item -Path "output\attachments\*" -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "  ✓ Cleaned output directory" -ForegroundColor Green
}

# Run tests
Write-Host ""
Write-Host "[4/4] Running vulnerability tests..." -ForegroundColor Yellow
Write-Host ""
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "EXPECTED RESULTS:" -ForegroundColor Cyan
Write-Host "  • 1 test should PASS   (control test)" -ForegroundColor Green
Write-Host "  • 3 tests should FAIL  (vulnerability proofs)" -ForegroundColor Red
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host ""

# Run the tests
$testOutput = python tests\test_pdf_processor.py 2>&1
$exitCode = $LASTEXITCODE

# Display test output
$testOutput | ForEach-Object {
    $line = $_.ToString()
    if ($line -match "FAIL|FAILED|ERROR") {
        Write-Host $line -ForegroundColor Red
    } elseif ($line -match "PASS|OK") {
        Write-Host $line -ForegroundColor Green
    } elseif ($line -match "VULNERABILITY") {
        Write-Host $line -ForegroundColor Magenta
    } elseif ($line -match "test_") {
        Write-Host $line -ForegroundColor Yellow
    } else {
        Write-Host $line
    }
}

# Summary
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Test Execution Summary" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

if ($exitCode -ne 0) {
    Write-Host ""
    Write-Host "✓ EXPECTED BEHAVIOR: Tests failed as designed" -ForegroundColor Green
    Write-Host ""
    Write-Host "The failing tests demonstrate that the path traversal" -ForegroundColor White
    Write-Host "vulnerability exists and is exploitable." -ForegroundColor White
    Write-Host ""
    Write-Host "Next Steps:" -ForegroundColor Yellow
    Write-Host "  1. Review test output above to see how the vulnerability works" -ForegroundColor White
    Write-Host "  2. Read KNOWN_ISSUE.md for detailed analysis" -ForegroundColor White
    Write-Host "  3. Examine src\pdf_processor.py lines 78-87 for vulnerable code" -ForegroundColor White
    Write-Host ""
} else {
    Write-Host ""
    Write-Host "✗ UNEXPECTED: All tests passed" -ForegroundColor Red
    Write-Host ""
    Write-Host "This is unexpected. The vulnerability tests should fail." -ForegroundColor Red
    Write-Host "Please check if the code was modified." -ForegroundColor Red
    Write-Host ""
}

Write-Host "For more details, see:" -ForegroundColor Cyan
Write-Host "  • README.md - Project overview and usage" -ForegroundColor White
Write-Host "  • KNOWN_ISSUE.md - Detailed vulnerability analysis and fixes" -ForegroundColor White
Write-Host ""

# Return appropriate exit code
# For this demo, we exit 0 even if tests fail (since that's expected)
exit 0

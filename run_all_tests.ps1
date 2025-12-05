# ==============================
# Dynamic Revenue Platform - Test Runner
# Runs all pytest suites in sequence
# ONLY FOR POWERSHELL!
# ==============================

Write-Host "Starting all test suites..." -ForegroundColor Cyan

# Activate virtual environment if not active
if (-not (Test-Path ".\.venv\Scripts\activate")) {
    Write-Host "Virtual environment not found! Please run setup_venv.ps1 first." -ForegroundColor Yellow
    exit 1
}

# Run pytest for each test file
$testFiles = Get-ChildItem -Path ".\tests" -Filter "test_*.py"

foreach ($file in $testFiles) {
    Write-Host "------------------------------------------"
    Write-Host "Running tests in $($file.Name)" -ForegroundColor Green
    pytest ".\tests\$($file.Name)"
    Write-Host "------------------------------------------"
}

Write-Host "All tests executed. Review above for any warnings or failures." -ForegroundColor Cyan

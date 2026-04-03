"""
FastAPI Web Application for Code Review Assistant

Provides a web-based interface for analyzing Python code.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import tempfile
import time
from datetime import datetime
from typing import List

from src.scanners import ASTScanner, BanditScanner, PylintScanner
from src.core import RiskEngine
from src.domain import Report, AnalysisMetadata
from src.reporting import JSONReporter

app = FastAPI(
    title="Code Review Assistant",
    description="Automated Python code analysis with security and quality checks",
    version="1.0.0"
)

# Store analysis results in memory (in production, use a database)
analysis_cache = {}


@app.get("/", response_class=HTMLResponse)
async def home():
    """Serve the main web interface."""
    html_path = Path(__file__).parent / "static" / "index.html"
    if html_path.exists():
        return html_path.read_text(encoding='utf-8')
    return """
    <html>
        <head><title>Code Review Assistant</title></head>
        <body>
            <h1>Code Review Assistant</h1>
            <p>Static files not found. Please create web/static/index.html</p>
        </body>
    </html>
    """


@app.post("/api/analyze")
async def analyze_code(file: UploadFile = File(...)):
    """
    Analyze uploaded Python file.
    
    Returns analysis results with findings and risk score.
    """
    # Validate file type
    if not file.filename.endswith('.py'):
        raise HTTPException(status_code=400, detail="Only Python (.py) files are supported")
    
    # Save uploaded file temporarily
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.py', delete=False) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = Path(tmp.name)
    
    try:
        return await _analyze_file(tmp_path, file.filename)
    finally:
        # Clean up temporary file
        tmp_path.unlink(missing_ok=True)


@app.post("/api/analyze-text")
async def analyze_text(code: dict):
    """
    Analyze Python code provided as text.
    
    Request body: {"code": "your python code here"}
    """
    if "code" not in code:
        raise HTTPException(status_code=400, detail="Missing 'code' field in request body")
    
    code_text = code["code"]
    
    if not code_text.strip():
        raise HTTPException(status_code=400, detail="Code cannot be empty")
    
    # Save code to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as tmp:
        tmp.write(code_text)
        tmp_path = Path(tmp.name)
    
    try:
        return await _analyze_file(tmp_path, "pasted_code.py")
    finally:
        # Clean up temporary file
        tmp_path.unlink(missing_ok=True)


@app.post("/api/analyze-folder")
async def analyze_folder(files: List[UploadFile] = File(...)):
    """
    Analyze multiple Python files (folder upload).
    
    Returns combined analysis results.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")
    
    # Filter Python files
    py_files = [f for f in files if f.filename.endswith('.py')]
    
    if not py_files:
        raise HTTPException(status_code=400, detail="No Python (.py) files found")
    
    # Track analysis time
    start_time = time.time()
    
    # Initialize scanners
    scanners = [
        ASTScanner(
            max_function_lines=50,
            max_nesting_depth=3,
            detect_secrets=True,
            detect_dangerous_calls=True,
            detect_unused_imports=True
        ),
        BanditScanner(timeout=60),
        PylintScanner(timeout=120)
    ]
    
    # Run scanners on all files
    all_findings = []
    scanner_names = []
    temp_files = []
    
    try:
        for uploaded_file in py_files:
            # Save file temporarily
            with tempfile.NamedTemporaryFile(mode='wb', suffix='.py', delete=False) as tmp:
                content = await uploaded_file.read()
                tmp.write(content)
                tmp_path = Path(tmp.name)
                temp_files.append(tmp_path)
            
            # Scan file
            for scanner in scanners:
                if scanner.is_available():
                    scanner_findings = scanner.scan_file(tmp_path)
                    # Update file path to show original filename
                    for finding in scanner_findings:
                        finding.file_path = uploaded_file.filename
                    all_findings.extend(scanner_findings)
                    if scanner.name not in scanner_names:
                        scanner_names.append(scanner.name)
        
        # Calculate risk score
        engine = RiskEngine()
        risk_score = engine.calculate_risk_score(all_findings)
        
        # Calculate duration
        duration = time.time() - start_time
        
        # Create metadata
        analysis_id = f"folder_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        metadata = AnalysisMetadata(
            analysis_id=analysis_id,
            timestamp=datetime.utcnow(),
            target_path=f"{len(py_files)} files",
            target_type="folder",
            files_analyzed=len(py_files),
            duration_seconds=duration,
            scanners_used=scanner_names
        )
        
        # Create summary
        summary = (
            f"Folder analysis complete. Analyzed {len(py_files)} files and found "
            f"{len(all_findings)} issues with {risk_score.risk_level} risk level."
        )
        
        # Create report
        report = Report(
            metadata=metadata,
            findings=all_findings,
            risk_score=risk_score,
            summary=summary
        )
        
        # Cache the report
        analysis_cache[analysis_id] = report
        
        # Return JSON response
        return JSONResponse(content=report.model_dump(mode='json'))
    
    finally:
        # Clean up all temporary files
        for tmp_path in temp_files:
            tmp_path.unlink(missing_ok=True)


async def _analyze_file(file_path: Path, filename: str):
    """
    Helper function to analyze a single file.
    
    Args:
        file_path: Path to the file to analyze
        filename: Original filename for display
        
    Returns:
        JSON response with analysis results
    """
    # Track analysis time
    start_time = time.time()
    
    # Initialize scanners
    scanners = [
        ASTScanner(
            max_function_lines=50,
            max_nesting_depth=3,
            detect_secrets=True,
            detect_dangerous_calls=True,
            detect_unused_imports=True
        ),
        BanditScanner(timeout=60),
        PylintScanner(timeout=120)
    ]
    
    # Run all available scanners
    findings = []
    scanner_names = []
    
    for scanner in scanners:
        if scanner.is_available():
            scanner_findings = scanner.scan_file(file_path)
            findings.extend(scanner_findings)
            scanner_names.append(scanner.name)
    
    # Calculate risk score
    engine = RiskEngine()
    risk_score = engine.calculate_risk_score(findings)
    
    # Calculate duration
    duration = time.time() - start_time
    
    # Create metadata
    analysis_id = f"web_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    metadata = AnalysisMetadata(
        analysis_id=analysis_id,
        timestamp=datetime.utcnow(),
        target_path=filename,
        target_type="upload",
        files_analyzed=1,
        duration_seconds=duration,
        scanners_used=scanner_names
    )
    
    # Create summary
    summary = (
        f"Analysis complete. Found {len(findings)} issues "
        f"with {risk_score.risk_level} risk level."
    )
    
    # Create report
    report = Report(
        metadata=metadata,
        findings=findings,
        risk_score=risk_score,
        summary=summary
    )
    
    # Cache the report
    analysis_cache[analysis_id] = report
    
    # Return JSON response
    return JSONResponse(content=report.model_dump(mode='json'))


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    scanners = [ASTScanner(), BanditScanner(), PylintScanner()]
    available = [s.name for s in scanners if s.is_available()]
    
    return {
        "status": "healthy",
        "scanners_available": available,
        "total_scanners": len(available)
    }


@app.get("/api/stats")
async def get_stats():
    """Get overall statistics."""
    return {
        "total_analyses": len(analysis_cache),
        "scanners": ["ast", "bandit", "pylint"]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

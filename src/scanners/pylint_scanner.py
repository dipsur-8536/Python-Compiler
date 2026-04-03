"""
Pylint Scanner - Code Quality Analysis

Integrates Pylint to detect code quality issues, style violations, and potential bugs.
Pylint checks for:
- Code style (PEP 8)
- Potential bugs
- Code smells
- Refactoring opportunities
- And many more quality metrics
"""

import json
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional
from uuid import uuid4

from src.core.scanner_interface import ScannerInterface
from src.domain import Finding, Severity, FindingCategory
from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class PylintScanner(ScannerInterface):
    """
    Pylint code quality scanner integration.
    
    Runs Pylint as a subprocess and parses JSON output.
    """
    
    def __init__(self, timeout: int = 120):
        """
        Initialize Pylint scanner.
        
        Args:
            timeout: Maximum time (seconds) to wait for Pylint to complete
        """
        self.timeout = timeout
        self._available = self._check_availability()
    
    @property
    def name(self) -> str:
        return "pylint"
    
    def is_available(self) -> bool:
        """Check if Pylint is installed and accessible."""
        return self._available
    
    def _check_availability(self) -> bool:
        """Check if Pylint is installed."""
        try:
            result = subprocess.run(
                ["pylint", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            available = result.returncode == 0
            if available:
                # Extract version from output
                version_line = result.stdout.split('\n')[0]
                logger.info(f"Pylint is available: {version_line}")
            else:
                logger.warning("Pylint is not available")
            return available
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            logger.warning(f"Pylint check failed: {e}")
            return False
    
    def scan_file(self, file_path: Path) -> List[Finding]:
        """
        Scan a Python file using Pylint.
        
        Args:
            file_path: Path to Python file
            
        Returns:
            List of code quality findings
        """
        if not self.is_available():
            logger.error("Pylint is not available. Install with: pip install pylint")
            return []
        
        findings: List[Finding] = []
        
        try:
            # Run Pylint with JSON output
            result = subprocess.run(
                [
                    "pylint",
                    "--output-format=json",  # JSON format
                    "--reports=n",  # Disable reports, only show messages
                    "--score=n",  # Disable score
                    "--disable=missing-module-docstring,missing-class-docstring,missing-function-docstring,missing-final-newline",
                    str(file_path)
                ],
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            
            # Pylint returns non-zero exit code when issues are found
            # This is expected, so we don't check returncode
            
            if result.stdout:
                findings = self._parse_pylint_output(result.stdout, file_path)
            
            logger.info(f"Pylint scan complete for {file_path}: {len(findings)} findings")
            
        except subprocess.TimeoutExpired:
            logger.error(f"Pylint scan timed out for {file_path}")
        except Exception as e:
            logger.error(f"Error running Pylint on {file_path}: {e}")
        
        return findings
    
    def _parse_pylint_output(self, output: str, file_path: Path) -> List[Finding]:
        """
        Parse Pylint JSON output and convert to Finding objects.
        
        Args:
            output: JSON output from Pylint
            file_path: Path to the scanned file
            
        Returns:
            List of Finding objects
        """
        findings: List[Finding] = []
        
        try:
            results = json.loads(output)
            
            for result in results:
                finding = self._convert_pylint_result(result, file_path)
                if finding:
                    findings.append(finding)
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Pylint JSON output: {e}")
        except Exception as e:
            logger.error(f"Error processing Pylint results: {e}")
        
        return findings
    
    def _convert_pylint_result(self, result: Dict[str, Any], file_path: Path) -> Optional[Finding]:
        """
        Convert a single Pylint result to a Finding object.
        
        Args:
            result: Single result from Pylint JSON output
            file_path: Path to the scanned file
            
        Returns:
            Finding object or None if conversion fails
        """
        try:
            # Map Pylint message type to severity and category
            msg_type = result.get("type", "convention")
            severity, category = self._map_type_to_severity_category(msg_type)
            
            # Create finding
            finding = Finding(
                id=str(uuid4()),
                rule_id=result.get("message-id", result.get("symbol", "UNKNOWN")),
                severity=severity,
                category=category,
                file_path=str(file_path),
                line_number=result.get("line", 1),
                column_number=result.get("column"),
                message=result.get("message", "Code quality issue detected"),
                code_snippet=None,  # Pylint doesn't provide code snippets
                scanner=self.name,
                confidence=None,  # Pylint doesn't provide confidence levels
                suggestion=self._get_suggestion(result)
            )
            
            return finding
        
        except Exception as e:
            logger.error(f"Error converting Pylint result: {e}")
            return None
    
    def _map_type_to_severity_category(self, msg_type: str) -> tuple[Severity, FindingCategory]:
        """
        Map Pylint message type to our Severity and Category.
        
        Pylint message types:
        - error (E): Important programming issues
        - warning (W): Python-specific problems
        - refactor (R): Code smell
        - convention (C): Coding standard violation
        - info (I): Informational
        
        Args:
            msg_type: Pylint message type
            
        Returns:
            Tuple of (Severity, FindingCategory)
        """
        msg_type_lower = msg_type.lower()
        
        if msg_type_lower == "error":
            return Severity.HIGH, FindingCategory.CODE_QUALITY
        
        if msg_type_lower == "warning":
            return Severity.MEDIUM, FindingCategory.CODE_QUALITY
        
        if msg_type_lower == "refactor":
            return Severity.MEDIUM, FindingCategory.CODE_SMELL
        
        if msg_type_lower == "convention":
            return Severity.LOW, FindingCategory.BEST_PRACTICE
        
        # info or unknown
        return Severity.INFO, FindingCategory.CODE_QUALITY
    
    def _get_suggestion(self, result: Dict[str, Any]) -> Optional[str]:
        """
        Extract or generate suggestion from Pylint result.
        
        Args:
            result: Pylint result dictionary
            
        Returns:
            Suggestion string or None
        """
        # Pylint provides a symbol (rule name) that can be used for documentation lookup
        symbol = result.get("symbol")
        if symbol:
            return f"See Pylint documentation for '{symbol}'"
        
        return "Review and fix the code quality issue"

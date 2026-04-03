"""
Bandit Scanner - Security Vulnerability Detection

Integrates Bandit security linter to detect common security issues in Python code.
Bandit checks for issues like:
- SQL injection vulnerabilities
- Shell injection
- Hardcoded passwords
- Insecure cryptography
- And many more security patterns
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


class BanditScanner(ScannerInterface):
    """
    Bandit security scanner integration.
    
    Runs Bandit as a subprocess and parses JSON output.
    """
    
    def __init__(self, timeout: int = 60):
        """
        Initialize Bandit scanner.
        
        Args:
            timeout: Maximum time (seconds) to wait for Bandit to complete
        """
        self.timeout = timeout
        self._available = self._check_availability()
    
    @property
    def name(self) -> str:
        return "bandit"
    
    def is_available(self) -> bool:
        """Check if Bandit is installed and accessible."""
        return self._available
    
    def _check_availability(self) -> bool:
        """Check if Bandit is installed."""
        try:
            result = subprocess.run(
                ["bandit", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            available = result.returncode == 0
            if available:
                logger.info(f"Bandit is available: {result.stdout.strip()}")
            else:
                logger.warning("Bandit is not available")
            return available
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            logger.warning(f"Bandit check failed: {e}")
            return False
    
    def scan_file(self, file_path: Path) -> List[Finding]:
        """
        Scan a Python file using Bandit.
        
        Args:
            file_path: Path to Python file
            
        Returns:
            List of security findings
        """
        if not self.is_available():
            logger.error("Bandit is not available. Install with: pip install bandit")
            return []
        
        findings: List[Finding] = []
        
        try:
            # Run Bandit with JSON output
            result = subprocess.run(
                [
                    "bandit",
                    "-f", "json",  # JSON format
                    "-ll",  # Only show issues with confidence level LOW or higher
                    str(file_path)
                ],
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            
            # Bandit returns non-zero exit code when issues are found
            # This is expected, so we don't check returncode
            
            if result.stdout:
                findings = self._parse_bandit_output(result.stdout, file_path)
            
            logger.info(f"Bandit scan complete for {file_path}: {len(findings)} findings")
            
        except subprocess.TimeoutExpired:
            logger.error(f"Bandit scan timed out for {file_path}")
        except Exception as e:
            logger.error(f"Error running Bandit on {file_path}: {e}")
        
        return findings
    
    def _parse_bandit_output(self, output: str, file_path: Path) -> List[Finding]:
        """
        Parse Bandit JSON output and convert to Finding objects.
        
        Args:
            output: JSON output from Bandit
            file_path: Path to the scanned file
            
        Returns:
            List of Finding objects
        """
        findings: List[Finding] = []
        
        try:
            data = json.loads(output)
            results = data.get("results", [])
            
            for result in results:
                finding = self._convert_bandit_result(result, file_path)
                if finding:
                    findings.append(finding)
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Bandit JSON output: {e}")
        except Exception as e:
            logger.error(f"Error processing Bandit results: {e}")
        
        return findings
    
    def _convert_bandit_result(self, result: Dict[str, Any], file_path: Path) -> Optional[Finding]:
        """
        Convert a single Bandit result to a Finding object.
        
        Args:
            result: Single result from Bandit JSON output
            file_path: Path to the scanned file
            
        Returns:
            Finding object or None if conversion fails
        """
        try:
            # Map Bandit severity to our severity levels
            severity = self._map_severity(
                result.get("issue_severity", "MEDIUM"),
                result.get("issue_confidence", "MEDIUM")
            )
            
            # Extract code snippet
            code_snippet = result.get("code", "").strip()
            
            # Create finding
            finding = Finding(
                id=str(uuid4()),
                rule_id=result.get("test_id", "UNKNOWN"),
                severity=severity,
                category=FindingCategory.SECURITY,
                file_path=str(file_path),
                line_number=result.get("line_number", 1),
                column_number=result.get("col_offset"),
                message=result.get("issue_text", "Security issue detected"),
                code_snippet=code_snippet if code_snippet else None,
                scanner=self.name,
                confidence=result.get("issue_confidence", "MEDIUM"),
                suggestion=self._get_suggestion(result)
            )
            
            return finding
        
        except Exception as e:
            logger.error(f"Error converting Bandit result: {e}")
            return None
    
    def _map_severity(self, bandit_severity: str, confidence: str) -> Severity:
        """
        Map Bandit severity and confidence to our Severity enum.
        
        Bandit has severity (HIGH/MEDIUM/LOW) and confidence (HIGH/MEDIUM/LOW).
        We combine both to determine final severity.
        
        Args:
            bandit_severity: Bandit severity level
            confidence: Bandit confidence level
            
        Returns:
            Our Severity enum value
        """
        severity_upper = bandit_severity.upper()
        confidence_upper = confidence.upper()
        
        # HIGH severity + HIGH confidence = CRITICAL
        if severity_upper == "HIGH" and confidence_upper == "HIGH":
            return Severity.CRITICAL
        
        # HIGH severity = HIGH
        if severity_upper == "HIGH":
            return Severity.HIGH
        
        # MEDIUM severity + HIGH confidence = HIGH
        if severity_upper == "MEDIUM" and confidence_upper == "HIGH":
            return Severity.HIGH
        
        # MEDIUM severity = MEDIUM
        if severity_upper == "MEDIUM":
            return Severity.MEDIUM
        
        # LOW severity = LOW
        return Severity.LOW
    
    def _get_suggestion(self, result: Dict[str, Any]) -> Optional[str]:
        """
        Extract or generate suggestion from Bandit result.
        
        Args:
            result: Bandit result dictionary
            
        Returns:
            Suggestion string or None
        """
        # Bandit provides links to documentation
        more_info = result.get("more_info")
        if more_info:
            return f"See Bandit documentation: {more_info}"
        
        return "Review the security issue and apply appropriate fixes"

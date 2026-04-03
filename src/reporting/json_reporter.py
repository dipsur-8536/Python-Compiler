"""
JSON Reporter - Generate Structured JSON Reports

Exports analysis results in JSON format for:
- CI/CD integration
- API responses
- Programmatic consumption
- Data archival
"""

import json
from pathlib import Path
from typing import Optional
from datetime import datetime

from src.domain import Report
from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class JSONReporter:
    """
    Generate JSON reports from analysis results.
    
    Produces structured JSON output suitable for:
    - Machine consumption
    - API responses
    - CI/CD pipelines
    - Data storage
    """
    
    def __init__(self, indent: int = 2, sort_keys: bool = False):
        """
        Initialize JSON reporter.
        
        Args:
            indent: Number of spaces for indentation (default: 2)
            sort_keys: Whether to sort dictionary keys (default: False)
        """
        self.indent = indent
        self.sort_keys = sort_keys
    
    def generate_report(self, report: Report) -> str:
        """
        Generate JSON report string.
        
        Args:
            report: Report object containing analysis results
            
        Returns:
            JSON string
        """
        try:
            # Convert Report to dictionary
            report_dict = report.model_dump()
            
            # Convert datetime objects to ISO format strings
            report_dict = self._serialize_datetimes(report_dict)
            
            # Generate JSON
            json_str = json.dumps(
                report_dict,
                indent=self.indent,
                sort_keys=self.sort_keys,
                default=str  # Fallback for any non-serializable objects
            )
            
            logger.info(f"Generated JSON report ({len(json_str)} bytes)")
            
            return json_str
        
        except Exception as e:
            logger.error(f"Error generating JSON report: {e}")
            raise
    
    def save_report(self, report: Report, output_path: Path) -> None:
        """
        Generate and save JSON report to file.
        
        Args:
            report: Report object containing analysis results
            output_path: Path where report should be saved
        """
        try:
            json_str = self.generate_report(report)
            
            # Ensure parent directory exists
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write to file
            output_path.write_text(json_str, encoding='utf-8')
            
            logger.info(f"JSON report saved to: {output_path}")
        
        except Exception as e:
            logger.error(f"Error saving JSON report to {output_path}: {e}")
            raise
    
    def _serialize_datetimes(self, obj):
        """
        Recursively convert datetime objects to ISO format strings.
        
        Args:
            obj: Object to serialize (dict, list, or primitive)
            
        Returns:
            Serialized object
        """
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, dict):
            return {key: self._serialize_datetimes(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._serialize_datetimes(item) for item in obj]
        else:
            return obj
    
    def generate_summary_json(self, report: Report) -> str:
        """
        Generate a compact summary JSON (without full findings list).
        
        Useful for dashboards or quick overviews.
        
        Args:
            report: Report object
            
        Returns:
            JSON string with summary only
        """
        summary = {
            "analysis_id": report.metadata.analysis_id,
            "timestamp": report.metadata.timestamp.isoformat(),
            "target": report.metadata.target_path,
            "files_analyzed": report.metadata.files_analyzed,
            "duration_seconds": report.metadata.duration_seconds,
            "risk_score": {
                "total_score": report.risk_score.total_score,
                "risk_level": report.risk_score.risk_level,
                "findings_count": report.risk_score.findings_count,
                "critical_count": report.risk_score.critical_count,
                "high_count": report.risk_score.high_count,
                "medium_count": report.risk_score.medium_count,
                "low_count": report.risk_score.low_count
            },
            "summary": report.summary
        }
        
        return json.dumps(summary, indent=self.indent, default=str)

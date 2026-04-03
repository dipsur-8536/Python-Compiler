"""
Report Domain Model

Represents the complete analysis report.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

from .finding import Finding
from .risk_score import RiskScore


class AnalysisMetadata(BaseModel):
    """Metadata about the analysis run"""
    
    analysis_id: str = Field(..., description="Unique identifier for this analysis")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="When analysis was performed")
    target_path: str = Field(..., description="Path or URL that was analyzed")
    target_type: str = Field(..., description="Type: 'local' or 'pr'")
    files_analyzed: int = Field(..., description="Number of files analyzed")
    duration_seconds: float = Field(..., description="Analysis duration in seconds")
    scanners_used: List[str] = Field(..., description="List of scanners that ran")


class Report(BaseModel):
    """
    Complete analysis report.
    
    This is the main output of the code review system.
    """
    
    # Metadata
    metadata: AnalysisMetadata = Field(..., description="Analysis metadata")
    
    # Results
    findings: List[Finding] = Field(default_factory=list, description="All findings")
    risk_score: RiskScore = Field(..., description="Calculated risk score")
    
    # Summary
    summary: str = Field(..., description="Human-readable summary")
    
    # GitHub-specific (optional)
    pr_url: Optional[str] = Field(None, description="GitHub PR URL if applicable")
    commit_sha: Optional[str] = Field(None, description="Commit SHA if applicable")
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "metadata": {
                    "analysis_id": "analysis_20260211_203045",
                    "timestamp": "2026-02-11T20:30:45Z",
                    "target_path": "/home/user/project",
                    "target_type": "local",
                    "files_analyzed": 42,
                    "duration_seconds": 3.45,
                    "scanners_used": ["ast", "bandit", "pylint"]
                },
                "findings": [],
                "risk_score": {
                    "total_score": 67.5,
                    "risk_level": "HIGH",
                    "findings_count": 15
                },
                "summary": "Analysis complete. Found 15 issues with HIGH risk level."
            }
        }

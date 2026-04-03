"""
Risk Score Domain Model

Represents the calculated risk assessment for a codebase or PR.
"""

from typing import Dict
from pydantic import BaseModel, Field


class RiskScore(BaseModel):
    """
    Risk score calculation result.
    
    Provides a normalized 0-100 score with breakdown by severity.
    """
    
    # Overall score
    total_score: float = Field(..., ge=0, le=100, description="Overall risk score (0-100)")
    risk_level: str = Field(..., description="Risk level: LOW/MEDIUM/HIGH/CRITICAL")
    
    # Breakdown
    findings_count: int = Field(..., description="Total number of findings")
    critical_count: int = Field(default=0, description="Number of critical findings")
    high_count: int = Field(default=0, description="Number of high severity findings")
    medium_count: int = Field(default=0, description="Number of medium severity findings")
    low_count: int = Field(default=0, description="Number of low severity findings")
    info_count: int = Field(default=0, description="Number of info findings")
    
    # Category breakdown
    category_breakdown: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of findings by category"
    )
    
    # Scanner breakdown
    scanner_breakdown: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of findings by scanner"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "total_score": 67.5,
                "risk_level": "HIGH",
                "findings_count": 15,
                "critical_count": 2,
                "high_count": 5,
                "medium_count": 6,
                "low_count": 2,
                "info_count": 0,
                "category_breakdown": {
                    "SECURITY": 7,
                    "CODE_QUALITY": 5,
                    "COMPLEXITY": 3
                },
                "scanner_breakdown": {
                    "bandit": 7,
                    "pylint": 5,
                    "ast": 3
                }
            }
        }

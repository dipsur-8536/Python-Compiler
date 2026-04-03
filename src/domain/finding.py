"""
Domain Models - Core Business Entities

This module defines the fundamental data structures used throughout the application.
All models use Pydantic for validation and serialization.
"""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class Severity(str, Enum):
    """Severity levels for findings"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class FindingCategory(str, Enum):
    """Categories of code issues"""
    SECURITY = "SECURITY"
    CODE_QUALITY = "CODE_QUALITY"
    CODE_SMELL = "CODE_SMELL"
    COMPLEXITY = "COMPLEXITY"
    DUPLICATION = "DUPLICATION"
    BEST_PRACTICE = "BEST_PRACTICE"


class Finding(BaseModel):
    """
    Represents a single code issue found during analysis.
    
    This is the core domain entity that all scanners produce.
    """
    
    # Identification
    id: str = Field(..., description="Unique identifier for this finding")
    rule_id: str = Field(..., description="ID of the rule that triggered this finding")
    
    # Classification
    severity: Severity = Field(..., description="Severity level")
    category: FindingCategory = Field(..., description="Category of the issue")
    
    # Location
    file_path: str = Field(..., description="Relative path to the file")
    line_number: int = Field(..., description="Line number where issue occurs")
    column_number: Optional[int] = Field(None, description="Column number (if available)")
    
    # Details
    message: str = Field(..., description="Human-readable description of the issue")
    code_snippet: Optional[str] = Field(None, description="Code snippet showing the issue")
    
    # Metadata
    scanner: str = Field(..., description="Scanner that detected this issue (ast/bandit/pylint)")
    confidence: Optional[str] = Field(None, description="Confidence level (HIGH/MEDIUM/LOW)")
    
    # Remediation
    suggestion: Optional[str] = Field(None, description="Suggested fix or improvement")
    
    class Config:
        """Pydantic configuration"""
        use_enum_values = True
        json_schema_extra = {
            "example": {
                "id": "finding_001",
                "rule_id": "B201",
                "severity": "HIGH",
                "category": "SECURITY",
                "file_path": "src/app.py",
                "line_number": 42,
                "column_number": 10,
                "message": "Use of eval() detected",
                "code_snippet": "result = eval(user_input)",
                "scanner": "bandit",
                "confidence": "HIGH",
                "suggestion": "Use ast.literal_eval() for safe evaluation"
            }
        }

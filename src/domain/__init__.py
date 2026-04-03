"""
Domain layer - Core business entities.

This package contains the fundamental data structures (models) used throughout
the application. These are pure data classes with no business logic.
"""

from .finding import Finding, Severity, FindingCategory
from .risk_score import RiskScore
from .report import Report, AnalysisMetadata

__all__ = [
    "Finding",
    "Severity",
    "FindingCategory",
    "RiskScore",
    "Report",
    "AnalysisMetadata",
]

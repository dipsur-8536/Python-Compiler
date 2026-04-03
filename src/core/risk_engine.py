"""
Risk Engine - Calculate Risk Scores from Findings

This module implements the risk scoring algorithm that converts
a list of findings into a normalized 0-100 risk score with detailed breakdown.
"""

from typing import List, Dict
from collections import defaultdict

from src.domain import Finding, RiskScore, Severity, FindingCategory
from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class RiskEngine:
    """
    Calculate risk scores from code analysis findings.
    
    The risk score is a weighted sum of findings normalized to 0-100 scale.
    Higher scores indicate higher risk.
    """
    
    # Severity weights for risk calculation
    SEVERITY_WEIGHTS = {
        Severity.CRITICAL: 10,
        Severity.HIGH: 5,
        Severity.MEDIUM: 2,
        Severity.LOW: 1,
        Severity.INFO: 0
    }
    
    # Risk level thresholds
    RISK_THRESHOLDS = {
        "LOW": (0, 25),
        "MEDIUM": (26, 50),
        "HIGH": (51, 75),
        "CRITICAL": (76, 100)
    }
    
    def __init__(
        self,
        severity_weights: Dict[Severity, int] = None,
        max_score_cap: int = 100
    ):
        """
        Initialize risk engine.
        
        Args:
            severity_weights: Custom severity weights (optional)
            max_score_cap: Maximum score cap (default: 100)
        """
        self.severity_weights = severity_weights or self.SEVERITY_WEIGHTS
        self.max_score_cap = max_score_cap
    
    def calculate_risk_score(self, findings: List[Finding]) -> RiskScore:
        """
        Calculate risk score from a list of findings.
        
        Args:
            findings: List of Finding objects from scanners
            
        Returns:
            RiskScore object with detailed breakdown
        """
        if not findings:
            logger.info("No findings provided, returning zero risk score")
            return self._create_zero_risk_score()
        
        # Count findings by severity
        severity_counts = self._count_by_severity(findings)
        
        # Count findings by category
        category_counts = self._count_by_category(findings)
        
        # Count findings by scanner
        scanner_counts = self._count_by_scanner(findings)
        
        # Calculate weighted score
        weighted_score = self._calculate_weighted_score(severity_counts)
        
        # Normalize to 0-100 scale
        normalized_score = self._normalize_score(weighted_score, len(findings))
        
        # Determine risk level
        risk_level = self._determine_risk_level(normalized_score)
        
        # Create RiskScore object
        risk_score = RiskScore(
            total_score=round(normalized_score, 2),
            risk_level=risk_level,
            findings_count=len(findings),
            critical_count=severity_counts[Severity.CRITICAL],
            high_count=severity_counts[Severity.HIGH],
            medium_count=severity_counts[Severity.MEDIUM],
            low_count=severity_counts[Severity.LOW],
            info_count=severity_counts[Severity.INFO],
            category_breakdown=category_counts,
            scanner_breakdown=scanner_counts
        )
        
        logger.info(
            f"Risk score calculated: {normalized_score:.2f} ({risk_level}) "
            f"from {len(findings)} findings"
        )
        
        return risk_score
    
    def _count_by_severity(self, findings: List[Finding]) -> Dict[Severity, int]:
        """Count findings by severity level."""
        counts = {severity: 0 for severity in Severity}
        
        for finding in findings:
            counts[finding.severity] += 1
        
        return counts
    
    def _count_by_category(self, findings: List[Finding]) -> Dict[str, int]:
        """Count findings by category."""
        counts: Dict[str, int] = defaultdict(int)
        
        for finding in findings:
            counts[finding.category] += 1
        
        return dict(counts)
    
    def _count_by_scanner(self, findings: List[Finding]) -> Dict[str, int]:
        """Count findings by scanner."""
        counts: Dict[str, int] = defaultdict(int)
        
        for finding in findings:
            counts[finding.scanner] += 1
        
        return dict(counts)
    
    def _calculate_weighted_score(self, severity_counts: Dict[Severity, int]) -> float:
        """
        Calculate weighted score based on severity counts.
        
        Args:
            severity_counts: Dictionary of severity -> count
            
        Returns:
            Weighted score (sum of severity_weight * count)
        """
        weighted_score = 0.0
        
        for severity, count in severity_counts.items():
            weight = self.severity_weights.get(severity, 0)
            weighted_score += weight * count
        
        return weighted_score
    
    def _normalize_score(self, weighted_score: float, findings_count: int) -> float:
        """
        Normalize weighted score to 0-100 scale.
        
        Strategy:
        1. Calculate average weight per finding
        2. Normalize to 0-100 based on maximum possible weight (10 for CRITICAL)
        3. Apply exponential scaling to make differences more pronounced
        
        Args:
            weighted_score: Weighted sum of findings
            findings_count: Total number of findings
            
        Returns:
            Normalized score (0-100)
        """
        if findings_count == 0:
            return 0.0
        
        # Average weight per finding
        avg_weight = weighted_score / findings_count
        
        # Maximum possible weight is CRITICAL (10)
        max_weight = self.severity_weights[Severity.CRITICAL]
        
        # Normalize to 0-1 scale
        normalized = avg_weight / max_weight
        
        # Apply exponential scaling to make differences more pronounced
        # This makes CRITICAL findings have more impact
        scaled = normalized ** 0.7
        
        # Convert to 0-100 scale
        score = scaled * 100
        
        # Apply cap
        score = min(score, self.max_score_cap)
        
        return score
    
    def _determine_risk_level(self, score: float) -> str:
        """
        Determine risk level based on score.
        
        Args:
            score: Normalized risk score (0-100)
            
        Returns:
            Risk level string: LOW, MEDIUM, HIGH, or CRITICAL
        """
        for level, (min_score, max_score) in self.RISK_THRESHOLDS.items():
            if min_score <= score <= max_score:
                return level
        
        # Fallback
        return "MEDIUM"
    
    def _create_zero_risk_score(self) -> RiskScore:
        """Create a zero risk score for empty findings list."""
        return RiskScore(
            total_score=0.0,
            risk_level="LOW",
            findings_count=0,
            critical_count=0,
            high_count=0,
            medium_count=0,
            low_count=0,
            info_count=0,
            category_breakdown={},
            scanner_breakdown={}
        )
    
    def get_risk_summary(self, risk_score: RiskScore) -> str:
        """
        Generate human-readable risk summary.
        
        Args:
            risk_score: RiskScore object
            
        Returns:
            Multi-line summary string
        """
        lines = [
            f"Risk Score: {risk_score.total_score}/100 ({risk_score.risk_level})",
            f"Total Findings: {risk_score.findings_count}",
            "",
            "Severity Breakdown:",
            f"  • CRITICAL: {risk_score.critical_count}",
            f"  • HIGH: {risk_score.high_count}",
            f"  • MEDIUM: {risk_score.medium_count}",
            f"  • LOW: {risk_score.low_count}",
            f"  • INFO: {risk_score.info_count}",
        ]
        
        if risk_score.category_breakdown:
            lines.append("")
            lines.append("Category Breakdown:")
            for category, count in sorted(
                risk_score.category_breakdown.items(),
                key=lambda x: x[1],
                reverse=True
            ):
                lines.append(f"  • {category}: {count}")
        
        if risk_score.scanner_breakdown:
            lines.append("")
            lines.append("Scanner Breakdown:")
            for scanner, count in sorted(
                risk_score.scanner_breakdown.items(),
                key=lambda x: x[1],
                reverse=True
            ):
                lines.append(f"  • {scanner.upper()}: {count}")
        
        return "\n".join(lines)

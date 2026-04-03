"""
Markdown Reporter - Generate Human-Readable Markdown Reports

Exports analysis results in Markdown format for:
- Documentation
- GitHub PR comments
- README files
- Human review
"""

from pathlib import Path
from typing import List
from datetime import datetime

from src.domain import Report, Finding, Severity
from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class MarkdownReporter:
    """
    Generate Markdown reports from analysis results.
    
    Produces formatted Markdown suitable for:
    - Human reading
    - GitHub/GitLab comments
    - Documentation
    - Email reports
    """
    
    def __init__(self, include_toc: bool = True, max_findings_per_severity: int = None):
        """
        Initialize Markdown reporter.
        
        Args:
            include_toc: Include table of contents (default: True)
            max_findings_per_severity: Limit findings per severity level (None = all)
        """
        self.include_toc = include_toc
        self.max_findings_per_severity = max_findings_per_severity
    
    def generate_report(self, report: Report) -> str:
        """
        Generate Markdown report string.
        
        Args:
            report: Report object containing analysis results
            
        Returns:
            Markdown string
        """
        try:
            sections = []
            
            # Title
            sections.append(self._generate_title(report))
            
            # Table of contents
            if self.include_toc:
                sections.append(self._generate_toc())
            
            # Executive summary
            sections.append(self._generate_executive_summary(report))
            
            # Risk score
            sections.append(self._generate_risk_score_section(report))
            
            # Findings by severity
            sections.append(self._generate_findings_section(report))
            
            # Statistics
            sections.append(self._generate_statistics_section(report))
            
            # Recommendations
            sections.append(self._generate_recommendations_section(report))
            
            # Footer
            sections.append(self._generate_footer(report))
            
            markdown = "\n\n".join(sections)
            
            logger.info(f"Generated Markdown report ({len(markdown)} characters)")
            
            return markdown
        
        except Exception as e:
            logger.error(f"Error generating Markdown report: {e}")
            raise
    
    def save_report(self, report: Report, output_path: Path) -> None:
        """
        Generate and save Markdown report to file.
        
        Args:
            report: Report object containing analysis results
            output_path: Path where report should be saved
        """
        try:
            markdown = self.generate_report(report)
            
            # Ensure parent directory exists
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write to file
            output_path.write_text(markdown, encoding='utf-8')
            
            logger.info(f"Markdown report saved to: {output_path}")
        
        except Exception as e:
            logger.error(f"Error saving Markdown report to {output_path}: {e}")
            raise
    
    def _generate_title(self, report: Report) -> str:
        """Generate report title."""
        return f"# Code Review Report\n\n**Analysis ID:** `{report.metadata.analysis_id}`"
    
    def _generate_toc(self) -> str:
        """Generate table of contents."""
        return """## Table of Contents

- [Executive Summary](#executive-summary)
- [Risk Score](#risk-score)
- [Findings](#findings)
- [Statistics](#statistics)
- [Recommendations](#recommendations)"""
    
    def _generate_executive_summary(self, report: Report) -> str:
        """Generate executive summary section."""
        meta = report.metadata
        risk = report.risk_score
        
        # Format timestamp
        timestamp = meta.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC")
        
        return f"""## Executive Summary

**Target:** `{meta.target_path}`  
**Analysis Date:** {timestamp}  
**Files Analyzed:** {meta.files_analyzed}  
**Duration:** {meta.duration_seconds:.2f} seconds  
**Scanners Used:** {', '.join(meta.scanners_used)}

**Overall Risk:** **{risk.risk_level}** ({risk.total_score:.2f}/100)

{report.summary}"""
    
    def _generate_risk_score_section(self, report: Report) -> str:
        """Generate risk score section."""
        risk = report.risk_score
        
        # Visual progress bar
        score_int = int(risk.total_score)
        bar_filled = "█" * (score_int // 5)
        bar_empty = "░" * (20 - (score_int // 5))
        
        # Risk level emoji
        risk_emoji = {
            "LOW": "✅",
            "MEDIUM": "⚠️",
            "HIGH": "🔴",
            "CRITICAL": "🚨"
        }.get(risk.risk_level, "❓")
        
        lines = [
            "## Risk Score",
            "",
            f"### {risk_emoji} {risk.risk_level} Risk",
            "",
            f"**Score:** {risk.total_score:.2f}/100",
            "",
            f"```",
            f"[{bar_filled}{bar_empty}] {risk.total_score:.1f}%",
            f"```",
            "",
            "### Severity Breakdown",
            "",
            "| Severity | Count | Percentage |",
            "|----------|-------|------------|",
            f"| 🚨 CRITICAL | {risk.critical_count} | {self._percentage(risk.critical_count, risk.findings_count)} |",
            f"| 🔴 HIGH | {risk.high_count} | {self._percentage(risk.high_count, risk.findings_count)} |",
            f"| 🟡 MEDIUM | {risk.medium_count} | {self._percentage(risk.medium_count, risk.findings_count)} |",
            f"| 🔵 LOW | {risk.low_count} | {self._percentage(risk.low_count, risk.findings_count)} |",
            f"| ℹ️ INFO | {risk.info_count} | {self._percentage(risk.info_count, risk.findings_count)} |",
        ]
        
        return "\n".join(lines)
    
    def _generate_findings_section(self, report: Report) -> str:
        """Generate findings section."""
        lines = ["## Findings", ""]
        
        # Group findings by severity
        findings_by_severity = {
            Severity.CRITICAL: [],
            Severity.HIGH: [],
            Severity.MEDIUM: [],
            Severity.LOW: [],
            Severity.INFO: []
        }
        
        for finding in report.findings:
            findings_by_severity[finding.severity].append(finding)
        
        # Display findings by severity
        for severity in [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW, Severity.INFO]:
            findings = findings_by_severity[severity]
            
            if not findings:
                continue
            
            # Severity emoji
            emoji = {
                Severity.CRITICAL: "🚨",
                Severity.HIGH: "🔴",
                Severity.MEDIUM: "🟡",
                Severity.LOW: "🔵",
                Severity.INFO: "ℹ️"
            }.get(severity, "❓")
            
            lines.append(f"### {emoji} {severity.value} Severity ({len(findings)} issues)")
            lines.append("")
            
            # Limit findings if specified
            display_findings = findings
            if self.max_findings_per_severity:
                display_findings = findings[:self.max_findings_per_severity]
            
            for i, finding in enumerate(display_findings, 1):
                lines.extend(self._format_finding(finding, i))
            
            # Show truncation message
            if self.max_findings_per_severity and len(findings) > self.max_findings_per_severity:
                remaining = len(findings) - self.max_findings_per_severity
                lines.append(f"*... and {remaining} more {severity.value} issues*")
                lines.append("")
        
        return "\n".join(lines)
    
    def _format_finding(self, finding: Finding, index: int) -> List[str]:
        """Format a single finding."""
        lines = [
            f"#### {index}. {finding.message}",
            "",
            f"- **File:** `{finding.file_path}`",
            f"- **Line:** {finding.line_number}",
            f"- **Rule:** `{finding.rule_id}`",
            f"- **Category:** {finding.category}",
            f"- **Scanner:** {finding.scanner}",
        ]
        
        if finding.confidence:
            lines.append(f"- **Confidence:** {finding.confidence}")
        
        if finding.code_snippet:
            lines.append("")
            lines.append("**Code:**")
            lines.append("```python")
            lines.append(finding.code_snippet)
            lines.append("```")
        
        if finding.suggestion:
            lines.append("")
            lines.append(f"**💡 Suggestion:** {finding.suggestion}")
        
        lines.append("")
        
        return lines
    
    def _generate_statistics_section(self, report: Report) -> str:
        """Generate statistics section."""
        risk = report.risk_score
        
        lines = [
            "## Statistics",
            "",
            "### Category Breakdown",
            "",
            "| Category | Count | Percentage |",
            "|----------|-------|------------|"
        ]
        
        for category, count in sorted(
            risk.category_breakdown.items(),
            key=lambda x: x[1],
            reverse=True
        ):
            percentage = self._percentage(count, risk.findings_count)
            lines.append(f"| {category} | {count} | {percentage} |")
        
        lines.append("")
        lines.append("### Scanner Breakdown")
        lines.append("")
        lines.append("| Scanner | Count | Percentage |")
        lines.append("|---------|-------|------------|")
        
        for scanner, count in sorted(
            risk.scanner_breakdown.items(),
            key=lambda x: x[1],
            reverse=True
        ):
            percentage = self._percentage(count, risk.findings_count)
            lines.append(f"| {scanner.upper()} | {count} | {percentage} |")
        
        return "\n".join(lines)
    
    def _generate_recommendations_section(self, report: Report) -> str:
        """Generate recommendations section."""
        risk = report.risk_score
        
        lines = [
            "## Recommendations",
            ""
        ]
        
        if risk.critical_count > 0:
            lines.append(f"### 🚨 Immediate Action Required")
            lines.append("")
            lines.append(f"Fix **{risk.critical_count} CRITICAL** issues immediately. "
                        f"These are security vulnerabilities or severe bugs that must be addressed before deployment.")
            lines.append("")
        
        if risk.high_count > 0:
            lines.append(f"### 🔴 High Priority")
            lines.append("")
            lines.append(f"Address **{risk.high_count} HIGH** severity issues. "
                        f"These could lead to security or reliability problems.")
            lines.append("")
        
        if risk.medium_count > 0:
            lines.append(f"### 🟡 Medium Priority")
            lines.append("")
            lines.append(f"Review **{risk.medium_count} MEDIUM** severity issues. "
                        f"These affect code quality and maintainability.")
            lines.append("")
        
        if risk.low_count > 0:
            lines.append(f"### 🔵 Low Priority")
            lines.append("")
            lines.append(f"Consider fixing **{risk.low_count} LOW** severity issues. "
                        f"These are minor style and convention violations.")
            lines.append("")
        
        if risk.findings_count == 0:
            lines.append("### ✅ All Clear")
            lines.append("")
            lines.append("No issues found! The code looks clean.")
            lines.append("")
        
        return "\n".join(lines)
    
    def _generate_footer(self, report: Report) -> str:
        """Generate report footer."""
        return f"""---

*Report generated by Code Review Assistant*  
*Analysis ID: `{report.metadata.analysis_id}`*  
*Generated at: {datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")}*"""
    
    def _percentage(self, count: int, total: int) -> str:
        """Calculate and format percentage."""
        if total == 0:
            return "0.0%"
        return f"{(count / total * 100):.1f}%"

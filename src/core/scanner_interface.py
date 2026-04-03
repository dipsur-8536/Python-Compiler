"""
Scanner Interface - Abstract Base Class for All Scanners

This defines the contract that all scanners must implement.
Following the Dependency Inversion Principle, the orchestrator
depends on this abstraction, not concrete implementations.
"""

from abc import ABC, abstractmethod
from typing import List
from pathlib import Path

from src.domain import Finding


class ScannerInterface(ABC):
    """
    Abstract base class for all code scanners.
    
    Each scanner (AST, Bandit, Pylint) must implement this interface.
    This allows the orchestrator to work with any scanner without
    knowing the implementation details.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """
        Scanner name (e.g., 'ast', 'bandit', 'pylint').
        
        Returns:
            str: Unique identifier for this scanner
        """
        pass
    
    @abstractmethod
    def scan_file(self, file_path: Path) -> List[Finding]:
        """
        Scan a single Python file and return findings.
        
        Args:
            file_path: Path to the Python file to analyze
            
        Returns:
            List of Finding objects detected in the file
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file is not a valid Python file
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if this scanner is available and properly configured.
        
        Returns:
            bool: True if scanner can be used, False otherwise
            
        Example:
            For Bandit scanner, this would check if Bandit is installed.
        """
        pass
    
    def scan_files(self, file_paths: List[Path]) -> List[Finding]:
        """
        Scan multiple files and aggregate findings.
        
        This is a convenience method with a default implementation.
        Subclasses can override for optimized batch processing.
        
        Args:
            file_paths: List of Python files to analyze
            
        Returns:
            Aggregated list of all findings from all files
        """
        all_findings: List[Finding] = []
        
        for file_path in file_paths:
            try:
                findings = self.scan_file(file_path)
                all_findings.extend(findings)
            except Exception as e:
                # Log error but continue with other files
                print(f"Error scanning {file_path}: {e}")
                continue
        
        return all_findings

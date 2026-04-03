"""
AST Scanner - Custom Static Analysis Using Python AST

This scanner uses Python's Abstract Syntax Tree module to detect:
- Long functions (> 50 lines)
- Deep nesting (> 3 levels)
- Hardcoded secrets
- Dangerous function calls (eval, exec, compile)
- Unused imports
"""

import ast
import re
from pathlib import Path
from typing import List, Set
from uuid import uuid4

from src.core.scanner_interface import ScannerInterface
from src.domain import Finding, Severity, FindingCategory
from src.utils.file_utils import read_file_safe
from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class ASTScanner(ScannerInterface):
    """
    Custom AST-based static analyzer.
    
    Uses Python's ast module to parse source code and detect anti-patterns.
    """
    
    def __init__(
        self,
        max_function_lines: int = 50,
        max_nesting_depth: int = 3,
        detect_secrets: bool = True,
        detect_dangerous_calls: bool = True,
        detect_unused_imports: bool = True
    ):
        """
        Initialize AST scanner with configuration.
        
        Args:
            max_function_lines: Maximum allowed lines in a function
            max_nesting_depth: Maximum allowed nesting depth
            detect_secrets: Enable hardcoded secret detection
            detect_dangerous_calls: Enable dangerous function detection
            detect_unused_imports: Enable unused import detection
        """
        self.max_function_lines = max_function_lines
        self.max_nesting_depth = max_nesting_depth
        self.detect_secrets = detect_secrets
        self.detect_dangerous_calls = detect_dangerous_calls
        self.detect_unused_imports = detect_unused_imports
        
        # Patterns for secret detection
        self.secret_patterns = [
            (r'password\s*=\s*["\'](.+)["\']', 'Hardcoded password detected'),
            (r'api[_-]?key\s*=\s*["\'](.+)["\']', 'Hardcoded API key detected'),
            (r'secret[_-]?key\s*=\s*["\'](.+)["\']', 'Hardcoded secret key detected'),
            (r'token\s*=\s*["\'](.+)["\']', 'Hardcoded token detected'),
            (r'aws[_-]?access[_-]?key\s*=\s*["\'](.+)["\']', 'Hardcoded AWS access key detected'),
        ]
    
    @property
    def name(self) -> str:
        return "ast"
    
    def is_available(self) -> bool:
        """AST module is part of Python standard library, always available."""
        return True
    
    def scan_file(self, file_path: Path) -> List[Finding]:
        """
        Scan a Python file using AST analysis.
        
        Args:
            file_path: Path to Python file
            
        Returns:
            List of findings detected in the file
        """
        findings: List[Finding] = []
        
        try:
            # Read file content
            source_code = read_file_safe(file_path)
            
            # Parse AST
            tree = ast.parse(source_code, filename=str(file_path))
            
            # Run various checks
            findings.extend(self._check_function_length(tree, file_path, source_code))
            findings.extend(self._check_nesting_depth(tree, file_path))
            
            if self.detect_dangerous_calls:
                findings.extend(self._check_dangerous_calls(tree, file_path))
            
            if self.detect_secrets:
                findings.extend(self._check_hardcoded_secrets(source_code, file_path))
            
            if self.detect_unused_imports:
                findings.extend(self._check_unused_imports(tree, file_path))
            
            logger.info(f"AST scan complete for {file_path}: {len(findings)} findings")
            
        except SyntaxError as e:
            logger.warning(f"Syntax error in {file_path}: {e}")
            findings.append(Finding(
                id=str(uuid4()),
                rule_id="AST001",
                severity=Severity.HIGH,
                category=FindingCategory.CODE_QUALITY,
                file_path=str(file_path),
                line_number=e.lineno or 1,
                message=f"Syntax error: {e.msg}",
                scanner=self.name
            ))
        except Exception as e:
            logger.error(f"Error scanning {file_path}: {e}")
        
        return findings
    
    def _check_function_length(
        self,
        tree: ast.AST,
        file_path: Path,
        source_code: str
    ) -> List[Finding]:
        """Check for functions that are too long."""
        findings: List[Finding] = []
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Calculate function length
                if hasattr(node, 'end_lineno') and node.end_lineno:
                    func_length = node.end_lineno - node.lineno
                    
                    if func_length > self.max_function_lines:
                        findings.append(Finding(
                            id=str(uuid4()),
                            rule_id="AST100",
                            severity=Severity.MEDIUM,
                            category=FindingCategory.COMPLEXITY,
                            file_path=str(file_path),
                            line_number=node.lineno,
                            message=f"Function '{node.name}' is too long ({func_length} lines, max {self.max_function_lines})",
                            scanner=self.name,
                            suggestion=f"Consider breaking '{node.name}' into smaller functions"
                        ))
        
        return findings
    
    def _check_nesting_depth(self, tree: ast.AST, file_path: Path) -> List[Finding]:
        """Check for excessive nesting depth."""
        findings: List[Finding] = []
        
        class NestingVisitor(ast.NodeVisitor):
            def __init__(self, max_depth: int):
                self.max_depth = max_depth
                self.current_depth = 0
                self.violations: List[tuple] = []
            
            def visit_For(self, node):
                self._check_depth(node, "for loop")
                self.current_depth += 1
                self.generic_visit(node)
                self.current_depth -= 1
            
            def visit_While(self, node):
                self._check_depth(node, "while loop")
                self.current_depth += 1
                self.generic_visit(node)
                self.current_depth -= 1
            
            def visit_If(self, node):
                self._check_depth(node, "if statement")
                self.current_depth += 1
                self.generic_visit(node)
                self.current_depth -= 1
            
            def visit_With(self, node):
                self._check_depth(node, "with statement")
                self.current_depth += 1
                self.generic_visit(node)
                self.current_depth -= 1
            
            def _check_depth(self, node, construct_type: str):
                if self.current_depth > self.max_depth:
                    self.violations.append((node.lineno, self.current_depth, construct_type))
        
        visitor = NestingVisitor(self.max_nesting_depth)
        visitor.visit(tree)
        
        for line_no, depth, construct in visitor.violations:
            findings.append(Finding(
                id=str(uuid4()),
                rule_id="AST200",
                severity=Severity.MEDIUM,
                category=FindingCategory.COMPLEXITY,
                file_path=str(file_path),
                line_number=line_no,
                message=f"Excessive nesting depth ({depth} levels) in {construct}",
                scanner=self.name,
                suggestion="Consider extracting nested logic into separate functions"
            ))
        
        return findings
    
    def _check_dangerous_calls(self, tree: ast.AST, file_path: Path) -> List[Finding]:
        """Check for dangerous function calls like eval(), exec(), compile()."""
        findings: List[Finding] = []
        dangerous_funcs = {'eval', 'exec', 'compile', '__import__'}
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func_name = None
                
                if isinstance(node.func, ast.Name):
                    func_name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    func_name = node.func.attr
                
                if func_name in dangerous_funcs:
                    severity = Severity.CRITICAL if func_name in {'eval', 'exec'} else Severity.HIGH
                    
                    findings.append(Finding(
                        id=str(uuid4()),
                        rule_id="AST300",
                        severity=severity,
                        category=FindingCategory.SECURITY,
                        file_path=str(file_path),
                        line_number=node.lineno,
                        message=f"Use of dangerous function '{func_name}()' detected",
                        scanner=self.name,
                        confidence="HIGH",
                        suggestion=f"Avoid using '{func_name}()'. Consider safer alternatives like ast.literal_eval() for eval()"
                    ))
        
        return findings
    
    def _check_hardcoded_secrets(self, source_code: str, file_path: Path) -> List[Finding]:
        """Check for hardcoded secrets using regex patterns."""
        findings: List[Finding] = []
        
        lines = source_code.split('\n')
        
        for line_no, line in enumerate(lines, start=1):
            # Skip comments
            if line.strip().startswith('#'):
                continue
            
            for pattern, message in self.secret_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    findings.append(Finding(
                        id=str(uuid4()),
                        rule_id="AST400",
                        severity=Severity.CRITICAL,
                        category=FindingCategory.SECURITY,
                        file_path=str(file_path),
                        line_number=line_no,
                        message=message,
                        code_snippet=line.strip(),
                        scanner=self.name,
                        confidence="MEDIUM",
                        suggestion="Use environment variables or secure secret management instead"
                    ))
        
        return findings
    
    def _check_unused_imports(self, tree: ast.AST, file_path: Path) -> List[Finding]:
        """Check for unused imports."""
        findings: List[Finding] = []
        
        # Collect all imports
        imports: Set[str] = set()
        import_locations: dict = {}
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname if alias.asname else alias.name
                    imports.add(name)
                    import_locations[name] = node.lineno
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    name = alias.asname if alias.asname else alias.name
                    imports.add(name)
                    import_locations[name] = node.lineno
        
        # Collect all name references
        used_names: Set[str] = set()
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                used_names.add(node.id)
            elif isinstance(node, ast.Attribute):
                # For cases like 'module.function'
                if isinstance(node.value, ast.Name):
                    used_names.add(node.value.id)
        
        # Find unused imports
        unused = imports - used_names
        
        for name in unused:
            # Skip common false positives
            if name in {'__future__', 'typing', 'TYPE_CHECKING'}:
                continue
            
            findings.append(Finding(
                id=str(uuid4()),
                rule_id="AST500",
                severity=Severity.LOW,
                category=FindingCategory.CODE_QUALITY,
                file_path=str(file_path),
                line_number=import_locations.get(name, 1),
                message=f"Unused import: '{name}'",
                scanner=self.name,
                suggestion=f"Remove unused import '{name}' or use it in the code"
            ))
        
        return findings

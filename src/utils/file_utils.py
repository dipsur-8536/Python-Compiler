"""
File Utilities

Helper functions for file operations and Python file discovery.
"""

from pathlib import Path
from typing import List
import fnmatch


def find_python_files(
    root_path: Path,
    exclude_patterns: List[str] = None
) -> List[Path]:
    """
    Recursively find all Python files in a directory.
    
    Args:
        root_path: Root directory to search
        exclude_patterns: List of glob patterns to exclude (e.g., ['**/tests/**', '**/__pycache__/**'])
        
    Returns:
        List of Path objects pointing to Python files
        
    Example:
        >>> files = find_python_files(Path('/project'), exclude_patterns=['**/venv/**'])
    """
    if exclude_patterns is None:
        exclude_patterns = [
            '**/__pycache__/**',
            '**/venv/**',
            '**/env/**',
            '**/.venv/**',
            '**/node_modules/**',
            '**/.git/**',
            '**/build/**',
            '**/dist/**',
        ]
    
    python_files: List[Path] = []
    
    if not root_path.exists():
        raise FileNotFoundError(f"Path does not exist: {root_path}")
    
    if not root_path.is_dir():
        raise ValueError(f"Path is not a directory: {root_path}")
    
    # Find all .py files
    for py_file in root_path.rglob("*.py"):
        # Check if file matches any exclude pattern
        should_exclude = False
        for pattern in exclude_patterns:
            if fnmatch.fnmatch(str(py_file), pattern):
                should_exclude = True
                break
        
        if not should_exclude:
            python_files.append(py_file)
    
    return sorted(python_files)


def read_file_safe(file_path: Path, encoding: str = 'utf-8') -> str:
    """
    Safely read file contents with error handling.
    
    Args:
        file_path: Path to file
        encoding: File encoding (default: utf-8)
        
    Returns:
        File contents as string
        
    Raises:
        FileNotFoundError: If file doesn't exist
        UnicodeDecodeError: If file encoding is invalid
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    try:
        return file_path.read_text(encoding=encoding)
    except UnicodeDecodeError:
        # Try with latin-1 as fallback
        return file_path.read_text(encoding='latin-1')


def get_relative_path(file_path: Path, root_path: Path) -> str:
    """
    Get relative path from root to file.
    
    Args:
        file_path: Absolute path to file
        root_path: Root directory
        
    Returns:
        Relative path as string with forward slashes
    """
    try:
        relative = file_path.relative_to(root_path)
        return str(relative).replace('\\', '/')
    except ValueError:
        # If file is not relative to root, return absolute path
        return str(file_path).replace('\\', '/')

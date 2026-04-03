"""
Sample Python file with intentional code issues for testing.

This file contains various anti-patterns that the AST scanner should detect.
"""

import os
import sys
import json  # This import is unused
from typing import List


# ISSUE 1: Hardcoded password (CRITICAL)
PASSWORD = "super_secret_123"
API_KEY = "sk-1234567890abcdef"


# ISSUE 2: Dangerous function usage (CRITICAL)
def execute_user_code(code_string):
    """This function uses eval() which is dangerous."""
    result = eval(code_string)  # AST300: Use of eval()
    return result


# ISSUE 3: Long function (MEDIUM) - More than 50 lines
def very_long_function(data):
    """
    This function is intentionally very long to trigger the
    function length check.
    """
    result = []
    
    # Line 10
    for i in range(100):
        temp = i * 2
        result.append(temp)
    
    # Line 15
    for i in range(100):
        temp = i * 3
        result.append(temp)
    
    # Line 20
    for i in range(100):
        temp = i * 4
        result.append(temp)
    
    # Line 25
    for i in range(100):
        temp = i * 5
        result.append(temp)
    
    # Line 30
    for i in range(100):
        temp = i * 6
        result.append(temp)
    
    # Line 35
    for i in range(100):
        temp = i * 7
        result.append(temp)
    
    # Line 40
    for i in range(100):
        temp = i * 8
        result.append(temp)
    
    # Line 45
    for i in range(100):
        temp = i * 9
        result.append(temp)
    
    # Line 50
    for i in range(100):
        temp = i * 10
        result.append(temp)
    
    # Line 55
    return result


# ISSUE 4: Excessive nesting (MEDIUM) - More than 3 levels
def deeply_nested_function(data):
    """This function has excessive nesting depth."""
    for item in data:  # Level 1
        if item > 0:  # Level 2
            for sub_item in range(item):  # Level 3
                if sub_item % 2 == 0:  # Level 4 - VIOLATION
                    for x in range(10):  # Level 5 - VIOLATION
                        print(x)


# ISSUE 5: More hardcoded secrets
def connect_to_database():
    """Function with hardcoded credentials."""
    db_password = "admin123"  # AST400: Hardcoded password
    aws_access_key = "AKIAIOSFODNN7EXAMPLE"  # AST400: Hardcoded AWS key
    
    return f"Connecting with {db_password}"


# ISSUE 6: Using exec() (CRITICAL)
def dynamic_execution(code):
    """Another dangerous function."""
    exec(code)  # AST300: Use of exec()


# Good function - no issues
def clean_function(x: int, y: int) -> int:
    """This function is clean and should not trigger any warnings."""
    return x + y


if __name__ == "__main__":
    print("Sample code with intentional issues")

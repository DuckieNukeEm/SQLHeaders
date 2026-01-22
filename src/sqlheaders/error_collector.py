"""
Error collection and reporting module for SQL Validator.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum


class ErrorType(Enum):
    """Types of validation errors."""
    FILE_ACCESS = "file_access"
    JSON_PARSING = "json_parsing"
    JSON_VALIDATION = "json_validation"
    MISSING_TABLE = "missing_table"
    CONFIGURATION = "configuration"
    GIT_OPERATION = "git_operation"


@dataclass
class ValidationError:
    """Represents a validation error with context."""
    error_type: ErrorType
    file_path: str
    message: str
    line_number: Optional[int] = None
    column_number: Optional[int] = None
    context: Optional[str] = None


class ErrorCollector:
    """Collects and manages validation errors during processing."""
    
    def __init__(self):
        self.errors: List[ValidationError] = []
        
    def add_error(self, error: ValidationError) -> None:
        """Add a validation error to the collection."""
        self.errors.append(error)
        
    def add_file_access_error(self, file_path: str, message: str) -> None:
        """Add a file access error."""
        error = ValidationError(
            error_type=ErrorType.FILE_ACCESS,
            file_path=file_path,
            message=message
        )
        self.add_error(error)
        
    def add_json_parsing_error(self, file_path: str, message: str, 
                              line_number: Optional[int] = None,
                              column_number: Optional[int] = None,
                              context: Optional[str] = None) -> None:
        """Add a JSON parsing error with position information."""
        error = ValidationError(
            error_type=ErrorType.JSON_PARSING,
            file_path=file_path,
            message=message,
            line_number=line_number,
            column_number=column_number,
            context=context
        )
        self.add_error(error)
        
    def add_json_validation_error(self, file_path: str, message: str) -> None:
        """Add a JSON validation error."""
        error = ValidationError(
            error_type=ErrorType.JSON_VALIDATION,
            file_path=file_path,
            message=message
        )
        self.add_error(error)
        
    def add_missing_table_error(self, file_path: str, table_name: str) -> None:
        """Add a missing table error."""
        error = ValidationError(
            error_type=ErrorType.MISSING_TABLE,
            file_path=file_path,
            message=f"Table '{table_name}' referenced in TABLES array but not found in SQL content"
        )
        self.add_error(error)
        
    def add_configuration_error(self, message: str) -> None:
        """Add a configuration error."""
        error = ValidationError(
            error_type=ErrorType.CONFIGURATION,
            file_path="<configuration>",
            message=message
        )
        self.add_error(error)
        
    def has_errors(self) -> bool:
        """Check if any errors have been collected."""
        return len(self.errors) > 0
        
    def get_error_count(self) -> int:
        """Get the total number of errors."""
        return len(self.errors)
        
    def get_errors_by_type(self, error_type: ErrorType) -> List[ValidationError]:
        """Get errors filtered by type."""
        return [error for error in self.errors if error.error_type == error_type]
        
    def get_errors_by_file(self, file_path: str) -> List[ValidationError]:
        """Get errors filtered by file path."""
        return [error for error in self.errors if error.file_path == file_path]
        
    def generate_report(self, verbose: bool = False) -> str:
        """Generate a formatted error report."""
        if not self.has_errors():
            return "✅ No validation errors found."
            
        report_lines = []
        report_lines.append(f"❌ Found {self.get_error_count()} validation error(s):")
        report_lines.append("")
        
        # Group errors by type
        error_groups = {}
        for error in self.errors:
            if error.error_type not in error_groups:
                error_groups[error.error_type] = []
            error_groups[error.error_type].append(error)
            
        for error_type, error_list in error_groups.items():
            report_lines.append(f"📋 {error_type.value.upper()} ERRORS ({len(error_list)}):")
            report_lines.append("-" * 50)
            
            for error in error_list:
                report_lines.append(f"  📄 File: {error.file_path}")
                if error.line_number is not None:
                    location = f"Line {error.line_number}"
                    if error.column_number is not None:
                        location += f", Column {error.column_number}"
                    report_lines.append(f"  📍 Location: {location}")
                report_lines.append(f"  ❗ Message: {error.message}")
                
                if verbose and error.context:
                    report_lines.append(f"  📝 Context: {error.context}")
                    
                report_lines.append("")
                
        return "\n".join(report_lines)
        
    def clear(self) -> None:
        """Clear all collected errors."""
        self.errors.clear()
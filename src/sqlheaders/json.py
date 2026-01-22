"""
JSON processing module for parsing and validating JSON content.
"""

import json
import re
from typing import Dict, Any, List, Optional, Union, Tuple
from pathlib import Path


class JSONProcessor:
    """Handles JSON parsing, validation, and key extraction."""
    
    def __init__(self):
        """Initialize the JSON processor."""
        pass
    
    def parse_json(self, json_string: str) -> Tuple[Dict[Any, Any], Optional[str]]:
        """
        Parse a JSON string and return the parsed data or error information.
        
        Args:
            json_string: The JSON string to parse
            
        Returns:
            Tuple of (parsed_data, error_message). If parsing succeeds, 
            error_message will be None. If parsing fails, parsed_data will be empty dict.
        """
        try:
            parsed_data = json.loads(json_string)
            return parsed_data, None
        except json.JSONDecodeError as e:
            # Create detailed error message with position information
            error_msg = self._format_json_error(json_string, e)
            return {}, error_msg
    
    def _format_json_error(self, json_string: str, error: json.JSONDecodeError) -> str:
        """
        Format a JSON decode error with context and position information.
        
        Args:
            json_string: The original JSON string
            error: The JSONDecodeError exception
            
        Returns:
            Formatted error message with context
        """
        lines = json_string.split('\n')
        error_line = error.lineno
        error_col = error.colno
        
        error_parts = [
            f"JSON parsing failed: {error.msg}",
            f"Position: Line {error_line}, Column {error_col}"
        ]
        
        # Add context around the error position
        if 1 <= error_line <= len(lines):
            context_start = max(1, error_line - 2)
            context_end = min(len(lines), error_line + 2)
            
            error_parts.append("Context:")
            for line_num in range(context_start, context_end + 1):
                line_content = lines[line_num - 1]
                marker = ">>> " if line_num == error_line else "    "
                error_parts.append(f"{marker}{line_num:3d}: {line_content}")
                
                # Add a pointer to the exact column position
                if line_num == error_line and error_col > 0:
                    pointer = " " * (len(marker) + 4 + error_col - 1) + "^"
                    error_parts.append(pointer)
        
        return "\n".join(error_parts)
    
    def validate_json_keys(self, json_data: Dict[Any, Any], 
                          required_keys: List[str], 
                          optional_keys: List[str] = None) -> List[str]:
        """
        Validate that JSON data contains required keys and only allowed keys.
        
        Args:
            json_data: Parsed JSON data
            required_keys: List of keys that must be present
            optional_keys: List of keys that may be present
            
        Returns:
            List of validation error messages
        """
        if optional_keys is None:
            optional_keys = []
            
        errors = []
        allowed_keys = set(required_keys + optional_keys)
        actual_keys = set(json_data.keys()) if isinstance(json_data, dict) else set()
        
        # Check for missing required keys
        missing_keys = set(required_keys) - actual_keys
        for key in missing_keys:
            errors.append(f"Required key '{key}' is missing")
        
        # Check for unexpected keys
        unexpected_keys = actual_keys - allowed_keys
        for key in unexpected_keys:
            errors.append(f"Unexpected key '{key}' found")
            
        return errors
    
    def extract_tables_list(self, json_data: Dict[Any, Any]) -> Optional[List[str]]:
        """
        Extract the TABLES array from JSON data.
        
        Args:
            json_data: Parsed JSON data
            
        Returns:
            List of table names, or None if TABLES key doesn't exist or isn't a list
        """
        if not isinstance(json_data, dict):
            return None
            
        tables = json_data.get('TABLES')
        if tables is None:
            return None
            
        if not isinstance(tables, list):
            return None
            
        # Convert all table names to strings and normalize
        table_names = []
        for table in tables:
            if isinstance(table, str):
                table_names.append(table.strip())
            else:
                table_names.append(str(table).strip())
                
        return table_names
    
    def validate_json_structure(self, json_data: Dict[Any, Any]) -> List[str]:
        """
        Validate the overall structure of the JSON data.
        
        Args:
            json_data: Parsed JSON data
            
        Returns:
            List of structural validation errors
        """
        errors = []
        
        if not isinstance(json_data, dict):
            errors.append("JSON root must be an object, not array or primitive")
            return errors
        
        # Check if TABLES key exists and validate its structure
        if 'TABLES' in json_data:
            tables = json_data['TABLES']
            if not isinstance(tables, list):
                errors.append("TABLES must be an array")
            else:
                # Validate each table entry
                for i, table in enumerate(tables):
                    if not isinstance(table, str):
                        errors.append(f"TABLES[{i}] must be a string, got {type(table).__name__}")
                    elif not table.strip():
                        errors.append(f"TABLES[{i}] cannot be empty or whitespace-only")
        
        return errors
    
    def sanitize_json_string(self, json_string: str) -> str:
        """
        Clean up a JSON string by removing common issues.
        
        Args:
            json_string: The raw JSON string
            
        Returns:
            Cleaned JSON string
        """
        # Remove leading/trailing whitespace
        cleaned = json_string.strip()
        
        # Remove common non-printable characters
        cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', cleaned)
        
        # Fix common issues with quotes
        # This is basic cleanup - more sophisticated parsing might be needed
        cleaned = re.sub(r'(?<!\\)"', '"', cleaned)  # Normalize quotes
        
        return cleaned
    
    def validate_against_schema(self, json_data: Dict[Any, Any], 
                               schema_keys: List[str]) -> List[str]:
        """
        Validate JSON data against a list of allowed keys.
        
        Args:
            json_data: Parsed JSON data
            schema_keys: List of allowed keys from schema/reference file
            
        Returns:
            List of validation errors
        """
        errors = []
        
        if not isinstance(json_data, dict):
            errors.append("Data must be a JSON object")
            return errors
        
        # Check if all keys in JSON are in the allowed schema
        for key in json_data.keys():
            if key not in schema_keys:
                errors.append(f"Key '{key}' is not allowed according to schema")
        
        return errors
    
    def get_json_summary(self, json_data: Dict[Any, Any]) -> Dict[str, Any]:
        """
        Get a summary of the JSON data structure.
        
        Args:
            json_data: Parsed JSON data
            
        Returns:
            Dictionary with summary information
        """
        if not isinstance(json_data, dict):
            return {'type': type(json_data).__name__, 'is_object': False}
        
        summary = {
            'is_object': True,
            'key_count': len(json_data),
            'keys': list(json_data.keys()),
            'has_tables': 'TABLES' in json_data,
            'table_count': 0
        }
        
        if summary['has_tables']:
            tables = json_data.get('TABLES')
            if isinstance(tables, list):
                summary['table_count'] = len(tables)
                summary['table_names'] = tables
            else:
                summary['tables_type_error'] = f"TABLES is {type(tables).__name__}, not list"
        
        # Add type information for each key
        summary['key_types'] = {}
        for key, value in json_data.items():
            summary['key_types'][key] = type(value).__name__
        
        return summary
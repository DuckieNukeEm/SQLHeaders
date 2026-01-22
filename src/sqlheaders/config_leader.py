"""
Configuration loading module for handling reference files and settings.
"""

import json
from typing import List, Dict, Any, Optional, Union
from pathlib import Path


class ConfigLoader:
    """Handles loading and parsing of configuration files including json.txt reference files."""
    
    def __init__(self):
        """Initialize the config loader."""
        self.schema_keys: List[str] = []
        self.config_data: Dict[str, Any] = {}
    
    def load_reference_file(self, file_path: str) -> List[str]:
        """
        Load the reference file (json.txt) containing valid JSON keys.
        
        Args:
            file_path: Path to the reference file
            
        Returns:
            List of valid keys
            
        Raises:
            FileNotFoundError: If the reference file doesn't exist
            ValueError: If the file format is invalid
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Reference file not found: {file_path}")
        
        if not file_path.is_file():
            raise IsADirectoryError(f"Path is a directory, not a file: {file_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            
            # Try to detect format and parse accordingly
            keys = self._parse_reference_content(content, file_path)
            self.schema_keys = keys
            return keys
            
        except Exception as e:
            raise ValueError(f"Error loading reference file {file_path}: {str(e)}") from e
    
    def _parse_reference_content(self, content: str, file_path: Path) -> List[str]:
        """
        Parse the reference file content supporting multiple formats.
        
        Args:
            content: Raw file content
            file_path: Path to file for error reporting
            
        Returns:
            List of valid keys
        """
        content = content.strip()
        
        if not content:
            return []
        
        # Try JSON format first
        try:
            data = json.loads(content)
            return self._extract_keys_from_json(data)
        except json.JSONDecodeError:
            pass
        
        # Try line-by-line format (simple list)
        try:
            keys = self._parse_line_format(content)
            if keys:
                return keys
        except Exception:
            pass
        
        # Try comma-separated format
        try:
            keys = self._parse_csv_format(content)
            if keys:
                return keys
        except Exception:
            pass
        
        raise ValueError(f"Unable to parse reference file format in {file_path}")
    
    def _extract_keys_from_json(self, data: Any) -> List[str]:
        """Extract keys from JSON data structure."""
        keys = []
        
        if isinstance(data, dict):
            # If it's a flat dictionary, use the keys
            if all(isinstance(v, (str, int, float, bool, type(None))) for v in data.values()):
                keys.extend(data.keys())
            else:
                # If it's nested, recursively extract keys
                keys.extend(self._extract_nested_keys(data))
        elif isinstance(data, list):
            # If it's a list of strings, use them as keys
            if all(isinstance(item, str) for item in data):
                keys.extend(data)
            else:
                # If it's a list of objects, extract keys from each
                for item in data:
                    if isinstance(item, dict):
                        keys.extend(self._extract_nested_keys(item))
        
        return [str(key) for key in keys if key]
    
    def _extract_nested_keys(self, data: Dict[str, Any], prefix: str = '') -> List[str]:
        """Recursively extract keys from nested JSON structure."""
        keys = []
        
        for key, value in data.items():
            full_key = f"{prefix}.{key}" if prefix else key
            keys.append(full_key)
            
            if isinstance(value, dict):
                keys.extend(self._extract_nested_keys(value, full_key))
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    if isinstance(item, dict):
                        keys.extend(self._extract_nested_keys(item, f"{full_key}[{i}]"))
        
        return keys
    
    def _parse_line_format(self, content: str) -> List[str]:
        """Parse line-by-line format (one key per line)."""
        lines = content.split('\n')
        keys = []
        
        for line in lines:
            line = line.strip()
            # Skip empty lines and comments
            if line and not line.startswith('#') and not line.startswith('//'):
                keys.append(line)
        
        return keys
    
    def _parse_csv_format(self, content: str) -> List[str]:
        """Parse comma-separated format."""
        # Remove newlines and split by comma
        content = content.replace('\n', ' ')
        keys = [key.strip() for key in content.split(',')]
        return [key for key in keys if key]
    
    def get_schema_keys(self) -> List[str]:
        """Get the loaded schema keys."""
        return self.schema_keys.copy()
    
    def validate_key_exists(self, key: str) -> bool:
        """
        Check if a key exists in the loaded schema.
        
        Args:
            key: Key to check
            
        Returns:
            True if key exists in schema, False otherwise
        """
        return key in self.schema_keys
    
    def validate_keys_exist(self, keys: List[str]) -> Dict[str, bool]:
        """
        Check multiple keys against the schema.
        
        Args:
            keys: List of keys to check
            
        Returns:
            Dictionary mapping keys to their existence status
        """
        return {key: self.validate_key_exists(key) for key in keys}
    
    def get_missing_keys(self, keys: List[str]) -> List[str]:
        """
        Get list of keys that don't exist in the schema.
        
        Args:
            keys: List of keys to check
            
        Returns:
            List of keys not found in schema
        """
        return [key for key in keys if not self.validate_key_exists(key)]
    
    def load_config_from_dict(self, config_dict: Dict[str, Any]) -> None:
        """
        Load configuration from a dictionary.
        
        Args:
            config_dict: Configuration dictionary
        """
        self.config_data = config_dict.copy()
    
    def load_config_from_file(self, config_file: str) -> Dict[str, Any]:
        """
        Load configuration from a JSON file.
        
        Args:
            config_file: Path to configuration file
            
        Returns:
            Loaded configuration dictionary
        """
        config_path = Path(config_file)
        
        if not config_path.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            
            self.config_data = config_data
            return config_data
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in config file {config_path}: {str(e)}") from e
        except Exception as e:
            raise ValueError(f"Error loading config file {config_path}: {str(e)}") from e
    
    def get_config_value(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value.
        
        Args:
            key: Configuration key (supports dot notation for nested keys)
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self.config_data
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def set_config_value(self, key: str, value: Any) -> None:
        """
        Set a configuration value.
        
        Args:
            key: Configuration key (supports dot notation for nested keys)
            value: Value to set
        """
        keys = key.split('.')
        config = self.config_data
        
        # Navigate to the parent dictionary
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # Set the final value
        config[keys[-1]] = value
    
    def get_file_extensions(self, default: List[str] = None) -> List[str]:
        """
        Get file extensions from configuration.
        
        Args:
            default: Default extensions if not configured
            
        Returns:
            List of file extensions
        """
        if default is None:
            default = ['.sql']
        
        extensions = self.get_config_value('file_extensions', default)
        
        # Ensure extensions start with a dot
        normalized_extensions = []
        for ext in extensions:
            if not ext.startswith('.'):
                ext = '.' + ext
            normalized_extensions.append(ext.lower())
        
        return normalized_extensions
    
    def create_default_config(self) -> Dict[str, Any]:
        """
        Create a default configuration dictionary.
        
        Returns:
            Default configuration
        """
        return {
            'file_extensions': ['.sql', '.ddl'],
            'reference_file': 'json.txt',
            'recursive_scan': True,
            'encoding': 'utf-8',
            'ignore_patterns': ['*.tmp', '*.bak', '*~'],
            'table_validation': {
                'case_sensitive': False,
                'allow_schema_qualified': True,
                'default_schema': None
            },
            'error_handling': {
                'stop_on_first_error': False,
                'verbose_errors': False
            },
            'git_integration': {
                'hook_type': 'pre-commit',
                'staged_files_only': True
            }
        }
    
    def merge_config(self, other_config: Dict[str, Any]) -> None:
        """
        Merge another configuration into the current one.
        
        Args:
            other_config: Configuration to merge
        """
        self._deep_merge(self.config_data, other_config)
    
    def _deep_merge(self, base: Dict[str, Any], other: Dict[str, Any]) -> None:
        """Deep merge two dictionaries."""
        for key, value in other.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value
    
    def validate_config(self) -> List[str]:
        """
        Validate the current configuration.
        
        Returns:
            List of validation errors
        """
        errors = []
        
        # Check required fields exist
        required_fields = ['file_extensions']
        for field in required_fields:
            if field not in self.config_data:
                errors.append(f"Missing required configuration field: {field}")
        
        # Validate file extensions
        extensions = self.config_data.get('file_extensions', [])
        if not isinstance(extensions, list):
            errors.append("file_extensions must be a list")
        elif not extensions:
            errors.append("file_extensions cannot be empty")
        
        return error
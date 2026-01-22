"""
Main orchestration module for SQL Validator.
"""

from typing import List, Dict, Any, Optional
from pathlib import Path
import os

from .directory_scanner import DirectoryScanner
from .file_scanner import FileScanner
from .json_processor import JSONProcessor
from .table_validator import TableValidator
from .config_loader import ConfigLoader
from .error_collector import ErrorCollector, ErrorType
from .git_hook import GitHook


class SQLValidator:
    """Main orchestrator for SQL validation process."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the SQL validator.
        
        Args:
            config: Configuration dictionary (optional)
        """
        # Initialize components
        self.error_collector = ErrorCollector()
        self.config_loader = ConfigLoader()
        self.file_scanner = FileScanner()
        self.json_processor = JSONProcessor()
        self.table_validator = TableValidator()
        
        # Load configuration
        if config:
            self.config_loader.load_config_from_dict(config)
        else:
            self.config_loader.load_config_from_dict(self.config_loader.create_default_config())
        
        # Initialize directory scanner with extensions from config
        extensions = self.config_loader.get_file_extensions()
        self.directory_scanner = DirectoryScanner(extensions)
        
        # Git integration
        self.git_hook = GitHook()
        
        # Reference keys (loaded from json.txt)
        self.reference_keys: List[str] = []
    
    def load_reference_file(self, reference_file_path: str) -> bool:
        """
        Load the reference file containing valid JSON keys.
        
        Args:
            reference_file_path: Path to the reference file
            
        Returns:
            True if loaded successfully, False otherwise
        """
        try:
            self.reference_keys = self.config_loader.load_reference_file(reference_file_path)
            return True
        except (FileNotFoundError, ValueError) as e:
            self.error_collector.add_configuration_error(f"Failed to load reference file: {str(e)}")
            return False
    
    def validate_directory(self, directory_path: str, recursive: bool = True) -> bool:
        """
        Validate all SQL files in a directory.
        
        Args:
            directory_path: Path to directory to scan
            recursive: Whether to scan recursively
            
        Returns:
            True if validation passed, False if errors found
        """
        try:
            # Scan directory for files
            file_paths = self.directory_scanner.scan_directory(directory_path, recursive)
            
            if not file_paths:
                return True  # No files to validate
            
            # Validate each file
            return self._validate_files(file_paths)
            
        except (FileNotFoundError, PermissionError, NotADirectoryError) as e:
            self.error_collector.add_configuration_error(f"Directory scan failed: {str(e)}")
            return False
    
    def validate_files(self, file_paths: List[str]) -> bool:
        """
        Validate a list of specific files.
        
        Args:
            file_paths: List of file paths to validate
            
        Returns:
            True if validation passed, False if errors found
        """
        # Filter files to only include matching extensions
        valid_files = self.directory_scanner.filter_files(file_paths)
        
        if not valid_files:
            return True  # No files to validate
        
        return self._validate_files(valid_files)
    
    def validate_staged_files(self) -> bool:
        """
        Validate Git staged files only.
        
        Returns:
            True if validation passed, False if errors found
        """
        try:
            extensions = self.config_loader.get_file_extensions()
            staged_files = self.git_hook.get_staged_files(extensions)
            
            if not staged_files:
                return True  # No staged files to validate
            
            return self._validate_files(staged_files)
            
        except RuntimeError as e:
            self.error_collector.add_configuration_error(f"Git operation failed: {str(e)}")
            return False
    
    def _validate_files(self, file_paths: List[str]) -> bool:
        """
        Internal method to validate a list of files.
        
        Args:
            file_paths: List of file paths to validate
            
        Returns:
            True if validation passed, False if errors found
        """
        validation_passed = True
        
        for file_path in file_paths:
            if not self._validate_single_file(file_path):
                validation_passed = False
                
                # Check if we should stop on first error
                if self.config_loader.get_config_value('error_handling.stop_on_first_error', False):
                    break
        
        return validation_passed and not self.error_collector.has_errors()
    
    def _validate_single_file(self, file_path: str) -> bool:
        """
        Validate a single SQL file.
        
        Args:
            file_path: Path to the file to validate
            
        Returns:
            True if file validation passed, False if errors found
        """
        file_validation_passed = True
        
        try:
            # Extract comment content from file
            comment_blocks = self.file_scanner.process_file(file_path)
            
            if not comment_blocks:
                # No comment blocks found - this might be OK depending on configuration
                return True
            
            # Read the full file content for table validation
            file_content = self.file_scanner.read_file(file_path)
            
            # Process each comment block
            for comment_content, line_num, col_num in comment_blocks:
                if not self._validate_comment_block(file_path, comment_content, 
                                                   line_num, col_num, file_content):
                    file_validation_passed = False
                    
        except (FileNotFoundError, PermissionError, UnicodeDecodeError, IsADirectoryError) as e:
            self.error_collector.add_file_access_error(file_path, f"File access error: {str(e)}")
            file_validation_passed = False
        except Exception as e:
            self.error_collector.add_file_access_error(file_path, f"Unexpected error: {str(e)}")
            file_validation_passed = False
        
        return file_validation_passed
    
    def _validate_comment_block(self, file_path: str, comment_content: str,
                               line_num: int, col_num: int, sql_content: str) -> bool:
        """
        Validate a single comment block containing JSON.
        
        Args:
            file_path: Path to the file being validated
            comment_content: Content of the comment block
            line_num: Line number where comment starts
            col_num: Column number where comment starts
            sql_content: Full SQL file content
            
        Returns:
            True if comment block validation passed, False if errors found
        """
        block_validation_passed = True
        
        # Clean up JSON string
        cleaned_json = self.json_processor.sanitize_json_string(comment_content)
        
        # Parse JSON
        json_data, parse_error = self.json_processor.parse_json(cleaned_json)
        
        if parse_error:
            self.error_collector.add_json_parsing_error(
                file_path, parse_error, line_num, col_num, comment_content
            )
            return False
        
        # Validate JSON structure
        structure_errors = self.json_processor.validate_json_structure(json_data)
        for error in structure_errors:
            self.error_collector.add_json_validation_error(file_path, error)
            block_validation_passed = False
        
        # Validate against reference schema if available
        if self.reference_keys:
            schema_errors = self.json_processor.validate_against_schema(json_data, self.reference_keys)
            for error in schema_errors:
                self.error_collector.add_json_validation_error(file_path, error)
                block_validation_passed = False
        
        # Extract and validate TABLES if present
        tables_list = self.json_processor.extract_tables_list(json_data)
        if tables_list:
            missing_tables = self.table_validator.validate_tables_exist(tables_list, sql_content)
            for table_name in missing_tables:
                self.error_collector.add_missing_table_error(file_path, table_name)
                block_validation_passed = False
        
        return block_validation_passed
    
    def get_validation_summary(self) -> Dict[str, Any]:
        """
        Get a comprehensive validation summary.
        
        Returns:
            Dictionary with validation results and statistics
        """
        return {
            'validation_passed': not self.error_collector.has_errors(),
            'total_errors': self.error_collector.get_error_count(),
            'errors_by_type': {
                error_type.value: len(self.error_collector.get_errors_by_type(error_type))
                for error_type in ErrorType
            },
            'reference_keys_loaded': len(self.reference_keys),
            'configuration': self.config_loader.config_data
        }
    
    def generate_report(self, verbose: bool = False) -> str:
        """
        Generate a formatted validation report.
        
        Args:
            verbose: Include verbose error details
            
        Returns:
            Formatted report string
        """
        return self.error_collector.generate_report(verbose)
    
    def clear_errors(self) -> None:
        """Clear all collected errors."""
        self.error_collector.clear()
    
    def install_git_hook(self, command: str = None) -> bool:
        """
        Install a Git pre-commit hook for SQL validation.
        
        Args:
            command: Custom command to run (optional, will generate default)
            
        Returns:
            True if installation successful, False otherwise
        """
        if not command:
            # Generate default command
            command = "sql-validator --git-staged"
        
        return self.git_hook.install_pre_commit_hook(command)
    
    def uninstall_git_hook(self) -> bool:
        """
        Uninstall the Git pre-commit hook.
        
        Returns:
            True if uninstallation successful, False otherwise
        """
        return self.git_hook.uninstall_pre_commit_hook()
    
    def get_git_info(self) -> Dict[str, str]:
        """
        Get Git repository information.
        
        Returns:
            Dictionary with Git repository details
        """
        return self.git_hook.get_repository_info()
    
    def validate_configuration(self) -> List[str]:
        """
        Validate the current configuration.
        
        Returns:
            List of configuration validation errors
        """
        config_errors = self.config_loader.validate_config()
        git_issues = self.git_hook.validate_git_environment() if self.git_hook.is_git_repository() else []
        
        return config_errors + git_issues
    
    def set_config_value(self, key: str, value: Any) -> None:
        """
        Set a configuration value.
        
        Args:
            key: Configuration key (supports dot notation)
            value: Value to set
        """
        self.config_loader.set_config_value(key, value)
        
        # Reinitialize directory scanner if extensions changed
        if key == 'file_extensions':
            extensions = self.config_loader.get_file_extensions()
            self.directory_scanner = DirectoryScanner(extensions)
    
    def get_config_value(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value.
        
        Args:
            key: Configuration key (supports dot notation)
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        return self.config_loader.get_config_value(key, default)
    
    def load_config_file(self, config_file_path: str) -> bool:
        """
        Load configuration from a file.
        
        Args:
            config_file_path: Path to configuration file
            
        Returns:
            True if loaded successfully, False otherwise
        """
        try:
            self.config_loader.load_config_from_file(config_file_path)
            
            # Reinitialize directory scanner with new extensions
            extensions = self.config_loader.get_file_extensions()
            self.directory_scanner = DirectoryScanner(extensions)
            
            return True
        except (FileNotFoundError, ValueError) as e:
            self.error_collector.add_configuration_error(f"Failed to load config file: {str(e)}")
            return False
    
    def get_file_stats(self, directory_path: str) -> Dict[str, Any]:
        """
        Get statistics about files in a directory.
        
        Args:
            directory_path: Directory to analyze
            
        Returns:
            Dictionary with file statistics
        """
        return self.directory_scanner.get_file_stats(directory_path)
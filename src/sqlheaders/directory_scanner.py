"""
Directory scanning module for finding files with specified extensions.
"""

import os
from typing import List, Set
from pathlib import Path


class DirectoryScanner:
    """Handles recursive directory scanning and file filtering."""
    
    def __init__(self, extensions: List[str]):
        """
        Initialize the directory scanner.
        
        Args:
            extensions: List of file extensions to scan for (e.g., ['.sql', '.ddl'])
        """
        # Normalize extensions to lowercase and ensure they start with '.'
        self.extensions = set()
        for ext in extensions:
            if not ext.startswith('.'):
                ext = '.' + ext
            self.extensions.add(ext.lower())
    
    def scan_directory(self, directory_path: str, recursive: bool = True) -> List[str]:
        """
        Scan directory for files matching the specified extensions.
        
        Args:
            directory_path: Path to the directory to scan
            recursive: Whether to scan subdirectories recursively
            
        Returns:
            List of file paths matching the extensions
            
        Raises:
            FileNotFoundError: If the directory doesn't exist
            PermissionError: If access to directory is denied
        """
        directory_path = Path(directory_path).resolve()
        
        if not directory_path.exists():
            raise FileNotFoundError(f"Directory not found: {directory_path}")
            
        if not directory_path.is_dir():
            raise NotADirectoryError(f"Path is not a directory: {directory_path}")
            
        matched_files = []
        
        try:
            if recursive:
                # Use glob pattern for recursive search
                for extension in self.extensions:
                    pattern = f"**/*{extension}"
                    for file_path in directory_path.glob(pattern):
                        if file_path.is_file():
                            matched_files.append(str(file_path))
            else:
                # Only scan the immediate directory
                for item in directory_path.iterdir():
                    if item.is_file() and self._matches_extension(item.name):
                        matched_files.append(str(item))
                        
        except PermissionError as e:
            raise PermissionError(f"Permission denied accessing directory: {directory_path}") from e
            
        # Sort files for consistent output
        matched_files.sort()
        return matched_files
    
    def scan_multiple_directories(self, directory_paths: List[str], 
                                 recursive: bool = True) -> List[str]:
        """
        Scan multiple directories for matching files.
        
        Args:
            directory_paths: List of directory paths to scan
            recursive: Whether to scan subdirectories recursively
            
        Returns:
            Combined list of file paths from all directories
        """
        all_files = []
        seen_files = set()
        
        for directory_path in directory_paths:
            try:
                files = self.scan_directory(directory_path, recursive)
                # Remove duplicates while preserving order
                for file_path in files:
                    if file_path not in seen_files:
                        all_files.append(file_path)
                        seen_files.add(file_path)
            except (FileNotFoundError, PermissionError, NotADirectoryError):
                # Continue with other directories if one fails
                continue
                
        return all_files
    
    def is_valid_file(self, file_path: str) -> bool:
        """
        Check if a file has one of the target extensions.
        
        Args:
            file_path: Path to the file to check
            
        Returns:
            True if file has a matching extension, False otherwise
        """
        return self._matches_extension(file_path)
    
    def filter_files(self, file_paths: List[str]) -> List[str]:
        """
        Filter a list of file paths to only include matching extensions.
        
        Args:
            file_paths: List of file paths to filter
            
        Returns:
            Filtered list containing only files with matching extensions
        """
        return [fp for fp in file_paths if self.is_valid_file(fp)]
    
    def _matches_extension(self, file_path: str) -> bool:
        """Check if a file path matches any of the target extensions."""
        file_ext = Path(file_path).suffix.lower()
        return file_ext in self.extensions
    
    def get_file_stats(self, directory_path: str, recursive: bool = True) -> dict:
        """
        Get statistics about files in the directory.
        
        Args:
            directory_path: Directory to analyze
            recursive: Whether to include subdirectories
            
        Returns:
            Dictionary with file statistics
        """
        try:
            matched_files = self.scan_directory(directory_path, recursive)
            
            stats = {
                'total_files': len(matched_files),
                'extensions': {},
                'largest_file': None,
                'smallest_file': None,
                'total_size': 0
            }
            
            largest_size = 0
            smallest_size = float('inf')
            
            for file_path in matched_files:
                try:
                    file_size = os.path.getsize(file_path)
                    stats['total_size'] += file_size
                    
                    if file_size > largest_size:
                        largest_size = file_size
                        stats['largest_file'] = file_path
                        
                    if file_size < smallest_size:
                        smallest_size = file_size
                        stats['smallest_file'] = file_path
                    
                    ext = Path(file_path).suffix.lower()
                    stats['extensions'][ext] = stats['extensions'].get(ext, 0) + 1
                    
                except OSError:
                    continue
                    
            return stats
            
        except (FileNotFoundError, PermissionError, NotADirectoryError):
            return {'error': 'Unable to access directory'}
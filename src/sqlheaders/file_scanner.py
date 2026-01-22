"""
File scanning module for extracting content between SQL comment delimiters.
"""

import re
import os
from typing import List, Optional, Tuple
from pathlib import Path


class FileScanner:
    """Handles reading files and extracting content from SQL comments."""
    
    def __init__(self):
        """Initialize the file scanner."""
        # Regex pattern to match content between /* and */
        # Using re.DOTALL to match newlines within comments
        self.comment_pattern = re.compile(r'/\*(.*?)\*/', re.DOTALL)
    
    def read_file(self, file_path: str, encoding: str = 'utf-8') -> str:
        """
        Read the contents of a file.
        
        Args:
            file_path: Path to the file to read
            encoding: File encoding (default: utf-8)
            
        Returns:
            File contents as a string
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            PermissionError: If access to file is denied
            UnicodeDecodeError: If file encoding is incorrect
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
            
        if not file_path.is_file():
            raise IsADirectoryError(f"Path is a directory, not a file: {file_path}")
        
        try:
            with open(file_path, 'r', encoding=encoding) as file:
                return file.read()
        except UnicodeDecodeError as e:
            # Try with different common encodings
            for fallback_encoding in ['latin1', 'cp1252', 'iso-8859-1']:
                try:
                    with open(file_path, 'r', encoding=fallback_encoding) as file:
                        return file.read()
                except UnicodeDecodeError:
                    continue
            raise UnicodeDecodeError(
                f"Unable to decode file {file_path} with encoding {encoding} or common fallbacks"
            ) from e
    
    def extract_comment_content(self, file_content: str) -> List[Tuple[str, int, int]]:
        """
        Extract all content between /* and */ delimiters.
        
        Args:
            file_content: The content of the file as a string
            
        Returns:
            List of tuples containing (content, start_line, start_col) for each match
        """
        matches = []
        
        for match in self.comment_pattern.finditer(file_content):
            content = match.group(1).strip()
            
            # Calculate line and column numbers for the start of the comment
            start_pos = match.start()
            lines_before = file_content[:start_pos].count('\n')
            line_start = file_content.rfind('\n', 0, start_pos) + 1
            
            start_line = lines_before + 1  # 1-indexed
            start_col = start_pos - line_start + 1  # 1-indexed
            
            matches.append((content, start_line, start_col))
            
        return matches
    
    def extract_first_comment_content(self, file_content: str) -> Optional[Tuple[str, int, int]]:
        """
        Extract the first comment content between /* and */ delimiters.
        
        Args:
            file_content: The content of the file as a string
            
        Returns:
            Tuple of (content, start_line, start_col) for the first match, or None if no match
        """
        matches = self.extract_comment_content(file_content)
        return matches[0] if matches else None
    
    def process_file(self, file_path: str, encoding: str = 'utf-8') -> List[Tuple[str, int, int]]:
        """
        Process a file and extract all comment content.
        
        Args:
            file_path: Path to the file to process
            encoding: File encoding (default: utf-8)
            
        Returns:
            List of tuples containing (content, start_line, start_col) for each comment
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            PermissionError: If access to file is denied
            UnicodeDecodeError: If file encoding is incorrect
        """
        file_content = self.read_file(file_path, encoding)
        return self.extract_comment_content(file_content)
    
    def has_comment_content(self, file_path: str, encoding: str = 'utf-8') -> bool:
        """
        Check if a file contains any /* */ comment blocks.
        
        Args:
            file_path: Path to the file to check
            encoding: File encoding (default: utf-8)
            
        Returns:
            True if file contains comment blocks, False otherwise
        """
        try:
            file_content = self.read_file(file_path, encoding)
            return bool(self.comment_pattern.search(file_content))
        except (FileNotFoundError, PermissionError, UnicodeDecodeError):
            return False
    
    def get_file_info(self, file_path: str) -> dict:
        """
        Get information about a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Dictionary with file information
        """
        file_path = Path(file_path)
        
        try:
            stat = file_path.stat()
            
            # Try to detect encoding
            try:
                with open(file_path, 'rb') as f:
                    raw_data = f.read(1024)  # Read first 1KB
                    
                # Simple heuristic for encoding detection
                encoding_guess = 'utf-8'
                try:
                    raw_data.decode('utf-8')
                except UnicodeDecodeError:
                    encoding_guess = 'latin1'
                    
            except (PermissionError, OSError):
                encoding_guess = 'unknown'
            
            return {
                'path': str(file_path),
                'size': stat.st_size,
                'modified': stat.st_mtime,
                'extension': file_path.suffix.lower(),
                'encoding_guess': encoding_guess,
                'exists': True,
                'is_readable': os.access(file_path, os.R_OK) if hasattr(os, 'R_OK') else True
            }
            
        except (FileNotFoundError, PermissionError, OSError) as e:
            return {
                'path': str(file_path),
                'error': str(e),
                'exists': False
            }
    
    def validate_comment_syntax(self, file_content: str) -> List[Tuple[str, int, int]]:
        """
        Validate that all comment blocks are properly closed.
        
        Args:
            file_content: The content of the file as a string
            
        Returns:
            List of unclosed comment positions (content, start_line, start_col)
        """
        unclosed_comments = []
        
        # Find all /* positions
        open_pattern = re.compile(r'/\*')
        close_pattern = re.compile(r'\*/')
        
        open_positions = [(m.start(), m.end()) for m in open_pattern.finditer(file_content)]
        close_positions = [(m.start(), m.end()) for m in close_pattern.finditer(file_content)]
        
        # Simple validation - each /* should have a matching */
        if len(open_positions) != len(close_positions):
            # Find unmatched opening comments
            for open_start, open_end in open_positions:
                # Check if there's a corresponding close after this open
                found_close = False
                for close_start, close_end in close_positions:
                    if close_start > open_start:
                        found_close = True
                        break
                
                if not found_close:
                    # Calculate line and column for error reporting
                    lines_before = file_content[:open_start].count('\n')
                    line_start = file_content.rfind('\n', 0, open_start) + 1
                    
                    start_line = lines_before + 1
                    start_col = open_start - line_start + 1
                    
                    unclosed_comments.append(("Unclosed comment", start_line, start_col))
        
        return unclosed_comments
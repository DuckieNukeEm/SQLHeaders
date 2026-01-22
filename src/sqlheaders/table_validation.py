"""
Table validation module for checking SQL table references.
"""

import re
from typing import List, Set, Dict, Optional
from pathlib import Path


class TableValidator:
    """Validates that tables referenced in JSON exist in SQL content."""
    
    def __init__(self):
        """Initialize the table validator."""
        # Common SQL table reference patterns
        self.table_patterns = [
            # FROM clause variations
            r'\bFROM\s+([`\[\"]?)(\w+(?:\.\w+)?)\1(?:\s+(?:AS\s+)?\w+)?',
            # JOIN clause variations
            r'\b(?:INNER\s+|LEFT\s+|RIGHT\s+|FULL\s+|CROSS\s+)?JOIN\s+([`\[\"]?)(\w+(?:\.\w+)?)\1(?:\s+(?:AS\s+)?\w+)?',
            # INSERT INTO
            r'\bINSERT\s+INTO\s+([`\[\"]?)(\w+(?:\.\w+)?)\1',
            # UPDATE
            r'\bUPDATE\s+([`\[\"]?)(\w+(?:\.\w+)?)\1',
            # DELETE FROM
            r'\bDELETE\s+FROM\s+([`\[\"]?)(\w+(?:\.\w+)?)\1',
            # CREATE TABLE
            r'\bCREATE\s+(?:OR\s+REPLACE\s+)?(?:TEMP\s+|TEMPORARY\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([`\[\"]?)(\w+(?:\.\w+)?)\1',
            # DROP TABLE
            r'\bDROP\s+TABLE\s+(?:IF\s+EXISTS\s+)?([`\[\"]?)(\w+(?:\.\w+)?)\1',
            # ALTER TABLE
            r'\bALTER\s+TABLE\s+([`\[\"]?)(\w+(?:\.\w+)?)\1',
            # WITH (CTE) clause
            r'\bWITH\s+([`\[\"]?)(\w+(?:\.\w+)?)\1\s+AS\s*\(',
        ]
        
        # Compile patterns for better performance
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.table_patterns]
    
    def extract_table_names(self, sql_content: str) -> Set[str]:
        """
        Extract all table names referenced in SQL content.
        
        Args:
            sql_content: The SQL content to analyze
            
        Returns:
            Set of table names found in the SQL
        """
        table_names = set()
        
        # Remove SQL comments to avoid false positives
        cleaned_sql = self._remove_sql_comments(sql_content)
        
        # Extract table names using compiled patterns
        for pattern in self.compiled_patterns:
            matches = pattern.findall(cleaned_sql)
            for match in matches:
                if isinstance(match, tuple) and len(match) >= 2:
                    # Pattern returns (quote_char, table_name)
                    table_name = match[1].strip()
                else:
                    table_name = str(match).strip()
                
                if table_name:
                    # Handle schema.table format - extract just the table name
                    if '.' in table_name:
                        schema, table = table_name.rsplit('.', 1)
                        table_names.add(table.upper())
                        # Also add the full schema.table reference
                        table_names.add(table_name.upper())
                    else:
                        table_names.add(table_name.upper())
        
        return table_names
    
    def validate_tables_exist(self, required_tables: List[str], 
                             sql_content: str) -> List[str]:
        """
        Validate that all required tables exist in the SQL content.
        
        Args:
            required_tables: List of table names from JSON TABLES array
            sql_content: The SQL content to check
            
        Returns:
            List of table names that were not found in the SQL
        """
        if not required_tables:
            return []
        
        # Extract all table names from SQL
        found_tables = self.extract_table_names(sql_content)
        
        # Normalize required table names for comparison
        normalized_required = {table.strip().upper() for table in required_tables if table.strip()}
        
        # Find missing tables
        missing_tables = []
        for required_table in normalized_required:
            # Check both exact match and schema.table variations
            found = False
            for found_table in found_tables:
                if (found_table == required_table or 
                    found_table.endswith('.' + required_table)):
                    found = True
                    break
            
            if not found:
                # Find the original case version for error reporting
                original_case = next(
                    (t for t in required_tables if t.strip().upper() == required_table),
                    required_table
                )
                missing_tables.append(original_case)
        
        return missing_tables
    
    def _remove_sql_comments(self, sql_content: str) -> str:
        """
        Remove SQL comments from content to avoid false positives.
        
        Args:
            sql_content: Raw SQL content
            
        Returns:
            SQL content with comments removed
        """
        # Remove single-line comments (-- style)
        sql_content = re.sub(r'--.*$', '', sql_content, flags=re.MULTILINE)
        
        # Remove multi-line comments (/* */ style)
        # Use a more sophisticated approach to handle nested comments
        sql_content = re.sub(r'/\*.*?\*/', '', sql_content, flags=re.DOTALL)
        
        # Remove string literals to avoid matching table names in strings
        # This is a simplified approach - production code might need more robust string handling
        sql_content = re.sub(r"'[^']*'", "''", sql_content)  # Single quotes
        sql_content = re.sub(r'"[^"]*"', '""', sql_content)  # Double quotes
        
        return sql_content
    
    def get_table_usage_details(self, table_name: str, sql_content: str) -> List[Dict[str, any]]:
        """
        Get detailed information about how a table is used in SQL.
        
        Args:
            table_name: Name of the table to analyze
            sql_content: SQL content to search
            
        Returns:
            List of dictionaries with usage details
        """
        usage_details = []
        cleaned_sql = self._remove_sql_comments(sql_content)
        lines = sql_content.split('\n')
        
        # Check each pattern for this specific table
        for i, pattern in enumerate(self.compiled_patterns):
            matches = pattern.finditer(cleaned_sql)
            for match in matches:
                if len(match.groups()) >= 2:
                    found_table = match.group(2).strip().upper()
                else:
                    found_table = match.group(0).strip().upper()
                
                # Check if this match is for our target table
                target_upper = table_name.strip().upper()
                if (found_table == target_upper or 
                    found_table.endswith('.' + target_upper)):
                    
                    # Find line number
                    char_pos = match.start()
                    line_num = cleaned_sql[:char_pos].count('\n') + 1
                    
                    # Determine operation type
                    match_text = match.group(0).upper()
                    operation = self._determine_operation_type(match_text)
                    
                    usage_details.append({
                        'operation': operation,
                        'line_number': line_num,
                        'match_text': match.group(0),
                        'table_name': found_table,
                        'pattern_index': i
                    })
        
        return usage_details
    
    def _determine_operation_type(self, match_text: str) -> str:
        """Determine the type of SQL operation from the match text."""
        match_upper = match_text.upper()
        
        if 'FROM' in match_upper:
            return 'SELECT/FROM'
        elif 'JOIN' in match_upper:
            return 'JOIN'
        elif 'INSERT' in match_upper:
            return 'INSERT'
        elif 'UPDATE' in match_upper:
            return 'UPDATE'
        elif 'DELETE' in match_upper:
            return 'DELETE'
        elif 'CREATE' in match_upper:
            return 'CREATE'
        elif 'DROP' in match_upper:
            return 'DROP'
        elif 'ALTER' in match_upper:
            return 'ALTER'
        elif 'WITH' in match_upper:
            return 'CTE/WITH'
        else:
            return 'UNKNOWN'
    
    def validate_schema_qualified_tables(self, required_tables: List[str], 
                                       sql_content: str, 
                                       default_schema: str = None) -> Dict[str, List[str]]:
        """
        Validate tables with schema qualification support.
        
        Args:
            required_tables: List of table names (may include schema)
            sql_content: SQL content to validate against
            default_schema: Default schema name if not specified
            
        Returns:
            Dictionary with 'missing' and 'found' lists
        """
        found_tables = self.extract_table_names(sql_content)
        result = {'missing': [], 'found': []}
        
        for required_table in required_tables:
            table_name = required_table.strip()
            if not table_name:
                continue
                
            table_upper = table_name.upper()
            found = False
            
            # Check for exact matches
            for found_table in found_tables:
                if found_table == table_upper:
                    found = True
                    result['found'].append(table_name)
                    break
            
            # If not found and no schema specified, try with default schema
            if not found and default_schema and '.' not in table_name:
                qualified_name = f"{default_schema.upper()}.{table_upper}"
                if qualified_name in found_tables:
                    found = True
                    result['found'].append(table_name)
            
            # If still not found, check if table exists without schema qualifier
            if not found:
                for found_table in found_tables:
                    if ('.' in found_table and 
                        found_table.split('.')[-1] == table_upper):
                        found = True
                        result['found'].append(table_name)
                        break
            
            if not found:
                result['missing'].append(table_name)
        
        return result
    
    def get_validation_summary(self, required_tables: List[str], 
                             sql_content: str) -> Dict[str, any]:
        """
        Get a comprehensive validation summary.
        
        Args:
            required_tables: Tables that should be present
            sql_content: SQL content to validate
            
        Returns:
            Dictionary with validation summary
        """
        found_tables = self.extract_table_names(sql_content)
        missing_tables = self.validate_tables_exist(required_tables, sql_content)
        
        return {
            'total_required': len(required_tables),
            'total_found_in_sql': len(found_tables),
            'missing_count': len(missing_tables),
            'validation_passed': len(missing_tables) == 0,
            'required_tables': required_tables,
            'found_tables': sorted(list(found_tables)),
            'missing_tables': missing_tables
        }
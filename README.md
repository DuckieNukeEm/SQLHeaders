
```mark	
# SQL Validator

A Python package for validating SQL files by extracting and validating JSON metadata from SQL comments and checking table references.

## Features

- 🔍 **Directory Scanning**: Recursively scan directories for SQL files with configurable extensions
- 📄 **Comment Extraction**: Extract JSON content from SQL comment blocks (`/* */`)
- ✅ **JSON Validation**: Parse and validate JSON with detailed error reporting
- 🗄️ **Table Validation**: Verify that tables referenced in JSON metadata exist in the SQL content
- 📋 **Schema Validation**: Validate JSON keys against a reference schema file
- 🔧 **Git Integration**: Support for Git staged files and pre-commit hooks
- 🎯 **Flexible Configuration**: Support for multiple file formats and configuration options
- 📊 **Comprehensive Reporting**: Detailed error reports with file locations and context

## Installation

### Basic Installation
```bash
pip install sql-validator
```

### With Optional Dependencies
```bash
# For enhanced Git integration
pip install sql-validator[git]

# For enhanced SQL parsing
pip install sql-validator[sql]

# For development
pip install sql-validator[dev]

# All optional dependencies
pip install sql-validator[git,sql,dev]
```

### From Source
```bash
git clone https://github.com/your-username/sql-validator.git
cd sql-validator
pip install -e .
```

## Quick Start

### Command Line Usage

```bash
# Validate all SQL files in a directory
sql-validator --path /project/sql

# Validate specific files
sql-validator --files file1.sql file2.sql

# Validate only Git staged files
sql-validator --git-staged

# Use custom file extensions
sql-validator --path /project/sql --extensions .sql .ddl

# Validate with reference schema
sql-validator --path /project/sql --reference json.txt

# Install Git pre-commit hook
sql-validator --install-hook

# Show verbose output
sql-validator --path /project/sql --verbose
```

### Python API Usage

```python
from sql_validator import SQLValidator

# Initialize validator
validator = SQLValidator()

# Load reference schema (optional)
validator.load_reference_file('json.txt')

# Validate a directory
success = validator.validate_directory('/path/to/sql/files')

# Validate specific files
success = validator.validate_files(['file1.sql', 'file2.sql'])

# Validate Git staged files
success = validator.validate_staged_files()

# Get detailed results
if not success:
    report = validator.generate_report(verbose=True)
    print(report)
```

## SQL File Format

SQL files should contain JSON metadata within SQL comment blocks:

```sql
/*
{
  "TABLES": ["users", "orders", "products"],
  "description": "User order summary query",
  "version": "1.2",
  "author": "data-team"
}
*/

SELECT u.name, COUNT(o.id) as order_count
FROM users u
LEFT JOIN orders o ON u.id = o.user_id
GROUP BY u.id, u.name;
```

## Reference Schema File

The reference file (`json.txt`) can be in multiple formats:

### Simple List Format
```
TABLES
description
version
author
created_date
```

### JSON Array Format
```json
["TABLES", "description", "version", "author", "created_date"]
```

### JSON Schema Format
```json
{
  "TABLES": "array",
  "description": "string",
  "version": "string",
  "author": "string",
  "created_date": "string"
}
```

## Configuration

### Configuration File
Create a `config.json` file:

```json
{
  "file_extensions": [".sql", ".ddl"],
  "reference_file": "json.txt",
  "recursive_scan": true,
  "encoding": "utf-8",
  "table_validation": {
    "case_sensitive": false,
    "allow_schema_qualified": true
  },
  "error_handling": {
    "stop_on_first_error": false,
    "verbose_errors": false
  }
}
```

### Environment Variables
```bash
export SQL_VALIDATOR_CONFIG=/path/to/config.json
export SQL_VALIDATOR_REFERENCE=/path/to/json.txt
```

## Git Integration

### Install Pre-commit Hook
```bash
# Install hook with default settings
sql-validator --install-hook

# Install with custom command
sql-validator --install-hook --hook-command "sql-validator --git-staged --verbose"

# Uninstall hook
sql-validator --uninstall-hook
```

### Manual Git Hook Setup
Add to `.git/hooks/pre-commit`:

```bash
#!/bin/bash
echo "Running SQL validation..."
sql-validator --git-staged --extensions .sql

if [ $? -ne 0 ]; then
    echo "❌ SQL validation failed. Commit aborted."
    exit 1
fi

echo "✅ SQL validation passed."
exit 0
```

## Command Line Options

```
usage: sql-validator [-h] (--path PATH | --files FILES [FILES ...] | --git-staged | --install-hook | --uninstall-hook)
                     [--extensions EXTENSIONS [EXTENSIONS ...]] [--reference REFERENCE] [--config CONFIG]
                     [--recursive] [--no-recursive] [--verbose] [--quiet] [--output {text,json,summary}]
                     [--stop-on-error] [--encoding ENCODING] [--hook-command HOOK_COMMAND] [--version] [--stats]

Validate SQL files by checking JSON metadata in comments and table references

optional arguments:
  -h, --help            show this help message and exit
  --path PATH, -p PATH  Path to directory containing SQL files to validate
  --files FILES [FILES ...], -f FILES [FILES ...]
                        Specific files to validate
  --git-staged          Validate only Git staged files
  --install-hook        Install Git pre-commit hook
  --uninstall-hook      Uninstall Git pre-commit hook
  --extensions EXTENSIONS [EXTENSIONS ...], -e EXTENSIONS [EXTENSIONS ...]
                        File extensions to scan (default: .sql)
  --reference REFERENCE, -r REFERENCE
                        Path to reference file containing valid JSON keys (json.txt)
  --config CONFIG, -c CONFIG
                        Path to configuration file
  --recursive           Scan directories recursively (default: True)
  --no-recursive        Disable recursive scanning
  --verbose, -v         Enable verbose output
  --quiet, -q           Suppress all output except errors
  --output {text,json,summary}, -o {text,json,summary}
                        Output format (default: text)
  --stop-on-error       Stop validation on first error
  --encoding ENCODING   File encoding (default: utf-8)
  --hook-command HOOK_COMMAND
                        Custom command for Git hook installation
  --version             show program's version number and exit
  --stats               Show file statistics for the scanned directory
```

## Error Types

The validator detects several types of errors:

1. **File Access Errors**: Files that cannot be read or don't exist
2. **JSON Parsing Errors**: Invalid JSON syntax in comment blocks
3. **JSON Validation Errors**: JSON that doesn't match the expected structure
4. **Missing Table Errors**: Tables referenced in TABLES array but not found in SQL
5. **Configuration Errors**: Issues with configuration files or settings

## Examples

### Example 1: Basic Directory Validation
```bash
sql-validator --path ./sql_files --extensions .sql
```

### Example 2: Validate with Schema Reference
```bash
sql-validator --path ./sql_files --reference ./schema.txt --verbose
```

### Example 3: Git Integration Workflow
```bash
# Install the hook
sql-validator --install-hook

# Stage some SQL files
git add queries/user_report.sql

# Commit (validation runs automatically)
git commit -m "Add user report query"
```

### Example 4: CI/CD Integration
```bash
# In your CI pipeline
sql-validator --path ./sql --output json > validation_results.json
exit_code=$?

if [ $exit_code -ne 0 ]; then
    echo "SQL validation failed"
    cat validation_results.json
    exit 1
fi
```

## Development

### Setting up Development Environment
```bash
git clone https://github.com/your-username/sql-validator.git
cd sql-validator
pip install -e .[dev]
```

### Running Tests
```bash
pytest tests/ -v --cov=sql_validator
```

### Code Formatting
```bash
black sql_validator/
flake8 sql_validator/
mypy sql_validator/
```

## Package Structure

```
sql_validator/
├── __init__.py                 # Package initialization
├── main.py                     # Main orchestration logic
├── cli.py                      # Command-line interface
├── directory_scanner.py        # Directory and file discovery
├── file_scanner.py            # File content extraction
├── json_processor.py          # JSON parsing and validation
├── table_validator.py         # SQL table reference validation
├── config_loader.py           # Configuration management
├── error_collector.py         # Error collection and reporting
└── git_hook.py                # Git integration functionality
```

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes and add tests
4. Run the test suite: `pytest`
5. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Changelog

### Version 0.1.0
- Initial release
- Core validation functionality
- Git integration support
- Command-line interface
- Comprehensive error reporting
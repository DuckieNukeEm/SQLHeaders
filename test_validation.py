#!/usr/bin/env python3
"""
Test script to demonstrate SQL Validator functionality.
"""

import os
import sys
from pathlib import Path

# Add the package to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from sql_validator.main import SQLValidator


def test_basic_functionality():
    """Test basic validation functionality."""
    print("🧪 Testing SQL Validator...")
    print("=" * 50)
    
    # Initialize validator
    validator = SQLValidator()
    
    # Load reference file
    reference_file = "examples/json.txt"
    if Path(reference_file).exists():
        success = validator.load_reference_file(reference_file)
        print(f"✅ Reference file loaded: {success}")
    else:
        print(f"⚠️  Reference file not found: {reference_file}")
    
    # Test directory validation
    examples_dir = "examples/sample_queries"
    if Path(examples_dir).exists():
        print(f"\n🔍 Validating files in {examples_dir}...")
        success = validator.validate_directory(examples_dir)
        
        # Generate report
        report = validator.generate_report(verbose=True)
        print("\n📊 Validation Report:")
        print("-" * 30)
        print(report)
        
        # Show summary
        summary = validator.get_validation_summary()
        print(f"\n📈 Summary:")
        print(f"  - Validation passed: {summary['validation_passed']}")
        print(f"  - Total errors: {summary['total_errors']}")
        print(f"  - Reference keys loaded: {summary['reference_keys_loaded']}")
        
        if summary['errors_by_type']:
            print("  - Errors by type:")
            for error_type, count in summary['errors_by_type'].items():
                if count > 0:
                    print(f"    - {error_type}: {count}")
        
    else:
        print(f"❌ Examples directory not found: {examples_dir}")
    
    print("\n" + "=" * 50)
    print("✅ Test completed!")


def test_individual_files():
    """Test individual file validation."""
    print("\n🔬 Testing Individual Files...")
    print("=" * 50)
    
    validator = SQLValidator()
    validator.load_reference_file("examples/json.txt")
    
    test_files = [
        "examples/sample_queries/valid_query.sql",
        "examples/sample_queries/invalid_json.sql",
        "examples/sample_queries/missing_table.sql"
    ]
    
    for file_path in test_files:
        if Path(file_path).exists():
            print(f"\n📄 Testing {Path(file_path).name}:")
            validator.clear_errors()
            success = validator.validate_files([file_path])
            
            if success:
                print("  ✅ Validation passed")
            else:
                print("  ❌ Validation failed")
                errors = validator.error_collector.get_errors_by_file(file_path)
                for error in errors[:3]:  # Show first 3 errors
                    print(f"     - {error.error_type.value}: {error.message}")


if __name__ == "__main__":
    try:
        test_basic_functionality()
        test_individual_files()
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        sys.exit(1)
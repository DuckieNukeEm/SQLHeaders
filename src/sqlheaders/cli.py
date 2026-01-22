"""
Command-line interface for SQL Validator.
"""

import argparse
import sys
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

from .main import SQLValidator
from .error_collector import ErrorType


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        prog='sql-validator',
        description='Validate SQL files by checking JSON metadata in comments and table references',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  %(prog)s --path /project/sql --extensions .sql
  %(prog)s --files file1.sql file2.sql --reference schema.json
  %(prog)s --git-staged --extensions .sql,.ddl
  %(prog)s --install-hook
  %(prog)s --path /project/sql --verbose --output json
        '''
    )
    
    # Input sources (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--path', '-p',
        type=str,
        help='Path to directory containing SQL files to validate'
    )
    input_group.add_argument(
        '--files', '-f',
        nargs='+',
        help='Specific files to validate'
    )
    input_group.add_argument(
        '--git-staged',
        action='store_true',
        help='Validate only Git staged files'
    )
    input_group.add_argument(
        '--install-hook',
        action='store_true',
        help='Install Git pre-commit hook'
    )
    input_group.add_argument(
        '--uninstall-hook',
        action='store_true',
        help='Uninstall Git pre-commit hook'
    )
    
    # Configuration options
    parser.add_argument(
        '--extensions', '-e',
        nargs='+',
        default=['.sql'],
        help='File extensions to scan (default: .sql)'
    )
    parser.add_argument(
        '--reference', '-r',
        type=str,
        help='Path to reference file containing valid JSON keys (json.txt)'
    )
    parser.add_argument(
        '--config', '-c',
        type=str,
        help='Path to configuration file'
    )
    parser.add_argument(
        '--recursive',
        action='store_true',
        default=True,
        help='Scan directories recursively (default: True)'
    )
    parser.add_argument(
        '--no-recursive',
        action='store_true',
        help='Disable recursive scanning'
    )
    
    # Output options
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='Suppress all output except errors'
    )
    parser.add_argument(
        '--output', '-o',
        choices=['text', 'json', 'summary'],
        default='text',
        help='Output format (default: text)'
    )
    
    # Behavior options
    parser.add_argument(
        '--stop-on-error',
        action='store_true',
        help='Stop validation on first error'
    )
    parser.add_argument(
        '--encoding',
        type=str,
        default='utf-8',
        help='File encoding (default: utf-8)'
    )
    
    # Git hook options
    parser.add_argument(
        '--hook-command',
        type=str,
        help='Custom command for Git hook installation'
    )
    
    # Information options
    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 0.1.0'
    )
    parser.add_argument(
        '--stats',
        action='store_true',
        help='Show file statistics for the scanned directory'
    )
    
    return parser


def load_configuration(args: argparse.Namespace) -> Dict[str, Any]:
    """Load configuration from args and config file."""
    config = {
        'file_extensions': args.extensions,
        'recursive_scan': args.recursive and not args.no_recursive,
        'encoding': args.encoding,
        'error_handling': {
            'stop_on_first_error': args.stop_on_error,
            'verbose_errors': args.verbose
        }
    }
    
    # Load from config file if provided
    if args.config:
        try:
            validator = SQLValidator()
            validator.load_config_file(args.config)
            file_config = validator.config_loader.config_data
            
            # Merge configurations (command line args take precedence)
            for key, value in file_config.items():
                if key not in config:
                    config[key] = value
                    
        except Exception as e:
            print(f"Warning: Could not load config file {args.config}: {e}", file=sys.stderr)
    
    return config


def handle_install_hook(args: argparse.Namespace) -> int:
    """Handle Git hook installation."""
    validator = SQLValidator()
    
    if not validator.git_hook.is_git_repository():
        print("Error: Current directory is not a Git repository.", file=sys.stderr)
        return 1
    
    # Generate command
    if args.hook_command:
        command = args.hook_command
    else:
        # Build default command
        cmd_parts = ['sql-validator', '--git-staged']
        if args.extensions != ['.sql']:
            cmd_parts.extend(['--extensions'] + args.extensions)
        if args.reference:
            cmd_parts.extend(['--reference', args.reference])
        if args.config:
            cmd_parts.extend(['--config', args.config])
        
        command = ' '.join(cmd_parts)
    
    success = validator.install_git_hook(command)
    
    if success:
        print("✅ Git pre-commit hook installed successfully.")
        print(f"Command: {command}")
        return 0
    else:
        print("❌ Failed to install Git pre-commit hook.", file=sys.stderr)
        return 1


def handle_uninstall_hook(args: argparse.Namespace) -> int:
    """Handle Git hook uninstallation."""
    validator = SQLValidator()
    
    if not validator.git_hook.is_git_repository():
        print("Error: Current directory is not a Git repository.", file=sys.stderr)
        return 1
    
    success = validator.uninstall_git_hook()
    
    if success:
        print("✅ Git pre-commit hook uninstalled successfully.")
        return 0
    else:
        print("❌ Failed to uninstall Git pre-commit hook.", file=sys.stderr)
        return 1


def print_file_stats(validator: SQLValidator, directory_path: str) -> None:
    """Print file statistics for a directory."""
    stats = validator.get_file_stats(directory_path)
    
    if 'error' in stats:
        print(f"Error getting file stats: {stats['error']}", file=sys.stderr)
        return
    
    print("\n📊 File Statistics:")
    print(f"  Total files: {stats['total_files']}")
    print(f"  Total size: {stats['total_size']} bytes")
    
    if stats['extensions']:
        print("  Extensions:")
        for ext, count in stats['extensions'].items():
            print(f"    {ext}: {count} files")
    
    if stats['largest_file']:
        print(f"  Largest file: {Path(stats['largest_file']).name}")
    if stats['smallest_file']:
        print(f"  Smallest file: {Path(stats['smallest_file']).name}")


def format_output(validator: SQLValidator, args: argparse.Namespace) -> str:
    """Format the validation output based on the requested format."""
    if args.output == 'json':
        import json
        summary = validator.get_validation_summary()
        return json.dumps(summary, indent=2)
    elif args.output == 'summary':
        summary = validator.get_validation_summary()
        lines = [
            f"Validation: {'PASSED' if summary['validation_passed'] else 'FAILED'}",
            f"Total errors: {summary['total_errors']}",
            f"Reference keys loaded: {summary['reference_keys_loaded']}"
        ]
        
        if summary['total_errors'] > 0:
            lines.append("Errors by type:")
            for error_type, count in summary['errors_by_type'].items():
                if count > 0:
                    lines.append(f"  {error_type}: {count}")
        
        return '\n'.join(lines)
    else:
        # Default text format
        return validator.generate_report(args.verbose)


def main() -> int:
    """Main CLI entry point."""
    parser = create_parser()
    args = parser.parse_args()
    
    # Handle special commands
    if args.install_hook:
        return handle_install_hook(args)
    
    if args.uninstall_hook:
        return handle_uninstall_hook(args)
    
    # Load configuration
    config = load_configuration(args)
    
    # Initialize validator
    try:
        validator = SQLValidator(config)
    except Exception as e:
        print(f"Error initializing validator: {e}", file=sys.stderr)
        return 1
    
    # Load reference file if provided
    if args.reference:
        if not validator.load_reference_file(args.reference):
            if not args.quiet:
                print(f"Warning: Could not load reference file {args.reference}", file=sys.stderr)
    
    # Validate configuration
    config_errors = validator.validate_configuration()
    if config_errors:
        print("Configuration errors:", file=sys.stderr)
        for error in config_errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    
    # Perform validation based on input source
    validation_passed = False
    
    try:
        if args.git_staged:
            if not args.quiet:
                print("🔍 Validating Git staged files...")
            validation_passed = validator.validate_staged_files()
            
        elif args.files:
            if not args.quiet:
                print(f"🔍 Validating {len(args.files)} file(s)...")
            validation_passed = validator.validate_files(args.files)
            
        elif args.path:
            if not args.quiet:
                print(f"🔍 Validating files in {args.path}...")
            validation_passed = validator.validate_directory(args.path, args.recursive and not args.no_recursive)
            
            # Show file stats if requested
            if args.stats and not args.quiet:
                print_file_stats(validator, args.path)
        
    except KeyboardInterrupt:
        print("\n⚠️  Validation interrupted by user.", file=sys.stderr)
        return 130  # Standard exit code for SIGINT
    except Exception as e:
        print(f"Unexpected error during validation: {e}", file=sys.stderr)
        return 1
    
    # Output results
    if not args.quiet:
        output = format_output(validator, args)
        print(output)
    
    # Print summary
    if not args.quiet:
        summary = validator.get_validation_summary()
        if validation_passed and summary['validation_passed']:
            print("🎉 All validations passed!")
        else:
            error_count = summary['total_errors']
            print(f"💥 Validation failed with {error_count} error(s).")
    
    # Return appropriate exit code
    return 0 if validation_passed and not validator.error_collector.has_errors() else 1


def cli_entry_point():
    """Entry point for console script."""
    sys.exit(main())


if __name__ == '__main__':
    cli_entry_point()
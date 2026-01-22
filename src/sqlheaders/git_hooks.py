"""
Git integration module for handling staged files and pre-commit hooks.
"""

import subprocess
import os
from typing import List, Optional, Dict
from pathlib import Path


class GitHook:
    """Handles Git operations and staged file detection."""
    
    def __init__(self, repository_path: str = None):
        """
        Initialize the Git hook handler.
        
        Args:
            repository_path: Path to the Git repository (default: current directory)
        """
        self.repo_path = Path(repository_path or os.getcwd()).resolve()
    
    def is_git_repository(self) -> bool:
        """
        Check if the current directory is a Git repository.
        
        Returns:
            True if it's a Git repository, False otherwise
        """
        try:
            result = subprocess.run(
                ['git', 'rev-parse', '--git-dir'],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0
        except (subprocess.SubprocessError, FileNotFoundError):
            return False
    
    def get_staged_files(self, extensions: List[str] = None) -> List[str]:
        """
        Get list of staged files, optionally filtered by extensions.
        
        Args:
            extensions: List of file extensions to filter by (e.g., ['.sql', '.ddl'])
            
        Returns:
            List of absolute paths to staged files
        """
        if not self.is_git_repository():
            return []
        
        try:
            # Get staged files using git diff --cached --name-only
            result = subprocess.run(
                ['git', 'diff', '--cached', '--name-only', '--diff-filter=ACM'],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                return []
            
            staged_files = []
            for file_path in result.stdout.strip().split('\n'):
                if not file_path.strip():
                    continue
                
                # Convert to absolute path
                full_path = (self.repo_path / file_path).resolve()
                
                # Check if file exists (it might have been deleted)
                if not full_path.exists():
                    continue
                
                # Filter by extensions if provided
                if extensions:
                    file_ext = full_path.suffix.lower()
                    # Normalize extensions to ensure they start with '.'
                    normalized_extensions = []
                    for ext in extensions:
                        if not ext.startswith('.'):
                            ext = '.' + ext
                        normalized_extensions.append(ext.lower())
                    
                    if file_ext not in normalized_extensions:
                        continue
                
                staged_files.append(str(full_path))
            
            return staged_files
            
        except (subprocess.SubprocessError, subprocess.TimeoutExpired) as e:
            raise RuntimeError(f"Failed to get staged files: {str(e)}") from e
    
    def get_changed_files(self, base_ref: str = 'HEAD', 
                         target_ref: str = None,
                         extensions: List[str] = None) -> List[str]:
        """
        Get list of changed files between two Git references.
        
        Args:
            base_ref: Base Git reference (default: HEAD)
            target_ref: Target Git reference (default: working directory)
            extensions: List of file extensions to filter by
            
        Returns:
            List of absolute paths to changed files
        """
        if not self.is_git_repository():
            return []
        
        try:
            # Build git diff command
            cmd = ['git', 'diff', '--name-only']
            if target_ref:
                cmd.extend([base_ref, target_ref])
            else:
                cmd.append(base_ref)
            
            result = subprocess.run(
                cmd,
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                return []
            
            changed_files = []
            for file_path in result.stdout.strip().split('\n'):
                if not file_path.strip():
                    continue
                
                # Convert to absolute path
                full_path = (self.repo_path / file_path).resolve()
                
                # Check if file exists
                if not full_path.exists():
                    continue
                
                # Filter by extensions if provided
                if extensions:
                    file_ext = full_path.suffix.lower()
                    normalized_extensions = []
                    for ext in extensions:
                        if not ext.startswith('.'):
                            ext = '.' + ext
                        normalized_extensions.append(ext.lower())
                    
                    if file_ext not in normalized_extensions:
                        continue
                
                changed_files.append(str(full_path))
            
            return changed_files
            
        except (subprocess.SubprocessError, subprocess.TimeoutExpired) as e:
            raise RuntimeError(f"Failed to get changed files: {str(e)}") from e
    
    def install_pre_commit_hook(self, command: str, 
                               hook_script_path: str = None) -> bool:
        """
        Install a pre-commit hook script.
        
        Args:
            command: Command to run in the pre-commit hook
            hook_script_path: Custom path for hook script (optional)
            
        Returns:
            True if installation successful, False otherwise
        """
        if not self.is_git_repository():
            return False
        
        try:
            # Find .git directory
            result = subprocess.run(
                ['git', 'rev-parse', '--git-dir'],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                return False
            
            git_dir = Path(result.stdout.strip())
            if not git_dir.is_absolute():
                git_dir = self.repo_path / git_dir
            
            # Set up hooks directory
            hooks_dir = git_dir / 'hooks'
            hooks_dir.mkdir(exist_ok=True)
            
            # Use custom path or default pre-commit hook path
            if hook_script_path:
                hook_path = Path(hook_script_path)
            else:
                hook_path = hooks_dir / 'pre-commit'
            
            # Create the hook script
            hook_content = self._generate_pre_commit_script(command)
            
            with open(hook_path, 'w', encoding='utf-8') as f:
                f.write(hook_content)
            
            # Make hook executable
            hook_path.chmod(0o755)
            
            return True
            
        except Exception:
            return False
    
    def _generate_pre_commit_script(self, command: str) -> str:
        """Generate the pre-commit hook script content."""
        return f"""#!/bin/bash
# SQL Validator Pre-commit Hook
# Auto-generated by sql-validator package

echo "Running SQL validation on staged files..."

# Run the SQL validator
{command}

# Check exit code
if [ $? -ne 0 ]; then
    echo "❌ SQL validation failed. Commit aborted."
    echo "Please fix the validation errors and try again."
    exit 1
fi

echo "✅ SQL validation passed."
exit 0
"""
    
    def uninstall_pre_commit_hook(self) -> bool:
        """
        Remove the pre-commit hook.
        
        Returns:
            True if removal successful, False otherwise
        """
        if not self.is_git_repository():
            return False
        
        try:
            # Find .git directory
            result = subprocess.run(
                ['git', 'rev-parse', '--git-dir'],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                return False
            
            git_dir = Path(result.stdout.strip())
            if not git_dir.is_absolute():
                git_dir = self.repo_path / git_dir
            
            hook_path = git_dir / 'hooks' / 'pre-commit'
            
            if hook_path.exists():
                hook_path.unlink()
            
            return True
            
        except Exception:
            return False
    
    def has_pre_commit_hook(self) -> bool:
        """
        Check if a pre-commit hook is installed.
        
        Returns:
            True if pre-commit hook exists, False otherwise
        """
        if not self.is_git_repository():
            return False
        
        try:
            # Find .git directory
            result = subprocess.run(
                ['git', 'rev-parse', '--git-dir'],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                return False
            
            git_dir = Path(result.stdout.strip())
            if not git_dir.is_absolute():
                git_dir = self.repo_path / git_dir
            
            hook_path = git_dir / 'hooks' / 'pre-commit'
            return hook_path.exists() and hook_path.is_file()
            
        except Exception:
            return False
    
    def get_repository_info(self) -> Dict[str, str]:
        """
        Get basic information about the Git repository.
        
        Returns:
            Dictionary with repository information
        """
        info = {
            'is_git_repo': False,
            'repo_path': str(self.repo_path),
            'current_branch': '',
            'has_staged_files': False,
            'has_pre_commit_hook': False
        }
        
        if not self.is_git_repository():
            return info
        
        info['is_git_repo'] = True
        info['has_pre_commit_hook'] = self.has_pre_commit_hook()
        
        try:
            # Get current branch
            result = subprocess.run(
                ['git', 'rev-parse', '--abbrev-ref', 'HEAD'],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                info['current_branch'] = result.stdout.strip()
            
            # Check for staged files
            result = subprocess.run(
                ['git', 'diff', '--cached', '--name-only'],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                info['has_staged_files'] = bool(result.stdout.strip())
                
        except Exception:
            pass
        
        return info
    
    def validate_git_environment(self) -> List[str]:
        """
        Validate that the Git environment is properly set up.
        
        Returns:
            List of validation issues (empty if all good)
        """
        issues = []
        
        if not self.is_git_repository():
            issues.append("Current directory is not a Git repository")
            return issues
        
        try:
            # Check if git command is available
            result = subprocess.run(
                ['git', '--version'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode != 0:
                issues.append("Git command not available")
        except (subprocess.SubprocessError, FileNotFoundError):
            issues.append("Git command not found")
        
        # Check repository status
        try:
            result = subprocess.run(
                ['git', 'status', '--porcelain'],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode != 0:
                issues.append("Cannot read repository status")
        except Exception:
            issues.append("Failed to check repository status")
        
        return issues
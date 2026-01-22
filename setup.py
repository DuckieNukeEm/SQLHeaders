"""
Setup script for SQL Validator package.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the contents of README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding='utf-8') if (this_directory / "README.md").exists() else ""

setup(
    name="sql-validator",
    version="0.1.0",
    author="SQL Validator Team",
    author_email="",
    description="A Python package for validating SQL files by checking JSON metadata in comments and table references",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-username/sql-validator",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Quality Assurance",
        "Topic :: Database",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=[
        # No external dependencies - using only standard library
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=22.0.0",
            "flake8>=5.0.0",
            "mypy>=0.990",
        ],
        "git": [
            "gitpython>=3.1.0",
        ],
        "sql": [
            "sqlparse>=0.4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "sql-validator=sql_validator.cli:cli_entry_point",
        ],
    },
    include_package_data=True,
    package_data={
        "sql_validator": ["*.txt", "*.json"],
    },
    keywords="sql validation json metadata tables database",
    project_urls={
        "Bug Reports": "https://github.com/your-username/sql-validator/issues",
        "Source": "https://github.com/your-username/sql-validator",
        "Documentation": "https://github.com/your-username/sql-validator/blob/main/README.md",
    },
)
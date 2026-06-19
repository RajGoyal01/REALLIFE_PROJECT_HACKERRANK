#!/usr/bin/env python3
"""
Create code.zip submission file for HackerRank.
Includes all necessary code and the evaluation/ folder.
"""

import zipfile
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
OUTPUT_ZIP = BASE_DIR / "code.zip"

# Files to include in submission
INCLUDE_FILES = [
    "run.py",
    "run_sample.py",
    "requirements.txt",
    "README.md",
    "evaluation/__init__.py",
    "evaluation/evaluate.py",
    "evaluation/evaluation_report.md",
    "frontend/index.html",
    "frontend/styles.css",
    "frontend/app.js",
]

# Also include output.csv if it exists
OPTIONAL_FILES = [
    "output.csv",
]


def main():
    print("Creating submission zip...")
    
    with zipfile.ZipFile(OUTPUT_ZIP, 'w', zipfile.ZIP_DEFLATED) as zf:
        for filepath in INCLUDE_FILES:
            full_path = BASE_DIR / filepath
            if full_path.exists():
                zf.write(full_path, filepath)
                print(f"  Added: {filepath}")
            else:
                print(f"  WARNING: Missing: {filepath}")
        
        for filepath in OPTIONAL_FILES:
            full_path = BASE_DIR / filepath
            if full_path.exists():
                zf.write(full_path, filepath)
                print(f"  Added: {filepath}")
    
    print(f"\nSubmission created: {OUTPUT_ZIP}")
    print(f"Size: {OUTPUT_ZIP.stat().st_size / 1024:.1f} KB")


if __name__ == '__main__':
    main()

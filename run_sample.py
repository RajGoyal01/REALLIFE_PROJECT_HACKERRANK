#!/usr/bin/env python3
"""
Run the system on sample_claims.csv and evaluate against expected output.
Useful for testing and tuning before running on the actual test set.
"""

import csv
import os
import sys
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"


def create_sample_input():
    """Extract input columns from sample_claims.csv to create a temporary claims.csv."""
    sample_file = DATASET_DIR / "sample_claims.csv"
    if not sample_file.exists():
        print(f"ERROR: {sample_file} not found!")
        sys.exit(1)
    
    input_columns = ['user_id', 'image_paths', 'user_claim', 'claim_object']
    temp_claims = DATASET_DIR / "claims_backup.csv"
    actual_claims = DATASET_DIR / "claims.csv"
    
    # Backup existing claims.csv if it exists
    if actual_claims.exists():
        shutil.copy2(actual_claims, temp_claims)
    
    # Read sample and write input-only columns as claims.csv
    rows = []
    with open(sample_file, 'r', encoding='utf-8', errors='replace') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append({col: row.get(col, '') for col in input_columns})
    
    with open(actual_claims, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=input_columns)
        writer.writeheader()
        writer.writerows(rows)
    
    return temp_claims if temp_claims.exists() else None


def restore_claims(backup_path):
    """Restore original claims.csv from backup."""
    actual_claims = DATASET_DIR / "claims.csv"
    if backup_path and backup_path.exists():
        shutil.copy2(backup_path, actual_claims)
        backup_path.unlink()


def main():
    print("=" * 60)
    print("Running on SAMPLE data for evaluation")
    print("=" * 60)
    
    # Step 1: Create input from sample
    print("\n[1] Creating input from sample_claims.csv...")
    backup = create_sample_input()
    
    try:
        # Step 2: Run main processor
        print("\n[2] Running main processor...")
        import run
        run.main()
        
        # Step 3: Evaluate
        print("\n[3] Evaluating results...")
        from evaluation.evaluate import evaluate
        output_file = BASE_DIR / "output.csv"
        sample_file = DATASET_DIR / "sample_claims.csv"
        
        if output_file.exists() and sample_file.exists():
            scores, composite = evaluate(str(output_file), str(sample_file))
            print(f"\nFinal Composite Score: {composite:.4f} ({composite*100:.1f}%)")
        else:
            print("Could not find output.csv or sample_claims.csv for evaluation.")
    
    finally:
        # Step 4: Restore original claims.csv
        print("\n[4] Restoring original claims.csv...")
        restore_claims(backup)
    
    print("\nDone!")


if __name__ == '__main__':
    main()

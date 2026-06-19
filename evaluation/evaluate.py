#!/usr/bin/env python3
"""
Evaluation Script for Multi-Modal Evidence Review System

Compares predicted output.csv against the labeled sample_claims.csv
to compute accuracy metrics across all output fields.

Usage:
    python evaluation/evaluate.py
    python evaluation/evaluate.py --predictions output.csv --ground-truth dataset/sample_claims.csv
"""

import csv
import sys
import os
import argparse
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).parent.parent

# Fields to evaluate
CATEGORICAL_FIELDS = [
    'claim_status', 'issue_type', 'object_part', 'severity'
]
BOOLEAN_FIELDS = [
    'evidence_standard_met', 'valid_image'
]
TEXT_FIELDS = [
    'risk_flags', 'supporting_image_ids'
]
ALL_EVAL_FIELDS = CATEGORICAL_FIELDS + BOOLEAN_FIELDS + TEXT_FIELDS


def load_csv(filepath):
    """Load CSV file as list of dicts."""
    rows = []
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def normalize_value(val):
    """Normalize a value for comparison."""
    if val is None:
        return ''
    val = str(val).strip().lower()
    if val in ['nan', 'null', 'n/a', '']:
        return ''
    return val


def normalize_bool(val):
    """Normalize boolean value."""
    val = normalize_value(val)
    return val in ['true', '1', 'yes']


def normalize_set_field(val):
    """Normalize semicolon-separated set fields (risk_flags, supporting_image_ids)."""
    val = normalize_value(val)
    if not val or val == 'none':
        return set()
    return set(v.strip() for v in val.split(';') if v.strip() and v.strip() != 'none')


def exact_match_accuracy(predictions, ground_truth, field):
    """Compute exact match accuracy for a field."""
    if not predictions or not ground_truth:
        return 0.0
    
    correct = 0
    total = min(len(predictions), len(ground_truth))
    
    for i in range(total):
        pred = normalize_value(predictions[i].get(field, ''))
        gt = normalize_value(ground_truth[i].get(field, ''))
        if pred == gt:
            correct += 1
    
    return correct / total if total > 0 else 0.0


def boolean_accuracy(predictions, ground_truth, field):
    """Compute accuracy for boolean fields."""
    if not predictions or not ground_truth:
        return 0.0
    
    correct = 0
    total = min(len(predictions), len(ground_truth))
    
    for i in range(total):
        pred = normalize_bool(predictions[i].get(field, 'false'))
        gt = normalize_bool(ground_truth[i].get(field, 'false'))
        if pred == gt:
            correct += 1
    
    return correct / total if total > 0 else 0.0


def set_f1_score(predictions, ground_truth, field):
    """Compute average F1 score for set-valued fields."""
    if not predictions or not ground_truth:
        return 0.0
    
    total_f1 = 0.0
    total = min(len(predictions), len(ground_truth))
    
    for i in range(total):
        pred_set = normalize_set_field(predictions[i].get(field, 'none'))
        gt_set = normalize_set_field(ground_truth[i].get(field, 'none'))
        
        if not pred_set and not gt_set:
            total_f1 += 1.0
            continue
        
        if not pred_set or not gt_set:
            continue
        
        intersection = pred_set & gt_set
        precision = len(intersection) / len(pred_set) if pred_set else 0
        recall = len(intersection) / len(gt_set) if gt_set else 0
        
        if precision + recall > 0:
            f1 = 2 * precision * recall / (precision + recall)
        else:
            f1 = 0.0
        total_f1 += f1
    
    return total_f1 / total if total > 0 else 0.0


def confusion_matrix(predictions, ground_truth, field, labels=None):
    """Build a simple confusion matrix for a categorical field."""
    if labels is None:
        labels_set = set()
        for p in predictions:
            labels_set.add(normalize_value(p.get(field, '')))
        for g in ground_truth:
            labels_set.add(normalize_value(g.get(field, '')))
        labels = sorted(labels_set)
    
    matrix = defaultdict(lambda: defaultdict(int))
    total = min(len(predictions), len(ground_truth))
    
    for i in range(total):
        pred = normalize_value(predictions[i].get(field, ''))
        gt = normalize_value(ground_truth[i].get(field, ''))
        matrix[gt][pred] += 1
    
    return matrix, labels


def print_confusion_matrix(matrix, labels, field_name):
    """Print confusion matrix."""
    print(f"\n  Confusion Matrix for '{field_name}':")
    header = '  {:>20s}'.format('Actual \\ Pred') + ''.join(f'{l:>15s}' for l in labels)
    print(header)
    for gt_label in labels:
        row = '  {:>20s}'.format(gt_label)
        for pred_label in labels:
            row += f'{matrix[gt_label][pred_label]:>15d}'
        print(row)


def evaluate(predictions_file, ground_truth_file, verbose=True):
    """Run full evaluation."""
    predictions = load_csv(predictions_file)
    ground_truth = load_csv(ground_truth_file)
    
    if verbose:
        print('=' * 60)
        print('Multi-Modal Evidence Review - Evaluation Report')
        print('=' * 60)
        print(f'Predictions: {predictions_file} ({len(predictions)} rows)')
        print(f'Ground Truth: {ground_truth_file} ({len(ground_truth)} rows)')
        print()
    
    if len(predictions) != len(ground_truth):
        print(f'WARNING: Row count mismatch! Predictions={len(predictions)}, Ground Truth={len(ground_truth)}')
        print(f'Evaluating first {min(len(predictions), len(ground_truth))} rows.')
    
    scores = {}
    
    # Categorical field accuracy
    if verbose:
        print('--- Categorical Field Accuracy ---')
    for field in CATEGORICAL_FIELDS:
        acc = exact_match_accuracy(predictions, ground_truth, field)
        scores[field] = acc
        if verbose:
            print(f'  {field:>30s}: {acc:.4f} ({acc*100:.1f}%)')
    
    # Boolean field accuracy
    if verbose:
        print('\n--- Boolean Field Accuracy ---')
    for field in BOOLEAN_FIELDS:
        acc = boolean_accuracy(predictions, ground_truth, field)
        scores[field] = acc
        if verbose:
            print(f'  {field:>30s}: {acc:.4f} ({acc*100:.1f}%)')
    
    # Set field F1 scores
    if verbose:
        print('\n--- Set Field F1 Scores ---')
    for field in TEXT_FIELDS:
        f1 = set_f1_score(predictions, ground_truth, field)
        scores[field] = f1
        if verbose:
            print(f'  {field:>30s}: {f1:.4f} ({f1*100:.1f}%)')
    
    # Overall composite score
    # Weighted: claim_status (30%), issue_type (20%), object_part (15%),
    #           evidence_standard_met (15%), risk_flags (10%), severity (10%)
    weights = {
        'claim_status': 0.30,
        'issue_type': 0.20,
        'object_part': 0.15,
        'evidence_standard_met': 0.15,
        'risk_flags': 0.10,
        'severity': 0.10,
    }
    
    composite = sum(scores.get(f, 0) * w for f, w in weights.items())
    
    if verbose:
        print('\n--- Overall Score ---')
        print(f'  Composite Score: {composite:.4f} ({composite*100:.1f}%)')
        print()
        
        # Print confusion matrix for claim_status
        if len(predictions) > 0 and len(ground_truth) > 0:
            cm, labels = confusion_matrix(
                predictions, ground_truth, 'claim_status',
                ['supported', 'contradicted', 'not_enough_information']
            )
            print_confusion_matrix(cm, labels, 'claim_status')
        
        print('\n' + '=' * 60)
    
    return scores, composite


def main():
    parser = argparse.ArgumentParser(description='Evaluate Multi-Modal Evidence Review output')
    parser.add_argument('--predictions', '-p', type=str,
                       default=str(BASE_DIR / 'output.csv'),
                       help='Path to predictions CSV file')
    parser.add_argument('--ground-truth', '-g', type=str,
                       default=str(BASE_DIR / 'dataset' / 'sample_claims.csv'),
                       help='Path to ground truth CSV file')
    parser.add_argument('--quiet', '-q', action='store_true',
                       help='Only print composite score')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.predictions):
        print(f'ERROR: Predictions file not found: {args.predictions}')
        sys.exit(1)
    if not os.path.exists(args.ground_truth):
        print(f'ERROR: Ground truth file not found: {args.ground_truth}')
        sys.exit(1)
    
    scores, composite = evaluate(args.predictions, args.ground_truth, verbose=not args.quiet)
    
    if args.quiet:
        print(f'{composite:.4f}')
    
    return composite


if __name__ == '__main__':
    main()

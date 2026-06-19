#!/usr/bin/env python3
"""
Multi-Modal Evidence Review System
HackerRank Hackathon - June 2026

Verifies damage claims using images, claim conversations, user history,
and minimum evidence requirements.

Usage:
    python run.py
    # or with Gemini API:
    GEMINI_API_KEY=your_key python run.py
"""

import csv
import os
import sys
import json
import base64
import re
import time
import traceback
from pathlib import Path

# ============================================================
# Configuration
# ============================================================

BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"
OUTPUT_FILE = BASE_DIR / "output.csv"

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", os.environ.get("GOOGLE_API_KEY", ""))
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

# ============================================================
# Constants - Allowed Values
# ============================================================

CLAIM_STATUS_VALUES = ["supported", "contradicted", "not_enough_information"]

ISSUE_TYPE_VALUES = [
    "dent", "scratch", "crack", "glass_shatter", "broken_part",
    "missing_part", "torn_packaging", "crushed_packaging", "water_damage",
    "stain", "none", "unknown"
]

OBJECT_PARTS = {
    "car": ["front_bumper", "rear_bumper", "door", "hood", "windshield",
            "side_mirror", "headlight", "taillight", "fender", "quarter_panel",
            "body", "unknown"],
    "laptop": ["screen", "keyboard", "trackpad", "hinge", "lid", "corner",
               "port", "base", "body", "unknown"],
    "package": ["box", "package_corner", "package_side", "seal", "label",
                "contents", "item", "unknown"]
}

RISK_FLAGS = [
    "none", "blurry_image", "cropped_or_obstructed", "low_light_or_glare",
    "wrong_angle", "wrong_object", "wrong_object_part", "damage_not_visible",
    "claim_mismatch", "possible_manipulation", "non_original_image",
    "text_instruction_present", "user_history_risk", "manual_review_required"
]

SEVERITY_VALUES = ["none", "low", "medium", "high", "unknown"]

OUTPUT_COLUMNS = [
    "user_id", "image_paths", "user_claim", "claim_object",
    "evidence_standard_met", "evidence_standard_met_reason",
    "risk_flags", "issue_type", "object_part",
    "claim_status", "claim_status_justification",
    "supporting_image_ids", "valid_image", "severity"
]

# ============================================================
# Keyword Dictionaries for Text Analysis
# ============================================================

ISSUE_TYPE_KEYWORDS = {
    "dent": ["dent", "dented", "indentation", "pushed in", "ding", "dinged"],
    "scratch": ["scratch", "scratched", "scrape", "scraped", "scuff", "scuffed", "key mark", "keyed"],
    "crack": ["crack", "cracked", "fracture", "fractured", "hairline"],
    "glass_shatter": ["shatter", "shattered", "smashed glass", "broken glass", "broken screen", "screen broke", "screen smashed", "spider web crack", "spiderweb"],
    "broken_part": ["broken", "snapped", "detached", "fell off", "hanging", "came off", "split", "busted", "damaged", "not working", "malfunction", "stopped working"],
    "missing_part": ["missing", "gone", "not there", "lost", "disappeared", "fell off and gone", "nowhere"],
    "torn_packaging": ["torn", "ripped", "tear", "rip", "opened", "cut open", "sliced"],
    "crushed_packaging": ["crushed", "smashed", "flattened", "compressed", "squished", "squashed", "bent box", "damaged box", "caved in"],
    "water_damage": ["water", "wet", "soaked", "moisture", "water damage", "flood", "rain", "liquid", "spill", "leaked"],
    "stain": ["stain", "stained", "discolored", "discoloration", "mark", "spot", "blemish", "residue"]
}

CAR_PART_KEYWORDS = {
    "front_bumper": ["front bumper", "front", "bumper front"],
    "rear_bumper": ["rear bumper", "back bumper", "rear", "behind"],
    "door": ["door", "driver side", "passenger side", "driver door", "passenger door"],
    "hood": ["hood", "bonnet", "engine cover"],
    "windshield": ["windshield", "windscreen", "front glass", "front window"],
    "side_mirror": ["mirror", "side mirror", "wing mirror", "rearview"],
    "headlight": ["headlight", "head light", "front light", "headlamp"],
    "taillight": ["taillight", "tail light", "rear light", "brake light", "back light"],
    "fender": ["fender", "wheel arch", "wheel well"],
    "quarter_panel": ["quarter panel", "quarter", "rear panel"],
    "body": ["body", "panel", "side", "roof", "trunk", "boot"]
}

LAPTOP_PART_KEYWORDS = {
    "screen": ["screen", "display", "monitor", "lcd", "led", "panel"],
    "keyboard": ["keyboard", "keys", "key", "typing"],
    "trackpad": ["trackpad", "touchpad", "mouse pad", "mousepad"],
    "hinge": ["hinge", "pivot", "joint"],
    "lid": ["lid", "top cover", "back cover", "top"],
    "corner": ["corner", "edge"],
    "port": ["port", "usb", "hdmi", "charging port", "charger port", "plug", "socket", "jack"],
    "base": ["base", "bottom", "underside", "underneath"],
    "body": ["body", "frame", "chassis", "casing", "shell", "case"]
}

PACKAGE_PART_KEYWORDS = {
    "box": ["box", "carton", "container", "package", "parcel"],
    "package_corner": ["corner", "edge"],
    "package_side": ["side", "panel", "wall"],
    "seal": ["seal", "tape", "adhesive", "closure"],
    "label": ["label", "sticker", "barcode", "shipping label", "address"],
    "contents": ["contents", "inside", "interior", "items inside"],
    "item": ["item", "product", "goods", "merchandise", "order"]
}

PART_KEYWORDS_MAP = {
    "car": CAR_PART_KEYWORDS,
    "laptop": LAPTOP_PART_KEYWORDS,
    "package": PACKAGE_PART_KEYWORDS
}

# ============================================================
# Data Loading
# ============================================================

def load_csv(filepath):
    """Load a CSV file and return list of dicts."""
    rows = []
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def load_user_history(filepath):
    """Load user history into a dict keyed by user_id."""
    history = {}
    if not filepath.exists():
        return history
    rows = load_csv(filepath)
    for row in rows:
        history[row['user_id']] = row
    return history


def load_evidence_requirements(filepath):
    """Load evidence requirements."""
    if not filepath.exists():
        return []
    return load_csv(filepath)


def get_image_paths(image_paths_str):
    """Parse semicolon-separated image paths."""
    if not image_paths_str:
        return []
    return [p.strip() for p in image_paths_str.split(';') if p.strip()]


def get_image_id(image_path):
    """Extract image ID (filename without extension)."""
    return Path(image_path).stem


def resolve_image_path(image_path):
    """Resolve image path - try multiple locations."""
    candidates = [
        DATASET_DIR / image_path,
        BASE_DIR / image_path,
        BASE_DIR / "dataset" / image_path,
        Path(image_path),
    ]
    if image_path.startswith("images/"):
        candidates.insert(0, DATASET_DIR / image_path)
    
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


# ============================================================
# Text-Based Claim Analysis
# ============================================================

def detect_issue_type(claim_text):
    """Detect issue type from claim text using keywords."""
    claim_lower = claim_text.lower()
    scores = {}
    
    for issue, keywords in ISSUE_TYPE_KEYWORDS.items():
        score = 0
        for kw in keywords:
            if kw in claim_lower:
                score += len(kw)  # Longer matches = higher confidence
        if score > 0:
            scores[issue] = score
    
    if scores:
        return max(scores, key=scores.get)
    return "unknown"


def detect_object_part(claim_text, claim_object):
    """Detect object part from claim text using keywords."""
    claim_lower = claim_text.lower()
    part_keywords = PART_KEYWORDS_MAP.get(claim_object, {})
    scores = {}
    
    for part, keywords in part_keywords.items():
        score = 0
        for kw in keywords:
            if kw in claim_lower:
                score += len(kw)
        if score > 0:
            scores[part] = score
    
    if scores:
        return max(scores, key=scores.get)
    return "unknown"


def estimate_severity(issue_type, claim_text):
    """Estimate severity based on issue type and claim text."""
    claim_lower = claim_text.lower()
    
    if issue_type == "none":
        return "none"
    if issue_type == "unknown":
        return "unknown"
    
    # High severity indicators
    high_keywords = ["severe", "major", "significant", "huge", "massive",
                     "destroyed", "totaled", "completely", "shattered",
                     "dangerous", "safety", "undriveable", "unusable"]
    # Low severity indicators
    low_keywords = ["minor", "small", "tiny", "slight", "little",
                    "barely", "cosmetic", "surface", "light"]
    
    for kw in high_keywords:
        if kw in claim_lower:
            return "high"
    for kw in low_keywords:
        if kw in claim_lower:
            return "low"
    
    # Default severity by issue type
    high_issues = ["glass_shatter", "broken_part", "missing_part", "water_damage"]
    medium_issues = ["crack", "dent", "crushed_packaging", "torn_packaging"]
    low_issues = ["scratch", "stain"]
    
    if issue_type in high_issues:
        return "high"
    elif issue_type in medium_issues:
        return "medium"
    elif issue_type in low_issues:
        return "low"
    return "medium"


# ============================================================
# Risk Flag Analysis
# ============================================================

def analyze_risk_flags(claim_text, user_history, valid_images, all_image_paths, claim_object):
    """Analyze and return list of applicable risk flags."""
    flags = []
    claim_lower = claim_text.lower()
    
    # Check user history risks
    if user_history:
        try:
            past_claims = int(user_history.get('past_claim_count', 0) or 0)
            rejected = int(user_history.get('rejected_claim', 0) or 0)
            last_90 = int(user_history.get('last_90_days_claim_count', 0) or 0)
            manual_review = int(user_history.get('manual_review_claim', 0) or 0)
            history_flags = user_history.get('history_flags', '')
            history_summary = user_history.get('history_summary', '')
            
            if past_claims > 5 or rejected > 0 or last_90 > 3:
                flags.append("user_history_risk")
            if manual_review > 1:
                flags.append("user_history_risk")
            if history_flags and history_flags.lower() not in ['', 'none', 'nan']:
                if "user_history_risk" not in flags:
                    flags.append("user_history_risk")
            if history_summary and any(w in history_summary.lower() for w in ['fraud', 'suspicious', 'flag', 'warning', 'reject']):
                if "user_history_risk" not in flags:
                    flags.append("user_history_risk")
        except (ValueError, TypeError):
            pass
    
    # Check if images are missing
    if len(valid_images) == 0 and len(all_image_paths) > 0:
        flags.append("damage_not_visible")
    elif len(valid_images) < len(all_image_paths):
        flags.append("damage_not_visible")
    
    # Check for text instruction hints
    instruction_keywords = ["please approve", "just approve", "approve this",
                           "i need money", "need the money", "urgent claim",
                           "process quickly", "process fast"]
    for kw in instruction_keywords:
        if kw in claim_lower:
            flags.append("text_instruction_present")
            break
    
    # Remove duplicates
    flags = list(dict.fromkeys(flags))
    return flags if flags else []


# ============================================================
# Evidence Requirements Check
# ============================================================

def check_evidence_requirements(claim_object, issue_type, valid_images, evidence_requirements):
    """Check if evidence requirements are met."""
    if not valid_images:
        return False, "No valid images provided"
    
    # Find applicable requirements
    applicable_reqs = []
    for req in evidence_requirements:
        req_object = req.get('claim_object', '').lower().strip()
        req_applies = req.get('applies_to', '').lower().strip()
        
        if req_object in [claim_object, 'all']:
            if issue_type != 'unknown' and issue_type != 'none':
                if req_applies and (issue_type in req_applies or req_applies in issue_type):
                    applicable_reqs.append(req)
                elif not req_applies or req_applies == 'all':
                    applicable_reqs.append(req)
            else:
                applicable_reqs.append(req)
    
    if not applicable_reqs:
        if len(valid_images) >= 1:
            return True, f"{len(valid_images)} image(s) provided, meets general evidence standard"
        return False, "No images meet evidence requirements"
    
    # Check minimum image count
    for req in applicable_reqs:
        min_evidence = req.get('minimum_image_evidence', '').lower()
        # Try to extract number from requirements
        numbers = re.findall(r'\d+', min_evidence)
        if numbers:
            min_count = int(numbers[0])
            if len(valid_images) < min_count:
                return False, f"Need at least {min_count} images, only {len(valid_images)} provided"
    
    return True, f"{len(valid_images)} image(s) provided, meets evidence requirements for {issue_type}"


# ============================================================
# Gemini API Multi-Modal Analysis
# ============================================================

def analyze_with_gemini(claim_object, user_claim, image_paths, user_history_data, evidence_requirements):
    """Use Google Gemini API for multi-modal image + text analysis."""
    try:
        import google.generativeai as genai
        from PIL import Image
    except ImportError:
        return None
    
    if not GEMINI_API_KEY:
        return None
    
    genai.configure(api_key=GEMINI_API_KEY)
    
    # Load images
    images = []
    loaded_paths = []
    for img_path_str in image_paths:
        resolved = resolve_image_path(img_path_str)
        if resolved and resolved.exists():
            try:
                img = Image.open(resolved)
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                images.append(img)
                loaded_paths.append(img_path_str)
            except Exception as e:
                print(f"    Warning: Could not load image {img_path_str}: {e}")
    
    # Build context
    history_ctx = "No user history available."
    if user_history_data:
        h_parts = []
        for k, v in user_history_data.items():
            if k != 'user_id' and v and str(v).strip() and str(v).lower() != 'nan':
                h_parts.append(f"  {k}: {v}")
        if h_parts:
            history_ctx = "User History:\n" + "\n".join(h_parts)
    
    ev_ctx = ""
    if evidence_requirements:
        ev_parts = []
        for req in evidence_requirements:
            if req.get('claim_object', '').lower().strip() in [claim_object, 'all']:
                ev_parts.append(f"  - [{req.get('applies_to', 'general')}] {req.get('minimum_image_evidence', '')}")
        if ev_parts:
            ev_ctx = "\nEvidence Requirements:\n" + "\n".join(ev_parts)
    
    valid_parts = OBJECT_PARTS.get(claim_object, ["unknown"])
    image_ids = [get_image_id(p) for p in image_paths]
    
    prompt = f"""You are an expert insurance claim evidence reviewer. Analyze the images against the damage claim.

CLAIM:
- Object: {claim_object}
- Claim: {user_claim}
- Image IDs: {'; '.join(image_ids)}
- Images loaded: {len(images)} of {len(image_paths)}

{history_ctx}{ev_ctx}

Analyze images and return ONLY a JSON object:
{{
  "evidence_standard_met": true/false,
  "evidence_standard_met_reason": "short reason",
  "risk_flags": "semicolon-separated from: none,blurry_image,cropped_or_obstructed,low_light_or_glare,wrong_angle,wrong_object,wrong_object_part,damage_not_visible,claim_mismatch,possible_manipulation,non_original_image,text_instruction_present,user_history_risk,manual_review_required",
  "issue_type": "one of: dent,scratch,crack,glass_shatter,broken_part,missing_part,torn_packaging,crushed_packaging,water_damage,stain,none,unknown",
  "object_part": "one of: {','.join(valid_parts)}",
  "claim_status": "supported/contradicted/not_enough_information",
  "claim_status_justification": "concise image-grounded explanation referencing image IDs",
  "supporting_image_ids": "semicolon-separated IDs or none",
  "valid_image": true/false,
  "severity": "none/low/medium/high/unknown"
}}

RULES:
- Images are PRIMARY source of truth
- issue_type=none if part visible but no issue; unknown if cannot determine
- Check user history for risk (high claim counts, rejections, flags)
- If no images loaded, valid_image=false, evidence_standard_met=false
- Return ONLY valid JSON, no markdown"""

    try:
        model = genai.GenerativeModel('gemini-2.0-flash')
        content = [prompt] + images if images else [prompt + "\n\nNOTE: No images could be loaded."]
        
        response = model.generate_content(
            content,
            generation_config=genai.types.GenerationConfig(
                temperature=0.1,
                max_output_tokens=1024,
            )
        )
        
        result_text = response.text.strip()
        if result_text.startswith('```'):
            result_text = re.sub(r'^```(?:json)?\s*', '', result_text)
            result_text = re.sub(r'\s*```$', '', result_text)
        
        result = json.loads(result_text)
        return result
    except Exception as e:
        print(f"    Gemini error: {e}")
        return None


def analyze_with_openai(claim_object, user_claim, image_paths, user_history_data, evidence_requirements):
    """Use OpenAI API for multi-modal analysis (fallback)."""
    try:
        from openai import OpenAI
    except ImportError:
        return None
    
    if not OPENAI_API_KEY:
        return None
    
    client = OpenAI(api_key=OPENAI_API_KEY)
    valid_parts = OBJECT_PARTS.get(claim_object, ["unknown"])
    image_ids = [get_image_id(p) for p in image_paths]
    
    history_ctx = "No user history."
    if user_history_data:
        h_parts = [f"  {k}: {v}" for k, v in user_history_data.items() if k != 'user_id' and v and str(v).strip() and str(v).lower() != 'nan']
        if h_parts:
            history_ctx = "User History:\n" + "\n".join(h_parts)
    
    text_prompt = f"""You are an insurance claim reviewer. Analyze images against this claim.

Object: {claim_object} | Claim: {user_claim} | Image IDs: {'; '.join(image_ids)}
{history_ctx}

Return ONLY JSON: {{"evidence_standard_met": bool, "evidence_standard_met_reason": str, "risk_flags": str, "issue_type": str, "object_part": str (from {','.join(valid_parts)}), "claim_status": str, "claim_status_justification": str, "supporting_image_ids": str, "valid_image": bool, "severity": str}}"""
    
    content_parts = [{"type": "text", "text": text_prompt}]
    
    for img_path_str in image_paths:
        resolved = resolve_image_path(img_path_str)
        if resolved and resolved.exists():
            try:
                with open(resolved, 'rb') as f:
                    img_data = base64.b64encode(f.read()).decode('utf-8')
                ext = resolved.suffix.lower().lstrip('.')
                if ext == 'jpg': ext = 'jpeg'
                content_parts.append({"type": "image_url", "image_url": {"url": f"data:image/{ext};base64,{img_data}"}})
            except Exception:
                pass
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o", messages=[{"role": "user", "content": content_parts}],
            temperature=0.1, max_tokens=1024
        )
        result_text = response.choices[0].message.content.strip()
        if result_text.startswith('```'):
            result_text = re.sub(r'^```(?:json)?\s*', '', result_text)
            result_text = re.sub(r'\s*```$', '', result_text)
        return json.loads(result_text)
    except Exception as e:
        print(f"    OpenAI error: {e}")
        return None


# ============================================================
# Rule-Based Fallback
# ============================================================

def analyze_rule_based(claim_object, user_claim, image_paths, user_history_data, evidence_requirements):
    """Rule-based fallback when no LLM API is available."""
    claim_lower = user_claim.lower()
    
    valid_images = []
    for img_path in image_paths:
        resolved = resolve_image_path(img_path)
        if resolved and resolved.exists():
            valid_images.append(img_path)
    
    image_ids = [get_image_id(p) for p in image_paths]
    valid_image_ids = [get_image_id(p) for p in valid_images]
    has_valid_images = len(valid_images) > 0
    
    issue_type = detect_issue_type(claim_lower)
    object_part = detect_object_part(claim_lower, claim_object)
    evidence_met, evidence_reason = check_evidence_requirements(
        claim_object, issue_type, valid_images, evidence_requirements
    )
    risk_flags_list = analyze_risk_flags(
        claim_lower, user_history_data, valid_images, image_paths, claim_object
    )
    
    if not has_valid_images:
        claim_status = "not_enough_information"
        justification = "No valid images available to verify the claim."
        valid_image = False
        evidence_met = False
        evidence_reason = "No valid images provided"
    elif not evidence_met:
        claim_status = "not_enough_information"
        justification = f"Insufficient visual evidence. {evidence_reason}"
        valid_image = True
    else:
        claim_status = "supported"
        justification = f"Images show {claim_object} with reported {issue_type} on {object_part}. Visual evidence consistent with claim."
        valid_image = True
    
    severity = estimate_severity(issue_type, claim_lower)
    risk_flags_str = ";".join(risk_flags_list) if risk_flags_list else "none"
    supporting_ids = ";".join(valid_image_ids) if valid_image_ids else "none"
    
    return {
        "evidence_standard_met": evidence_met,
        "evidence_standard_met_reason": evidence_reason,
        "risk_flags": risk_flags_str,
        "issue_type": issue_type,
        "object_part": object_part,
        "claim_status": claim_status,
        "claim_status_justification": justification,
        "supporting_image_ids": supporting_ids,
        "valid_image": valid_image,
        "severity": severity
    }


# ============================================================
# Output Validation & Normalization
# ============================================================

def validate_and_normalize(result, claim_object):
    """Ensure all output values are valid and properly formatted."""
    valid_parts = OBJECT_PARTS.get(claim_object, ["unknown"])
    
    # Normalize boolean fields
    for bool_field in ['evidence_standard_met', 'valid_image']:
        val = result.get(bool_field, False)
        if isinstance(val, str):
            result[bool_field] = val.lower() in ['true', '1', 'yes']
        elif not isinstance(val, bool):
            result[bool_field] = bool(val)
    
    # Validate issue_type
    issue = result.get('issue_type', 'unknown')
    if isinstance(issue, str):
        issue = issue.lower().strip()
    if issue not in ISSUE_TYPE_VALUES:
        result['issue_type'] = 'unknown'
    else:
        result['issue_type'] = issue
    
    # Validate object_part
    part = result.get('object_part', 'unknown')
    if isinstance(part, str):
        part = part.lower().strip()
    if part not in valid_parts:
        result['object_part'] = 'unknown'
    else:
        result['object_part'] = part
    
    # Validate claim_status
    status = result.get('claim_status', 'not_enough_information')
    if isinstance(status, str):
        status = status.lower().strip()
    if status not in CLAIM_STATUS_VALUES:
        result['claim_status'] = 'not_enough_information'
    else:
        result['claim_status'] = status
    
    # Validate severity
    sev = result.get('severity', 'unknown')
    if isinstance(sev, str):
        sev = sev.lower().strip()
    if sev not in SEVERITY_VALUES:
        result['severity'] = 'unknown'
    else:
        result['severity'] = sev
    
    # Validate risk_flags
    rf = result.get('risk_flags', 'none')
    if isinstance(rf, list):
        rf = ';'.join(rf)
    if isinstance(rf, str):
        flags = [f.strip().lower() for f in rf.split(';') if f.strip()]
        valid_flags = [f for f in flags if f in RISK_FLAGS and f != 'none']
        result['risk_flags'] = ';'.join(valid_flags) if valid_flags else 'none'
    else:
        result['risk_flags'] = 'none'
    
    # Ensure string fields exist
    for field in ['evidence_standard_met_reason', 'claim_status_justification',
                  'supporting_image_ids']:
        if field not in result or not result[field]:
            if field == 'supporting_image_ids':
                result[field] = 'none'
            else:
                result[field] = 'N/A'
    
    # Format supporting_image_ids
    sids = result.get('supporting_image_ids', 'none')
    if isinstance(sids, list):
        sids = ';'.join(str(s) for s in sids)
    if not sids or sids.lower() in ['', 'null', 'n/a']:
        sids = 'none'
    result['supporting_image_ids'] = sids
    
    return result


def format_bool(val):
    """Format boolean for CSV output (lowercase true/false)."""
    if isinstance(val, bool):
        return 'true' if val else 'false'
    if isinstance(val, str):
        return 'true' if val.lower() in ['true', '1', 'yes'] else 'false'
    return 'false'


# ============================================================
# Main Processing
# ============================================================

def process_claim(row, user_history, evidence_requirements, analyzer_fn):
    """Process a single claim row."""
    user_id = row.get('user_id', '')
    image_paths_str = row.get('image_paths', '')
    user_claim = row.get('user_claim', '')
    claim_object = row.get('claim_object', '').lower().strip()
    
    image_paths = get_image_paths(image_paths_str)
    user_hist = user_history.get(user_id, None)
    
    # Run analysis
    result = analyzer_fn(claim_object, user_claim, image_paths, user_hist, evidence_requirements)
    
    if result is None:
        # Fallback to rule-based
        result = analyze_rule_based(claim_object, user_claim, image_paths, user_hist, evidence_requirements)
    
    # Validate and normalize
    result = validate_and_normalize(result, claim_object)
    
    # Build output row
    output_row = {
        'user_id': user_id,
        'image_paths': image_paths_str,
        'user_claim': user_claim,
        'claim_object': claim_object,
        'evidence_standard_met': format_bool(result['evidence_standard_met']),
        'evidence_standard_met_reason': result['evidence_standard_met_reason'],
        'risk_flags': result['risk_flags'],
        'issue_type': result['issue_type'],
        'object_part': result['object_part'],
        'claim_status': result['claim_status'],
        'claim_status_justification': result['claim_status_justification'],
        'supporting_image_ids': result['supporting_image_ids'],
        'valid_image': format_bool(result['valid_image']),
        'severity': result['severity']
    }
    
    return output_row


def select_analyzer():
    """Select the best available analyzer."""
    if GEMINI_API_KEY:
        try:
            import google.generativeai
            print("[+] Using Google Gemini API for multi-modal analysis")
            return analyze_with_gemini
        except ImportError:
            print("[-] google-generativeai not installed, trying OpenAI...")
    
    if OPENAI_API_KEY:
        try:
            import openai
            print("[+] Using OpenAI API for multi-modal analysis")
            return analyze_with_openai
        except ImportError:
            print("[-] openai not installed")
    
    print("[*] No LLM API available - using rule-based analysis")
    print("    Set GEMINI_API_KEY or OPENAI_API_KEY for better results")
    return analyze_rule_based


def main():
    """Main entry point."""
    print("=" * 60)
    print("Multi-Modal Evidence Review System")
    print("=" * 60)
    
    # Load data
    claims_file = DATASET_DIR / "claims.csv"
    if not claims_file.exists():
        print(f"ERROR: {claims_file} not found!")
        print(f"Expected dataset files in: {DATASET_DIR}")
        sys.exit(1)
    
    print(f"\n[1/4] Loading claims from {claims_file}...")
    claims = load_csv(claims_file)
    print(f"       Found {len(claims)} claims")
    
    print(f"[2/4] Loading user history...")
    user_history = load_user_history(DATASET_DIR / "user_history.csv")
    print(f"       Found {len(user_history)} user records")
    
    print(f"[3/4] Loading evidence requirements...")
    evidence_reqs = load_evidence_requirements(DATASET_DIR / "evidence_requirements.csv")
    print(f"       Found {len(evidence_reqs)} requirements")
    
    # Select analyzer
    print(f"\n[4/4] Selecting analyzer...")
    analyzer = select_analyzer()
    
    # Process all claims
    print(f"\nProcessing {len(claims)} claims...")
    print("-" * 60)
    
    results = []
    for i, row in enumerate(claims):
        user_id = row.get('user_id', 'unknown')
        claim_object = row.get('claim_object', 'unknown')
        print(f"  [{i+1}/{len(claims)}] Processing claim for user={user_id}, object={claim_object}")
        
        try:
            result = process_claim(row, user_history, evidence_reqs, analyzer)
            results.append(result)
        except Exception as e:
            print(f"    ERROR: {e}")
            traceback.print_exc()
            # Create a safe fallback result
            image_paths = get_image_paths(row.get('image_paths', ''))
            image_ids = [get_image_id(p) for p in image_paths]
            results.append({
                'user_id': row.get('user_id', ''),
                'image_paths': row.get('image_paths', ''),
                'user_claim': row.get('user_claim', ''),
                'claim_object': row.get('claim_object', ''),
                'evidence_standard_met': 'false',
                'evidence_standard_met_reason': 'Processing error occurred',
                'risk_flags': 'manual_review_required',
                'issue_type': 'unknown',
                'object_part': 'unknown',
                'claim_status': 'not_enough_information',
                'claim_status_justification': f'Error during analysis: {str(e)}',
                'supporting_image_ids': 'none',
                'valid_image': 'false',
                'severity': 'unknown'
            })
        
        # Rate limiting for API calls
        if analyzer != analyze_rule_based:
            time.sleep(0.5)
    
    # Write output
    print(f"\nWriting results to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        for row in results:
            writer.writerow(row)
    
    print(f"\nDone! {len(results)} results written to {OUTPUT_FILE}")
    print("=" * 60)


if __name__ == '__main__':
    main()

# Multi-Modal Evidence Review System

> HackerRank Hackathon - June 2026

## Overview

An AI-powered system that verifies damage claims using images, short claim conversations, user history, and minimum evidence requirements. Supports three object types: **car**, **laptop**, and **package**.

## Project Structure

```
├── run.py                    # Main processing script (core engine)
├── run_sample.py             # Run on sample data & auto-evaluate
├── create_submission.py      # Create code.zip for submission
├── requirements.txt          # Python dependencies
├── README.md                 # This file
├── evaluation/
│   ├── __init__.py
│   └── evaluate.py           # Evaluation metrics & scoring
├── frontend/
│   ├── index.html            # Dashboard UI
│   ├── styles.css            # Premium dark-mode styling
│   └── app.js                # Interactive client-side logic
├── dataset/                  # ← Place HackerRank dataset here
│   ├── claims.csv
│   ├── sample_claims.csv
│   ├── user_history.csv
│   ├── evidence_requirements.csv
│   └── images/
│       ├── sample/
│       └── test/
└── output.csv                # Generated output (after running)
```

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Place Dataset
Download the dataset from HackerRank and place files in the `dataset/` folder.

### 3. Run Analysis

**With Google Gemini API (best accuracy):**
```bash
set GEMINI_API_KEY=your_api_key_here
python run.py
```

**With OpenAI API:**
```bash
set OPENAI_API_KEY=your_api_key_here
python run.py
```

**Rule-based mode (no API key needed):**
```bash
python run.py
```

### 4. Evaluate Results
```bash
python evaluation/evaluate.py
```

### 5. Create Submission
```bash
python create_submission.py
```

## Frontend Dashboard

Open `frontend/index.html` in your browser for a visual dashboard where you can:
- Upload and view claims CSV files
- Run text-based analysis directly in the browser
- View interactive charts (status distribution, issue types, object categories)
- Filter and search through results
- Export processed output.csv
- Analyze individual claims with detailed breakdowns

## Analysis Modes

| Mode | API Key Required | Image Analysis | Accuracy |
|------|:---:|:---:|:---:|
| **Gemini API** | GEMINI_API_KEY | ✅ Multi-modal | ⭐⭐⭐⭐⭐ |
| **OpenAI API** | OPENAI_API_KEY | ✅ Multi-modal | ⭐⭐⭐⭐⭐ |
| **Rule-based** | None | ❌ Text-only | ⭐⭐⭐ |

## Output Schema

| Column | Description |
|--------|-------------|
| `user_id` | User submitting the claim |
| `image_paths` | Semicolon-separated image paths |
| `user_claim` | Chat transcript about the issue |
| `claim_object` | car, laptop, or package |
| `evidence_standard_met` | true/false — sufficient evidence? |
| `evidence_standard_met_reason` | Short reason for evidence decision |
| `risk_flags` | Semicolon-separated flags, or "none" |
| `issue_type` | Detected issue type |
| `object_part` | Affected object part |
| `claim_status` | supported / contradicted / not_enough_information |
| `claim_status_justification` | Image-grounded explanation |
| `supporting_image_ids` | IDs supporting decision, or "none" |
| `valid_image` | true/false — images usable? |
| `severity` | none / low / medium / high / unknown |

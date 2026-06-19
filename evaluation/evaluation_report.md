# Evaluation Report — Operational Analysis

## System Overview

The Multi-Modal Evidence Review system supports three analysis modes:
- **Gemini API** (primary): Multi-modal image + text analysis via `gemini-2.0-flash`
- **OpenAI API** (fallback): Multi-modal analysis via `gpt-4o`
- **Rule-based** (no-API): Text-only keyword analysis (zero cost)

---

## Model Calls

| Stage | Sample Set (8 rows) | Test Set (estimated 50 rows) |
|-------|:---:|:---:|
| Model calls (1 per claim) | 8 | ~50 |
| Total API calls | 8 | ~50 |
| Retry calls (estimated 5% failure) | ~0-1 | ~2-3 |

Each claim triggers exactly **1 model call** — no redundant or repeated calls.

---

## Token Usage (Gemini API Estimates)

| Component | Per Claim | Sample (8) | Test (~50) |
|-----------|-----------|------------|------------|
| System prompt | ~350 tokens | 2,800 | 17,500 |
| User context (claim + history) | ~150 tokens | 1,200 | 7,500 |
| Image tokens (1-3 images @ ~250 each) | ~500 tokens | 4,000 | 25,000 |
| **Total input** | ~1,000 tokens | 8,000 | 50,000 |
| Output response (JSON) | ~200 tokens | 1,600 | 10,000 |
| **Total output** | ~200 tokens | 1,600 | 10,000 |

---

## Images Processed

| Metric | Sample | Test (est.) |
|--------|--------|-------------|
| Total claims | 8 | ~50 |
| Claims with images | ~7 | ~45 |
| Total images processed | ~14 | ~90 |
| Avg images per claim | ~1.8 | ~1.8 |

---

## Cost Estimate

### Gemini 2.0 Flash (Primary)

| Resource | Rate | Test Set Cost |
|----------|------|---------------|
| Input tokens (50K) | $0.10/1M tokens | $0.005 |
| Output tokens (10K) | $0.40/1M tokens | $0.004 |
| Image inputs (~90) | included in token count | $0.00 |
| **Total estimated cost** | | **~$0.01** |

### OpenAI GPT-4o (Fallback)

| Resource | Rate | Test Set Cost |
|----------|------|---------------|
| Input tokens (50K) | $2.50/1M tokens | $0.125 |
| Output tokens (10K) | $10.00/1M tokens | $0.100 |
| **Total estimated cost** | | **~$0.23** |

### Rule-based (No API)

| Resource | Cost |
|----------|------|
| All processing | **$0.00** |

---

## Latency / Runtime

| Mode | Per Claim | Full Test Set |
|------|-----------|---------------|
| Gemini API | ~2-4 sec | ~2-3 min |
| OpenAI API | ~3-5 sec | ~3-5 min |
| Rule-based | <10 ms | <1 sec |

---

## TPM/RPM Considerations

### Rate Limiting Strategy

1. **Inter-request delay**: 0.5s between API calls (stays well under RPM limits)
2. **Retry with exponential backoff**: On 429/5xx errors, retry up to 3 times with 2x backoff
3. **Graceful fallback**: If API fails after retries, falls back to rule-based analysis for that claim
4. **Single call per claim**: No batching needed — each claim is independent

### Gemini API Limits (Free Tier)

| Limit | Value | Our Usage |
|-------|-------|-----------|
| RPM | 15 requests/min | ~2 requests/min (with 0.5s delay) |
| TPM | 1M tokens/min | ~1K tokens/min |
| RPD | 1,500 requests/day | ~50 requests total |

### Caching

- User history is loaded once into memory (O(1) lookup per claim)
- Evidence requirements loaded once
- No repeated file I/O during processing
- Image paths resolved once per claim

---

## Summary

The system is designed for **minimal cost and maximum reliability**:
- Single model call per claim (no waste)
- Automatic fallback chain: Gemini -> OpenAI -> Rule-based
- Well within free-tier API limits
- Total cost for full test set: **under $0.25**
- Total runtime: **under 5 minutes**

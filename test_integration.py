#!/usr/bin/env python3
"""Test the integrated server API."""
import urllib.request
import json

BASE = "http://localhost:8080"

# Test 1: Health check
print("Test 1: Health check...")
req = urllib.request.Request(f"{BASE}/api/health")
resp = urllib.request.urlopen(req)
data = json.loads(resp.read())
assert data["status"] == "ok", f"Health check failed: {data}"
print(f"  PASS: {data}")

# Test 2: Analyze claims
print("\nTest 2: Analyze claims via API...")
claims_data = {
    "claims": [
        {
            "user_id": "test_001",
            "claim_object": "car",
            "user_claim": "Front bumper has a large dent from parking lot collision",
            "image_paths": "images/test/img1.jpg;images/test/img2.jpg"
        },
        {
            "user_id": "test_002",
            "claim_object": "laptop",
            "user_claim": "Screen is completely shattered after dropping it",
            "image_paths": "images/test/img3.jpg"
        },
        {
            "user_id": "test_003",
            "claim_object": "package",
            "user_claim": "Box arrived crushed and torn open, items inside damaged",
            "image_paths": "images/test/img4.jpg;images/test/img5.jpg"
        },
        {
            "user_id": "test_004",
            "claim_object": "laptop",
            "user_claim": "Keyboard stopped working, please approve urgently",
            "image_paths": ""
        }
    ],
    "history": {
        "test_001": {
            "past_claim_count": "8",
            "rejected_claim": "1",
            "last_90_days_claim_count": "4",
            "history_flags": "frequent_claims"
        }
    }
}

body = json.dumps(claims_data).encode("utf-8")
req = urllib.request.Request(
    f"{BASE}/api/analyze",
    data=body,
    headers={"Content-Type": "application/json"}
)
resp = urllib.request.urlopen(req)
result = json.loads(resp.read())

print(f"  Returned {result['count']} results")
for r in result["results"]:
    uid = r["user_id"]
    status = r["claim_status"]
    issue = r["issue_type"]
    part = r["object_part"]
    sev = r["severity"]
    risk = r["risk_flags"]
    ev = r["evidence_standard_met"]
    print(f"  {uid}: status={status}, issue={issue}, part={part}, sev={sev}, evidence={ev}, risk={risk}")

# Validation checks
r0 = result["results"][0]
assert r0["issue_type"] == "dent", f"Expected dent, got {r0['issue_type']}"
assert r0["object_part"] == "front_bumper", f"Expected front_bumper, got {r0['object_part']}"
assert "user_history_risk" in r0["risk_flags"], f"Expected user_history_risk for test_001"

r1 = result["results"][1]
assert r1["issue_type"] == "glass_shatter", f"Expected glass_shatter, got {r1['issue_type']}"

r2 = result["results"][2]
assert r2["issue_type"] in ["crushed_packaging", "broken_part", "torn_packaging"], f"Expected packaging issue, got {r2['issue_type']}"

r3 = result["results"][3]
assert r3["claim_status"] == "not_enough_information", f"Expected not_enough_information for no-image claim"
assert "text_instruction_present" in r3["risk_flags"], f"Expected text_instruction for 'approve urgently'"

print("\n  ALL ASSERTIONS PASSED!")
print("\n" + "=" * 50)
print("  ALL TESTS PASSED - System is working correctly!")
print("=" * 50)

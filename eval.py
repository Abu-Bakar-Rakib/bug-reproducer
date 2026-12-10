"""Eval v2: 3 sample bugs + 3 FloodLens cases + 1 inconclusive case.
Run: python eval.py   (no API key needed, offline template)
FloodLens cases use the cloned repo in /tmp/floodlens-test if it
exists, otherwise they are skipped. Clone it with:
  git clone --depth 1 https://github.com/Abu-Bakar-Rakib/Flood_Lens.git /tmp/floodlens-test
"""
import os
from reproducer import reproduce_issue

CASES = [
    # (issue, repo_dir, expected_reproduced)
    ("Login fails when password has @ symbol, error 500", None, True),
    ("divide function crashes with ZeroDivisionError when b is 0", None, True),
    ("apply_discount with percent 150 gives a negative price, should be 0", None, True),
    # FloodLens: these bugs are FIXED / handled, so NOT reproduced is correct.
    ("_clean_name mangles Cox's Bazar to Cox'S Bazar", "/tmp/floodlens-test", False),
    ("add_area crashes when the district name is empty", "/tmp/floodlens-test", False),
    ("_risk flood risk thresholds are wrong", "/tmp/floodlens-test", False),
    # Unknown issue: must be inconclusive, NOT a false positive.
    ("something weird happens sometimes in the app", None, False),
]

if __name__ == "__main__":
    passed = 0
    total = 0
    for i, (issue, repo_dir, expected) in enumerate(CASES, 1):
        if repo_dir and not os.path.isdir(repo_dir):
            print(f"Case {i}: SKIP - {repo_dir} not found, clone FloodLens first")
            continue
        total += 1
        r = reproduce_issue(issue, repo_dir=repo_dir)
        # For the unknown-issue case, success = status ERROR + not reproduced
        ok = r["reproduced"] == expected
        passed += ok
        print(f"Case {i}: {'PASS' if ok else 'FAIL'} - reproduced={r['reproduced']} status={r['status']} confidence={r['confidence']}% - {issue[:60]}")
        if r.get("error_line"):
            print(f"  error: {r['error_line']}")
        if r.get("error"):
            print(f"  note: {r['error'][:120]}")
    print(f"\nEval: {passed}/{total} passed")

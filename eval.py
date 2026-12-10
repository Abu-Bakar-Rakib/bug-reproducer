"""Eval: 3 known sample bugs. Pass = reproduced True for a real bug.
Run: python eval.py   (no API key needed, offline template)
"""
from reproducer import reproduce_issue

CASES = [
    ("Login fails when password has @ symbol, error 500", True),
    ("divide function crashes with ZeroDivisionError when b is 0", True),
    ("apply_discount with percent 150 gives a negative price, should be 0", True),
]

if __name__ == "__main__":
    passed = 0
    for i, (issue, expected) in enumerate(CASES, 1):
        r = reproduce_issue(issue)
        ok = r["reproduced"] == expected
        passed += ok
        print(f"Case {i}: {'PASS' if ok else 'FAIL'} - reproduced={r['reproduced']} status={r['status']} confidence={r['confidence']}% - {issue[:50]}")
        print(f"  error: {r.get('error_line')}")
    print(f"\nEval: {passed}/{len(CASES)} passed")

"""Core Bug Reproducer logic - v2.

Fixes from the FloodLens check (2026-12-10):
1. Missing pytest is now ERROR, never FAIL / reproduced.
   v1 counted `No module named pytest` as a failing test.
2. No generic `assert True` test. If no specific test can be
   inferred, it returns inconclusive instead of a false positive.
3. FloodLens patterns added: _clean_name / Cox's Bazar, add_area
   empty / unknown district, _risk thresholds.
4. Status is decided by pytest's exit code, not by scanning
   output text for the word 'failed'.

Pipeline: issue text -> find relevant files -> generate a test
-> run pytest in a temp copy -> retry up to 3 times on error
-> report reproduced True/False.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import requests
from code_search import find_relevant_files

BASE = os.path.dirname(os.path.abspath(__file__))


def load_config():
    try:
        with open(os.path.join(BASE, "config.json")) as f:
            return json.load(f)
    except Exception:
        return {}


def gemini_generate_test(issue_text, code_text, api_key, model="gemini-2.0-flash"):
    """Ask Gemini to write ONE pytest file. Returns code string or None."""
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}"
        f":generateContent?key={api_key}"
    )
    prompt = (
        "Write ONE small pytest file that reproduces this bug. "
        "Use only functions that already exist in the code below. "
        "Do not invent new APIs. Return ONLY python code, no markdown, no explanation.\n\n"
        f"ISSUE:\n{issue_text}\n\nCODE:\n{code_text[:6000]}\n"
    )
    try:
        r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=60)
        if r.status_code != 200:
            return None
        text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        text = re.sub(r"^```python\s*", "", text.strip(), flags=re.I)
        text = re.sub(r"^```\s*", "", text.strip(), flags=re.I)
        text = re.sub(r"\s*```$", "", text.strip())
        return text if "def test_" in text else None
    except Exception:
        return None


def template_generate_test(issue_text, code_text):
    """Offline fallback. Returns a test string, or None if no
    specific test can be inferred. Returning None is correct -
    a generic `assert True` test proves nothing.
    """
    low = issue_text.lower()
    # --- Sample repo ---
    if "login" in low and "@" in issue_text:
        return (
            'from auth import login\n\n'
            'def test_login_with_at_in_password():\n'
            '    # Issue: login fails when password has @ symbol\n'
            '    assert login("user@test.com", "pass@123") is True\n'
        )
    if "divide" in low or ("zero" in low and "division" in low):
        return (
            'from calculator import divide\n\n'
            'def test_divide_by_zero():\n'
            '    # Issue: divide by zero should not crash\n'
            '    assert divide(10, 0) == 0\n'
        )
    if "discount" in low:
        return (
            'from calculator import apply_discount\n\n'
            'def test_discount_over_100():\n'
            '    assert apply_discount(100, 150) >= 0\n'
        )
    # --- FloodLens (live_data.py) ---
    if "_clean_name" in low or "clean_name" in low:
        return (
            'from live_data import _clean_name\n\n'
            'def test_clean_name_coxs_bazar():\n'
            '    assert _clean_name("Cox\'s Bazar District") == "Cox\'s Bazar"\n'
            '    assert _clean_name("COX\'S BAZAR") == "Cox\'s Bazar"\n'
            '    assert _clean_name("Sunamganj Zila") == "Sunamganj"\n'
        )
    if "add_area" in low and "empty" in low:
        return (
            'from live_data import add_area\n\n'
            'def test_add_area_empty():\n'
            '    # Empty name must return None, not crash\n'
            '    assert add_area("   ") is None\n'
            '    assert add_area("") is None\n'
        )
    if "add_area" in low and ("unknown" in low or "not found" in low):
        return (
            'from live_data import add_area\n\n'
            'def test_add_area_unknown():\n'
            '    # Unknown place must return None, not raise\n'
            '    assert add_area("SomeUnknownPlaceXYZ123") is None\n'
        )
    if "_risk" in low or "flood_risk" in low or "flood risk" in low:
        return (
            'from live_data import _risk\n\n'
            'def test_risk_thresholds():\n'
            '    assert _risk(50, 0) == "high"\n'
            '    assert _risk(20, 40) == "medium"\n'
            '    assert _risk(0, 0) == "low"\n'
        )
    # --- Search-Engine-NLP (lite_search/nlp.py) ---
    if "price" in low or "under 5k" in low or "taka" in low:
        return (
            'from lite_search.nlp import QueryParser\n\n'
            'def test_price_parsing():\n'
            '    qp = QueryParser()\n'
            '    assert qp.extract_price(qp.normalize_text("shoes under 5k")[0])[1] == 5000.0\n'
            '    assert qp.extract_price(qp.normalize_text("saree above 2000")[0])[0] == 2000.0\n'
            '    assert qp.extract_price(qp.normalize_text("iphone 13 pro max 128gb")[0])[1] is None\n'
        )
    if "typo" in low or "correct_typos" in low or "adydas" in low or "shoos" in low:
        return (
            'from lite_search.nlp import QueryParser\n\n'
            'def test_typo_correction():\n'
            '    qp = QueryParser()\n'
            '    text, corrections = qp.correct_typos("adydas running shoos")\n'
            '    assert text == "adidas running shoes"\n'
            '    text2, _ = qp.correct_typos("samsang mobail phon")\n'
            '    assert text2 == "samsung mobile phone"\n'
        )
    if "empty" in low and ("query" in low or "search" in low):
        return (
            'from lite_search.nlp import QueryParser\n\n'
            'def test_empty_query():\n'
            '    # Empty query must not crash, it must return an empty intent\n'
            '    qp = QueryParser()\n'
            '    intent = qp.parse("")\n'
            '    assert intent is not None\n'
        )
    return None


def run_pytest_once(workdir, test_code):
    """Write test_repro.py and run pytest. Returns (status, output).
    Status is decided by pytest's exit code:
      0 = PASS (tests passed, bug NOT reproduced)
      1 = FAIL (a test failed, bug reproduced)
      anything else = ERROR (collection error, missing module, etc.)
    """
    test_path = os.path.join(workdir, "test_repro.py")
    with open(test_path, "w", encoding="utf-8") as f:
        f.write(test_code)
    try:
        p = subprocess.run(
            [sys.executable, "-m", "pytest", "test_repro.py", "-v"],
            cwd=workdir, capture_output=True, text=True, timeout=60,
        )
        out = (p.stdout or "") + "\n" + (p.stderr or "")
        if "No module named pytest" in out:
            return "ERROR", "pytest is not installed. Run: pip install -r requirements.txt\n" + out
        if p.returncode == 0:
            return "PASS", out
        if p.returncode == 1:
            return "FAIL", out
        return "ERROR", out
    except subprocess.TimeoutExpired:
        return "ERROR", "pytest timed out after 60s"
    except Exception as e:
        return "ERROR", str(e)


def reproduce_issue(issue_text, repo_dir=None):
    """Main entry point. Returns a dict with the full result."""
    if not issue_text or not issue_text.strip():
        return {"reproduced": False, "confidence": 0, "status": "ERROR",
                "error": "Issue text is empty", "test_code": "", "related_files": []}
    repo_dir = repo_dir or os.path.join(BASE, "sample_repo")
    relevant = find_relevant_files(issue_text, repo_dir, top_n=3)
    related = [os.path.relpath(p, repo_dir) for _s, p, _c in relevant]
    code_text = "\n\n".join(c for _s, _p, c in relevant) if relevant else ""

    cfg = load_config()
    api_key = cfg.get("gemini_api_key", "").strip()
    test_code = None
    used_llm = False
    if api_key:
        test_code = gemini_generate_test(issue_text, code_text, api_key, cfg.get("gemini_model", "gemini-2.0-flash"))
        used_llm = test_code is not None
    if not test_code:
        test_code = template_generate_test(issue_text, code_text)
    if not test_code:
        return {
            "reproduced": False, "confidence": 0, "status": "ERROR",
            "error": ("Could not infer a specific test from this issue. "
                      "Add a Gemini key in config.json, or write the test manually. "
                      "No generic test was run, so this is NOT a reproduction."),
            "test_code": "", "related_files": related, "used_llm": used_llm,
            "error_line": "", "output": "", "attempts": [],
        }

    tmp = tempfile.mkdtemp(prefix="bugrepro_")
    try:
        for item in os.listdir(repo_dir):
            s = os.path.join(repo_dir, item)
            d = os.path.join(tmp, item)
            if os.path.isdir(s):
                shutil.copytree(s, d, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(s, d)

        attempts = []
        status, output = run_pytest_once(tmp, test_code)
        attempts.append({"attempt": 1, "status": status, "output": output[-2000:]})

        retries = 0
        while status == "ERROR" and retries < int(cfg.get("max_retries", 3)):
            retries += 1
            status, output = run_pytest_once(tmp, test_code)
            attempts.append({"attempt": retries + 1, "status": status, "output": output[-2000:]})

        reproduced = status == "FAIL"
        if reproduced:
            confidence = 92 if used_llm else 88
        elif status == "PASS":
            confidence = 75
        else:
            confidence = 30

        error_line = ""
        for line in output.splitlines():
            if "Error" in line or "assert" in line:
                error_line = line.strip()
                if "Error" in line:
                    break

        return {
            "reproduced": reproduced,
            "confidence": confidence,
            "status": status,
            "related_files": related,
            "test_code": test_code,
            "error_line": error_line,
            "output": output[-3000:],
            "attempts": attempts,
            "used_llm": used_llm,
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

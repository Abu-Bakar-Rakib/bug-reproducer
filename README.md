# Bug Reproducer

Paste a GitHub issue, get a failing test that proves the bug is real.

## What it does
1. Paste issue text, or a public GitHub issue URL
2. It finds relevant files in the repo (keyword search, no heavy embeddings)
3. It generates a pytest file - with Gemini if you add a key, otherwise with an offline template
4. It runs pytest in a temp copy of the repo (your real files are never touched)
5. It retries up to 3 times on errors, and reports: Reproduced YES/NO, confidence, test code, error line

## Run it (Windows / Antigravity / laptop)
```
python -m venv .venv
.venv\Scripts\activate        (Windows)
# source .venv/bin/activate  (Mac / Linux)
pip install -r requirements.txt
python eval.py
python app.py
```
Then open http://localhost:8000

Click a sample chip, then "Reproduce Bug". Try:
- "Login fails when password has @ symbol, error 500" -> should reproduce, ValueError in auth.py
- "divide function crashes with ZeroDivisionError when b is 0" -> should reproduce
- "apply_discount with percent 150 gives a negative price" -> should reproduce

## Add Gemini (optional, for any code, not just samples)
1. Get a free key at https://aistudio.google.com/apikey
2. Put it in `config.json` -> `"gemini_api_key": "YOUR_KEY"`
3. Restart `python app.py`. Now it will ask Gemini to write the test.

Without a key, it still works on the sample repo using the offline template.

## Files
- `app.py` - FastAPI web app, http://localhost:8000
- `reproducer.py` - core: search -> generate test -> run pytest -> retry -> report
- `code_search.py` - keyword file search
- `github_client.py` - fetch a public GitHub issue by URL
- `sample_repo/auth.py`, `sample_repo/calculator.py` - buggy demo code (do not fix, the bug is the demo)
- `frontend/` - index.html, app.js, style.css
- `eval.py` - 3 cases, run `python eval.py`, expect 3/3
- `config.json` - Gemini key + max_retries

## Next steps (Phase 2)
- Real repo clone: paste a repo URL, clone it, run the same pipeline on it
- Docker sandbox instead of a temp folder
- JavaScript / Jest support, not just Python / pytest
- Auto-fix suggestion: ask the LLM to propose a patch after reproduction

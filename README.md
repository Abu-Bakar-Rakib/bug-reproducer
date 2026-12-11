# Bug Reproducer

Paste a GitHub issue from your repo, get a failing test that proves the bug is real.

## v2 - works on real projects (2026-12-10)
- Repo URL input + auto-clone: paste any public repo `.git` URL, e.g. FloodLens
- FloodLens test cases: `_clean_name` / Cox's Bazar, `add_area` empty / unknown, `_risk`
- Fixed: missing pytest is now ERROR, never a false "reproduced"
- Fixed: no generic `assert True` test - if no specific test can be inferred, it says so instead of lying
- Eval: 7/7 (`python eval.py`)

## v3 - Search-Engine-NLP support (2026-12-10)
- Price parsing template: `QueryParser.extract_price` — shoes under 5k, saree above 2000, 128gb is not a price
- Typo correction template: `QueryParser.correct_typos` — adydas -> adidas, shoos -> shoes, samsang -> samsung
- Empty query template: `QueryParser.parse("")` must not crash
- Eval: 10/10 (`python eval.py`, needs /tmp/search-engine-test cloned for the 3 Search-Engine cases)
- Note: Search-Engine-NLP needs `pip install numpy pandas scipy` in the same venv, or its imports fail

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
- FloodLens samples (repo URL auto-filled): "_clean_name mangles Cox's Bazar" -> should say NOT reproduced, the bug is already fixed

## Use it with a real repo (v2)
Paste the repo URL in the "GitHub repo URL" box, e.g.
`https://github.com/Abu-Bakar-Rakib/Flood_Lens.git`
Then paste the issue text. It clones the repo, searches it, generates a test, and runs pytest on it.
Public repos only. For private repos, copy the files into `sample_repo/` instead.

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
- `eval.py` - 7 cases (3 sample + 3 FloodLens + 1 inconclusive), run `python eval.py`, expect 7/7
- `config.json` - Gemini key + max_retries

## Next steps (Phase 2)
- Real repo clone: paste a repo URL, clone it, run the same pipeline on it
- Docker sandbox instead of a temp folder
- JavaScript / Jest support, not just Python / pytest
- Auto-fix suggestion: ask the LLM to propose a patch after reproduction
- anyone can contribute

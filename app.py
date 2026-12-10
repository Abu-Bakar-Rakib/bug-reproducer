"""Bug Reproducer v2 - FastAPI web app. Run: python app.py -> http://localhost:8000
v2: repo_url auto-clone (public repos only), so it works on real
projects like FloodLens, not just the built-in sample repo.
"""
import os
import subprocess
import tempfile
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from github_client import fetch_issue
from reproducer import reproduce_issue

BASE = os.path.dirname(os.path.abspath(__file__))
app = FastAPI(title="Bug Reproducer")

app.mount("/static", StaticFiles(directory=os.path.join(BASE, "frontend")), name="static")


class ReproduceRequest(BaseModel):
    issue_text: str = ""
    issue_url: str = ""
    repo_url: str = ""  # NEW in v2: https://github.com/owner/repo.git


SAMPLES = [
    {"title": "Login fails with @ in password", "text": "Login fails when password has @ symbol, error 500"},
    {"title": "Divide by zero crashes", "text": "divide function crashes with ZeroDivisionError when b is 0"},
    {"title": "Discount over 100% gives negative price", "text": "apply_discount with percent 150 gives a negative price, should be 0"},
    {"title": "FloodLens: _clean_name Cox's Bazar", "text": "_clean_name mangles Cox's Bazar to Cox'S Bazar", "repo_url": "https://github.com/Abu-Bakar-Rakib/Flood_Lens.git"},
    {"title": "FloodLens: add_area empty name", "text": "add_area crashes when the district name is empty", "repo_url": "https://github.com/Abu-Bakar-Rakib/Flood_Lens.git"},
    {"title": "Search-Engine: price under 5k", "text": "price parsing fails for shoes under 5k, should cap at 5000", "repo_url": "https://github.com/Abu-Bakar-Rakib/Search-Engine-NLP.git"},
    {"title": "Search-Engine: typo adydas shoos", "text": "typo correction fails for adydas running shoos", "repo_url": "https://github.com/Abu-Bakar-Rakib/Search-Engine-NLP.git"},
]


def clone_repo(repo_url):
    """Clone a public repo to a temp dir. Returns dir path or None."""
    tmp = tempfile.mkdtemp(prefix="repo_")
    try:
        p = subprocess.run(["git", "clone", "--depth", "1", repo_url.strip(), tmp],
                           capture_output=True, text=True, timeout=120)
        if p.returncode != 0:
            return None
        return tmp
    except Exception:
        return None



@app.get("/")
def index():
    return FileResponse(os.path.join(BASE, "frontend", "index.html"))


@app.get("/health")
def health():
    return {"status": "ok", "service": "bug-reproducer"}


@app.get("/api/samples")
def samples():
    return {"samples": SAMPLES}


@app.post("/api/reproduce")
def reproduce(req: ReproduceRequest):
    issue_text = req.issue_text.strip()
    if req.issue_url.strip() and not issue_text:
        fetched = fetch_issue(req.issue_url.strip())
        if "error" in fetched:
            return {"reproduced": False, "confidence": 0, "status": "ERROR", "error": fetched["error"]}
        issue_text = f"{fetched['title']}\n\n{fetched['body']}"
    repo_dir = None
    if req.repo_url.strip():
        repo_dir = clone_repo(req.repo_url.strip())
        if repo_dir is None:
            return {"reproduced": False, "confidence": 0, "status": "ERROR",
                    "error": f"Could not clone repo: {req.repo_url}. Use a public repo URL ending in .git, or leave it empty to use the sample repo."}
    result = reproduce_issue(issue_text, repo_dir=repo_dir)
    result["repo_used"] = req.repo_url.strip() or "sample_repo (built-in)"
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

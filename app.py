"""Bug Reproducer - FastAPI web app. Run: python app.py -> http://localhost:8000"""
import os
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


SAMPLES = [
    {"title": "Login fails with @ in password", "text": "Login fails when password has @ symbol, error 500"},
    {"title": "Divide by zero crashes", "text": "divide function crashes with ZeroDivisionError when b is 0"},
    {"title": "Discount over 100% gives negative price", "text": "apply_discount with percent 150 gives a negative price, should be 0"},
]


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
            return {"reproduced": False, "confidence": 0, "error": fetched["error"]}
        issue_text = f"{fetched['title']}\n\n{fetched['body']}"
    result = reproduce_issue(issue_text)
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

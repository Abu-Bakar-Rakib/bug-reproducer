"""Simple code search - no embeddings, no heavy deps.
Scores files by keyword overlap with the issue text.
This keeps the project runnable on a weak laptop.
"""
import os
import re

STOPWORDS = {
    "the", "a", "an", "and", "or", "when", "with", "fails", "fail",
    "error", "bug", "issue", "please", "help", "this", "that",
}


def keywords(text):
    words = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", text.lower())
    return [w for w in words if w not in STOPWORDS and len(w) > 2]


def find_relevant_files(issue_text, repo_dir, top_n=3):
    kws = set(keywords(issue_text))
    scored = []
    for root, _dirs, files in os.walk(repo_dir):
        # skip hidden / cache dirs
        if "__pycache__" in root or ".git" in root:
            continue
        for name in files:
            if not name.endswith(".py"):
                continue
            path = os.path.join(root, name)
            try:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except OSError:
                continue
            low = content.lower()
            score = sum(1 for k in kws if k in low)
            # bonus if a function name from the issue appears
            scored.append((score, path, content))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_n]

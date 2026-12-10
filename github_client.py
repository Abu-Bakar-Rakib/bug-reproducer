"""GitHub helper - public repos only, no auth needed for reading issues.
For a private repo, paste the issue text manually instead.
"""
import requests


def fetch_issue(issue_url):
    """issue_url like https://github.com/owner/repo/issues/123
    Returns {'title': ..., 'body': ..., 'repo': 'owner/repo'} or {'error': ...}
    """
    try:
        parts = issue_url.strip().rstrip("/").split("/")
        # .../owner/repo/issues/123
        owner, repo, number = parts[-4], parts[-3], parts[-1]
        api = f"https://api.github.com/repos/{owner}/{repo}/issues/{number}"
        r = requests.get(api, timeout=15, headers={"Accept": "application/vnd.github+json"})
        if r.status_code != 200:
            return {"error": f"GitHub API returned {r.status_code}: {r.text[:200]}"}
        d = r.json()
        return {"title": d.get("title", ""), "body": d.get("body", "") or "",
                "repo": f"{owner}/{repo}"}
    except Exception as e:
        return {"error": str(e)}

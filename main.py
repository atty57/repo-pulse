"""
repo-pulse — a minimal GitHub API integration.

A small FastAPI service that calls the GitHub REST API to summarize recent
pull-request activity for any repository. Built to satisfy the GitHub Developer
Program requirement of "an integration in production or development using the
GitHub API."

Run:
    export GITHUB_TOKEN=...        # optional for public repos, required for private / higher rate limits
    uvicorn main:app --reload

Then open http://127.0.0.1:8000/docs
"""

import os
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI, HTTPException

GITHUB_API = "https://api.github.com"
TOKEN = os.getenv("GITHUB_TOKEN")

app = FastAPI(
    title="repo-pulse",
    description="A GitHub API integration that reports repository pull-request activity.",
    version="0.1.0",
)


def _headers() -> dict[str, str]:
    # GitHub requires a User-Agent on every request; a token lifts the rate limit
    # from 60/hr (unauthenticated) to 5,000/hr.
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "repo-pulse",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    return headers


def _hours_between(start: str, end: str) -> float:
    a = datetime.fromisoformat(start.replace("Z", "+00:00"))
    b = datetime.fromisoformat(end.replace("Z", "+00:00"))
    return (b - a).total_seconds() / 3600


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "authenticated": str(bool(TOKEN))}


@app.get("/repos/{owner}/{repo}/pulse")
async def repo_pulse(owner: str, repo: str, sample: int = 20) -> dict:
    """Summarize recent pull-request activity for a repository.

    `sample` is how many recently-updated PRs to inspect (max 100).
    """
    sample = max(1, min(sample, 100))
    async with httpx.AsyncClient(base_url=GITHUB_API, headers=_headers(), timeout=15) as client:
        repo_resp = await client.get(f"/repos/{owner}/{repo}")
        if repo_resp.status_code == 404:
            raise HTTPException(status_code=404, detail=f"Repository {owner}/{repo} not found")
        if repo_resp.status_code == 403:
            raise HTTPException(status_code=429, detail="GitHub rate limit hit — set GITHUB_TOKEN")
        repo_resp.raise_for_status()
        repo_data = repo_resp.json()

        prs_resp = await client.get(
            f"/repos/{owner}/{repo}/pulls",
            params={"state": "all", "per_page": sample, "sort": "updated", "direction": "desc"},
        )
        prs_resp.raise_for_status()
        prs = prs_resp.json()

    merged = [p for p in prs if p.get("merged_at")]
    merge_hours = [_hours_between(p["created_at"], p["merged_at"]) for p in merged]
    avg_merge_hours = round(sum(merge_hours) / len(merge_hours), 1) if merge_hours else None

    return {
        "repo": repo_data["full_name"],
        "stars": repo_data["stargazers_count"],
        # Note: GitHub's open_issues_count includes open PRs as well as issues.
        "open_issues_and_prs": repo_data["open_issues_count"],
        "sampled_prs": len(prs),
        "open_prs": len([p for p in prs if p["state"] == "open"]),
        "merged_prs": len(merged),
        "avg_hours_to_merge": avg_merge_hours,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

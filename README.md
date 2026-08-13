# repo-pulse

A minimal integration built on the **GitHub REST API**. It's a small FastAPI
service that, given any repository, reports recent pull-request activity:
open vs. merged PRs in the sample, and the average time-to-merge.

It exists as a clean, real example of a tool that consumes the GitHub API —
suitable as the "integration in production or development using the GitHub API"
that the [GitHub Developer Program](https://docs.github.com/en/integrations/concepts/github-developer-program)
asks members to have.

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env        # then paste a token into .env (optional for public repos)
export GITHUB_TOKEN=$(grep -v '^#' .env | cut -d= -f2)   # or use python-dotenv
uvicorn main:app --reload
```

Open the interactive docs at http://127.0.0.1:8000/docs

## Endpoints

| Method | Path                            | Description                              |
|--------|---------------------------------|------------------------------------------|
| GET    | `/health`                       | Liveness check.                          |
| GET    | `/repos/{owner}/{repo}/pulse`   | PR-activity summary. Optional `?sample=` (1–100). |

Example:

```bash
curl "http://127.0.0.1:8000/repos/fastapi/fastapi/pulse?sample=30"
```

## How it uses the GitHub API

- Calls `GET /repos/{owner}/{repo}` and `GET /repos/{owner}/{repo}/pulls`.
- Sends the required `User-Agent` header and pins `X-GitHub-Api-Version`.
- Authenticates with a bearer token when `GITHUB_TOKEN` is set (5,000 req/hr vs. 60 unauthenticated).
- Uses async `httpx` so a single client handles both calls per request.

## Support

Contact: atharvavichare57@gmail.com  <!-- the Developer Program requires a public support address -->

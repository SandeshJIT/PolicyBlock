# PolicyBlock

When a new immigration policy notice arrives, PolicyBlock shows an admin who it affects, who it doesn't, and whose records are too incomplete to tell, with the reason for each person.

Synthetic data only. Not legal advice.

## How it works

1. **Paste a policy.** Gemini drafts structured rules, each with the quote it came from. Wording with two readings (like "in the US for two years") is flagged as ambiguous.
2. **Review.** Clear conditions are approved automatically; the admin picks a reading for each ambiguous one and approves it.
3. **Run.** A rule engine (code, not the AI) checks 18 synthetic profiles and returns **affected**, **not affected** or **can't tell** for each, with a trace. Missing records give "can't tell", never a guess.

## Quick start

Needs [uv](https://docs.astral.sh/uv/) and Node.js 22.12+.

```bash
cd backend && uv sync && uv run uvicorn api.main:app --reload
```

```bash
cd frontend && npm install && npm run dev
```

Open http://localhost:5173. API docs are at http://127.0.0.1:8000/docs.

The two real sample policies are cached, so the demo works without an API key. For live extraction, copy `backend/.env.example` to `backend/.env` and add a free [Gemini key](https://aistudio.google.com/apikey).

Tests:

```bash
cd backend && uv run pytest
```

## Live demo

https://policyblock.onrender.com (free Render service: it sleeps when idle, so the first visit takes about a minute).

Recorded walkthrough (Loom): https://www.loom.com/share/656cdbb624164d75b15a54a962babc11

<details>
<summary>Deploy settings</summary>

One Render **Web Service** from this repo, with Root Directory left empty. The build makes the React app, and FastAPI serves both the dashboard and the API.

| Setting | Value |
|---|---|
| Build command | `pip install uv && cd backend && uv sync --locked --no-dev && cd ../frontend && npm ci && npm run build` |
| Start command | `cd backend && .venv/bin/uvicorn api.main:app --host 0.0.0.0 --port $PORT` |
| Health check path | `/api/health` |
| Environment | `UV_PYTHON_DOWNLOADS=never`, and optionally `GEMINI_API_KEY` |

</details>

## Sample inputs and outputs

| Input | Output |
|---|---|
| **OPT verification notice** (representative) | "Two years" is flagged as ambiguous. Since last entry: 4 affected, 11 not, 3 can't tell. Total across stays: 8 · 7 · 3. Both match the [intended outcomes](backend/data/README.md). |
| **Long-stay status review** (harder) | Two "or" groups and an exception, nothing ambiguous: 1 affected, 16 not, 1 can't tell. |
| **Newsletter** (invalid) | Rejected as not a policy (422). Needs a key, since rejections aren't cached. |

Policies are in `backend/data/policies/`, profiles in `backend/data/profiles.json`. They are short and synthetic on purpose, so every outcome can be checked by hand.

## Scope

- **Built:** AI extraction (quotes, ambiguity flags, unmapped requirements, rejection of non-policies, cache), approval enforced in UI and API, three-valued rule engine, results dashboard with per-person trace, Render deploy. 138 backend tests.
- **Simplified:** profiles from a JSON file, runs kept in memory, paste only (no upload), no login.
- **Deferred:** alerts, quote verification, auto-repair of bad AI output, extraction eval.

## Time and AI use

About **3 h 44 min** of active build time, measured from the session log with breaks over 10 minutes left out. Upfront planning and Jira setup (about 35 min) is not counted.

- **Claude Code** built it story by story (Jira, one branch and PR each). Backend was test-first and I reviewed every change; frontend was more AI-written and checked by hand in a browser preview.
- **Gemini** only drafts rules. Its output is validated, every condition needs a quote, it can't approve itself, and the verdicts come from code.

<details>
<summary>Time per part</summary>

| Part | Active time |
|---|---|
| Data: profile model, sample policy, 18 profiles | 0:32 |
| Engine: logic, facts, rule model, operators, batch run | 1:35 |
| AI extraction: prompt, Gemini client, retry, cache | 0:31 |
| API endpoints | 0:20 |
| Dashboard: draft, review, results, trace | 0:46 |
| **Total** | **3:44** |

</details>

<details>
<summary>API</summary>

| Endpoint | Does |
|---|---|
| `GET /api/samples` | Sample policies |
| `POST /api/extract` `{text}` | Drafts a rule: `{rule, unmapped, source}` |
| `POST /api/evaluate` `{rule}` | Checks every profile against an approved rule, returns the run |
| `GET /api/runs/{id}` | A saved run |

Errors: 422 for a non-policy, text over 20,000 characters, or unapproved conditions; 429 for Gemini's rate limit; 502 for other model failures, such as a missing key.

</details>

<details>
<summary>Design notes</summary>

- The engine knows a few **facts** about a profile on a date (status, years in the US two ways, petitions). Their plain-English descriptions are what the prompt shows Gemini, so adding a fact also teaches the model about it.
- A **rule** is "applies if" groups and "except if" groups. Groups are joined by OR, conditions inside a group by AND.
- **Three-valued logic:** a missing record is "unknown", not false, so a person is "can't tell" only when the missing data could change the answer.
- Drafts are **cached** by a hash of the model and the full prompt, so any change to the policy or prompt makes a new call.

```
backend/   api/ (FastAPI) · core/ (facts, rules, engine) · ai/ (Gemini, prompt) · data/ · tests/
frontend/  Vite + React, plain CSS
```

</details>

## Future scope

1. **More rules:** more facts (employment, address, program dates) and rule shapes such as date windows and counts.
2. **Roles and profiles:** role-based access control (RBAC), plus creating, editing and viewing profiles in the app.
3. **PDF upload** for policy documents.
4. **Chat or voice assistant** to discuss a specific policy or person, answering from the rule, the trace and the quotes.
5. **Alerts:** automated emails or calls to affected people, and to people whose records are missing data, with an admin approving each batch.
6. **Policy changes:** when a policy is updated, show what changed and who moved between affected and not affected.
7. **Automatic re-checks:** re-run when records change, so "can't tell" people get a verdict once their missing data arrives.
8. **Audit trail:** who approved which reading and when, exportable for compliance.

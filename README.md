# PolicyBlock

Case study prototype. When a new immigration policy notice arrives, PolicyBlock tells an admin who it affects, who it doesn't, and whose records are too incomplete to tell, and shows why for each person.

Synthetic data only. Not legal advice.

## The problem

A school or employer that sponsors visa holders gets policy notices written in prose. Someone has to read each one, work out which conditions it sets, and check every person's records against them. That is slow, easy to get wrong, and hard to audit afterwards. Two things make it hard to automate:

- **The wording can be ambiguous.** "In the US for two years" can mean two continuous years since the last entry, or two years added up across all stays. The two readings give different answers for the same person.
- **Records have gaps.** If a person's entry and exit dates were never recorded, the honest answer is "can't tell", not a guess.

## The workflow

1. **Paste a policy**, or pick a sample.
2. **The AI drafts structured rules.** Gemini turns the text into conditions. Every condition carries the verbatim quote it came from. Wording with more than one reading is flagged as ambiguous, with the candidate readings. Requirements that can't be checked from the available facts are listed as "unmapped" instead of being dropped.
3. **The admin reviews.** Clear conditions are approved automatically. Each ambiguous condition needs the admin to pick a reading and approve it. The run button stays disabled until they do, and the API refuses unapproved rules too.
4. **Code, not the AI, checks every person.** A deterministic rule engine evaluates the approved rule against 18 synthetic profiles using three-valued logic (true, false, unknown). Each person gets **affected**, **not affected** or **can't tell**, plus a trace of every condition with their actual value and the policy quote.

The AI only drafts. A human approves anything uncertain, and the verdicts come from code that can be tested.

## Requirements

- [uv](https://docs.astral.sh/uv/) (it fetches Python 3.11+ if needed)
- Node.js 20+ and npm
- Optional: a free [Gemini API key](https://aistudio.google.com/apikey). Without one, the two cached sample policies still work end to end (see [Sample data](#sample-data)).

## Setup

```bash
cd backend && uv sync
```

```bash
cd frontend && npm install
```

For live AI extraction, copy the example key file and put your key in the copy, which git ignores:

```bash
cd backend && cp .env.example .env
```

Then set `GEMINI_API_KEY=` in `backend/.env`. The model defaults to `gemini-3.5-flash-lite`; set `GEMINI_MODEL` to use another.

## Run

Backend (terminal 1):

```bash
cd backend && uv run uvicorn api.main:app --reload
```

The API is at http://127.0.0.1:8000, with interactive docs at http://127.0.0.1:8000/docs.

Frontend (terminal 2):

```bash
cd frontend && npm run dev
```

Open http://localhost:5173. The Vite dev server forwards `/api` requests to the backend.

## Test

```bash
cd backend && uv run pytest
```

136 tests cover the logic, facts, rule model, operators, engine, extraction (with a fake model, so no key or network is needed) and the API.

```bash
cd frontend && npm run lint && npm run build
```

## Sample data

| Data | Where |
|---|---|
| 18 synthetic profiles (status history, entries and exits, petitions) | `backend/data/profiles.json` |
| Intended outcome for each profile, with the reason | [`backend/data/README.md`](backend/data/README.md) |
| 3 sample inputs (short, synthetic policy notices) | `backend/data/policies/` |
| Cached Gemini drafts for the two real policies | `backend/data/cache/` |
| Hand-written expected rule for the main policy | `backend/data/expected_rules/` |

Real policy notices are much longer. These are short on purpose, so each one exercises a specific case and its expected output can be checked by hand.

| Sample input | What it shows | Needs a key? |
|---|---|---|
| One-Time Employment Verification for Students on OPT | The representative case: an ambiguous condition, an exception, and missing records | No (cached) |
| Status Review for Long-Term Students and Denied Work Petitions | Two ways to qualify ("or"), an exception, and an unmapped requirement | No (cached) |
| International Student Center Newsletter | Invalid input: not a policy, so it is rejected | Yes (rejections aren't cached) |

## Example inputs and outputs

### 1. Representative case: the OPT verification notice

**Drafted rule** (from the cached Gemini reply):

| Part | Condition | Quote (shortened) |
|---|---|---|
| Applies if | status on the effective date is F-1 OPT or F-1 STEM OPT | "OPT participant" means a student who currently holds F-1 OPT status… |
| and | years in the US ≥ 2, **ambiguous**: since last entry, or total across all stays | …has been in the United States for two years… |
| Except if | has an I-129 petition that is pending or approved | This notice does not apply to a student who has a Form I-129 petition… |

Effective 2027-03-01, deadline 2027-06-30, action "Submit an employment verification to your Designated School Official". One requirement (OPT that ended before the effective date) is listed as unmapped.

**Output** depends on the reading the admin approves:

| Reading approved | Affected | Not affected | Can't tell |
|---|---|---|---|
| Since last entry (continuous) | 4 (P01–P04) | 11 (P05–P11, P15–P18) | 3 (P12–P14) |
| Total across all stays | 8 (P01–P04, P15–P18) | 7 (P05–P11) | 3 (P12–P14) |

Both match the intended outcomes in [`backend/data/README.md`](backend/data/README.md). For example, P05 is not affected because their status on the effective date is H-1B, P09 is not affected because the I-129 exception applies, and P12 is "can't tell" because their entries and exits were never recorded.

### 2. A harder policy: the long-stay status review

The draft has two groups joined by "or": F-1 **and** at least 5 years in total, **or** F-1 OPT **and** a denied I-129. Holders of a pending or approved I-140 are excepted. The policy says "counting all of their stays together", so nothing is ambiguous and the run needs no approval. Output: 1 affected, 16 not affected, 1 can't tell. Each "not affected" reason names the first unmet condition in each group.

### 3. Invalid input: the newsletter

`POST /api/extract` returns **422** with the model's reason (an informational newsletter, not a policy), and the dashboard shows it as an error. Nothing is drafted or cached.

Other inputs are refused with a clear message too: text over 20,000 characters (422), a rule with unapproved conditions sent to `/api/evaluate` (422), Gemini's rate limit (429), and any other model failure, such as a missing key (502).

## API

| Method and path | Does |
|---|---|
| `GET /api/health` | Liveness check |
| `GET /api/samples` | The sample policies: `[{id, title, text}]` |
| `POST /api/extract` `{text}` | Drafts a rule: `{rule, unmapped, source}`, where `source` is `cached` or `live` |
| `POST /api/evaluate` `{rule}` | Checks every profile against an approved rule and saves the run: `{run_id, created_at, rule, result}` |
| `GET /api/runs/{run_id}` | Returns a saved run, or 404 |

Full schemas are at http://127.0.0.1:8000/docs while the backend runs.

## How it works

- **Facts, not free-form logic.** The engine knows a small set of facts computed from a profile on a date: `status_held_on`, `years_in_us_since_last_entry`, `total_years_in_us_across_all_stays` and `has_petition_with_form_and_result`. Each fact has a plain-English description, and those descriptions are what the prompt shows Gemini, so adding a fact also teaches the model about it.
- **Rules are data.** A rule is a list of "applies if" groups and a list of "except if" groups. Groups are joined by OR; conditions inside a group are joined by AND, and the dashboard labels both. Each condition is a fact, an operator (`eq`, `ne`, `gte`, `lte`, `in`, `exists`) and a value, plus its quote. The models are strict, so the AI can't add fields, and a model reply can never mark its own conditions as approved.
- **Three-valued logic.** A missing record gives "unknown" rather than false, and unknown carries through AND and OR correctly, so a person is "can't tell" only when the missing data could change the answer.
- **Cache.** Drafts are cached by a hash of the model name and the full prompt, so changing the policy, the prompt or a fact description changes the key. Only valid drafts are cached.

```
backend/
  api/              FastAPI app (HTTP layer only)
  core/             deterministic logic: facts, rule model, engine (no FastAPI or AI imports)
  ai/               Gemini client and extraction prompt (no FastAPI imports)
  data/             profiles, sample policies, cache, expected rule
  tests/
frontend/           Vite + React 19, plain CSS
```

## Implemented, mocked and deferred

**Implemented**

- AI extraction with quotes, ambiguity flags, unmapped requirements, "not a policy" rejection, a length limit, one retry on invalid JSON, and a cache
- Approval of ambiguous conditions, enforced in both the UI and the API
- The rule engine with three-valued logic, a batch run over all profiles, and a per-person trace
- The three-step dashboard: draft, review, results (verdict filter, reasons, expandable trace)

**Mocked or simplified**

- Profiles come from a JSON file, not a student information system.
- Runs are kept in memory and are lost when the backend restarts.
- Policies are pasted as text; there's no file upload.
- No login or user roles.

**Deferred** (stories in the backlog)

- Alerts to affected people and a mock outbox (KAN-31, KAN-32)
- Checking that each quote really appears in the policy text (KAN-24)
- Sending validation errors back to the model to fix (KAN-25)
- An eval that scores extraction against the expected rules (KAN-26)
- Spending limits on model calls (KAN-22)
- Editing or rejecting individual conditions
- Deployment (KAN-33)

## Time spent

Measured from this project's Claude Code session log, which timestamps every message and tool call. Any gap of more than 10 minutes with no activity counts as a break and is left out. Commit times alone would overstate the total, because they include breaks.

| Part | Active time |
|---|---|
| Planning, Jira stories, repo setup | 0:34 |
| Data: profile model, sample policy, 18 profiles (KAN-12 to 14) | 0:32 |
| Engine: three-valued logic, facts, rule model, operators, evaluation, batch run (KAN-15 to 21) | 1:35 |
| AI extraction: prompt, Gemini client, retry, cache (KAN-23) | 0:31 |
| API endpoints and sample policies (KAN-36) | 0:20 |
| Dashboard: draft, review, results, trace (KAN-27 to 30) | 0:46 |
| **Build total** | **4:18** |

The README, writeup and video are logged separately from the build.

## How AI was used

**Claude Code, to build the prototype.** The work was split into Jira stories, each on its own branch and pull request. Each story went through the same steps: plan and agree on the approach, write tests first and see them fail, implement, refactor and re-run the tests, then commit after review.

- **Backend:** written test-first, and I reviewed every change before it was committed. I asked for explanations whenever a choice wasn't clear, for example why the `exists` operator was wrong for true/false facts, and how the cache key is built. The 136 tests are the main check.
- **Frontend:** AI wrote more of it, and checking was more manual. Claude drove the running app in its built-in browser preview: it clicked through each step, read the page, inspected styles and took screenshots. I checked the results against the expected outcomes and asked for changes, such as less text, click-to-expand lines, approval only for ambiguous conditions, and explicit "and" / "or" labels. Lint and build ran after every change.

**Gemini, inside the product.** Gemini only drafts the rule, at temperature 0 with JSON output. Its reply is validated against strict models, every condition must carry a quote, ambiguous wording is flagged for a human, and a reply can't approve itself. The verdicts come from the rule engine, not the model. The prompt wording was tuned against the sample policies, for example so plain "N years in the US" is flagged as ambiguous but "counting all stays together" is not.

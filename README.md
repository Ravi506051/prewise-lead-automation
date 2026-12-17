# Prewise Lead Automation

<p align="center">
  <strong>Capture → Qualify → Store → Score → Act or hand over</strong><br />
  A practical, human-supervised lead workflow built with FastAPI and SQLite.
</p>

<p align="center">
  <a href="https://prewise-lead-automation-brown.vercel.app/">Project landing page</a> ·
  <a href="https://prewise-lead-automation-l4fy.onrender.com/">Live app demo</a> ·
  <a href="https://prewise-lead-automation-l4fy.onrender.com/docs">API docs</a>
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/Ravi506051/prewise-lead-automation/main/media/demo-walkthrough.mp4">▶ Narrated walkthrough (MP4)</a> ·
  <a href="https://raw.githubusercontent.com/Ravi506051/prewise-lead-automation/main/media/demo-screen-recording.mp4">Screen recording (MP4)</a>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" />
  <img alt="FastAPI" src="https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white" />
  <img alt="Database" src="https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white" />
</p>

## What it does

This project demonstrates an end-to-end lead intake and qualification workflow. It accepts website-style and Instagram-style payloads, validates and normalizes fields, prevents duplicate processing, scores leads with explicit rules, and routes uncertain or sensitive cases for human review.

> **Demo safety:** All included records are synthetic. Outbound email, SMS, social messaging, and CRM delivery are disabled. The outbox contains drafts only; it does not send messages.

## Workflow

```mermaid
flowchart LR
    A[Website or Instagram payload] --> B[Normalize and validate]
    B --> C{Duplicate or invalid?}
    C -- Yes --> D[Flag or suppress]
    C -- No --> E[Store lead]
    E --> F[Score with evidence]
    F --> G{Route?}
    G -->|Hot| H[Prioritize]
    G -->|Warm or cold| I[Queue draft]
    G -->|Ambiguous or sensitive| J[Human review]
    H --> K[Outbox / dashboard]
    I --> K
    J --> K
```

## Evaluation

The offline evaluator runs **32 synthetic scenarios** against the deterministic baseline. Results are specific to this small fixture and should not be read as production performance.

| Check | Result |
|---|---:|
| Lead classification accuracy | 96.9% |
| Hot lead recall | 100% |
| Extraction field exact match | 75 / 75 |
| Schema and routing sanity | 100% |
| External model calls | None |

See the [evaluation report](evaluation/report.md) and [failure analysis](evaluation/failure-analysis.md) for category coverage, confusion matrix, and limitations.

## Run locally

Requires Python 3.11 or newer.

### Windows PowerShell

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) for the dashboard, `/docs` for the interactive API docs, and `/health` for a health check. SQLite creates its database under `data/` automatically. The app runs offline without an API key.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/webhooks/website` | Ingest a website-style lead |
| `POST` | `/webhooks/instagram` | Ingest an Instagram-style payload |
| `GET` | `/leads` | List recent leads |
| `GET` | `/leads/{lead_id}` | View a lead |
| `POST` | `/leads/{lead_id}/reply` | Record a reply / advance the lead |
| `POST` | `/leads/{lead_id}/opt-out` | Suppress future draft follow-ups |
| `GET` | `/outbox` | Review draft actions |
| `GET` | `/errors` | Review intake errors |
| `GET` | `/health` | Check service status |

Example website payload:

```json
{
  "source": "website",
  "name": "Asha",
  "email": "asha@example.test",
  "company": "Northstar",
  "consent_to_contact": true,
  "message": "We need an AI lead workflow. Budget $12000, within 2 weeks. I am the founder and can approve."
}
```

For a local server, send it to `POST http://127.0.0.1:8000/webhooks/website`. Replaying an idempotency key or submitting the same normalized email from both channels does not create another follow-up. Outbox responses mask recipient details.

## Repository map

```text
app/             FastAPI routes, schemas, storage, scoring, and routing
landing/         Responsive static landing page deployed on Vercel
evaluation/      Synthetic scenarios, evaluator, results, and analysis
prompts/         Versioned extraction prompt pack
docs/            Architecture, product notes, rubric, and reflection
media/           Demo videos
tests/           Workflow checks
```

## Checks

```bash
python evaluation/run_eval.py
python -m pytest
```

The evaluation is deterministic and local. Prompt versions are documented; no live LLM prompt comparison is claimed.

## Safety and current limitations

- Missing information earns no score; the scoring rubric is explicit.
- Ambiguous, sensitive, complaint, and opt-out cases are routed conservatively for human review.
- Contact drafts require explicit consent, and no channel adapter sends them.
- The demo does not include authentication, webhook signatures, rate limiting, retention controls, or multi-tenant isolation.
- SQLite is suitable for this local assessment demo. Add production-grade storage, privacy controls, durable queues, and CRM-side idempotency before handling real leads.

## AI assistance disclosure

AI coding assistance was used to draft and refine parts of the implementation and documentation. Libraries used include FastAPI, Pydantic, SQLAlchemy, Uvicorn, and the Python standard library.

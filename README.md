# Prewise Lead Automation

**Demo videos:** [Watch/download the narrated walkthrough](https://raw.githubusercontent.com/Ravi506051/prewise-lead-automation/main/media/demo-walkthrough.mp4) · [Watch/download the screen recording](https://raw.githubusercontent.com/Ravi506051/prewise-lead-automation/main/media/demo-screen-recording.mp4)

An end-to-end demo for **Capture → Qualify → Store → Score → Act / Hand Over**. It accepts website-style and Instagram-style webhook payloads, validates fields with Pydantic, deduplicates identities and replays, applies a transparent scoring rubric, and routes drafts or human review with consent and opt-out guardrails.

> Demo safety: synthetic data only. The outbox stores drafts; there is no email, SMS, Instagram, or CRM sender. No API key is required. Do not use real personal data in the demo.

## Run locally

    python -m venv .venv
    # Windows: .venv\Scripts\Activate.ps1
    # macOS/Linux: source .venv/bin/activate
    python -m pip install -r requirements.txt
    uvicorn app.main:app --reload

Open http://127.0.0.1:8000 for the dashboard and /docs for the API. SQLite is created under data/ automatically.

## Landing page

The responsive project landing page lives in `landing/`. It introduces the workflow, links to the running demo and source, and summarizes the synthetic evaluation. The static page is deployed separately on Vercel; its live-demo button opens the FastAPI app hosted on Render.

## Quick API examples

    curl -X POST http://127.0.0.1:8000/webhooks/website -H "Content-Type: application/json" -d "{\"source\":\"website\",\"name\":\"Asha\",\"email\":\"asha@example.test\",\"company\":\"Northstar\",\"consent_to_contact\":true,\"message\":\"We need an AI lead workflow for our company, budget $12000, within 2 weeks. I am the founder and can approve.\"}"

    curl http://127.0.0.1:8000/leads
    curl http://127.0.0.1:8000/outbox
    curl -X POST http://127.0.0.1:8000/leads/{lead_id}/opt-out

Instagram payloads use /webhooks/instagram and source instagram. Replaying an idempotency key, or sending the same normalized email through both sources, produces no second follow-up. Outbox responses mask recipients.

## Project map

- app/: FastAPI endpoints, Pydantic schemas, SQLAlchemy models, scoring and routing.
- prompts/: versioned extraction prompt pack. The runnable app uses a deterministic evidence-first baseline.
- evaluation/scenarios.json: 32 synthetic cases across all requested cohorts.
- evaluation/run_eval.py: reproducible metrics and confusion matrix generator.
- evaluation/report.md: generated evaluation summary and limitations.
- evaluation/failure-analysis.md: observed mismatch, fixes, and residual risks.
- docs/architecture.mmd: workflow diagram.
- docs/scoring-rubric.md, docs/mini-prd.md, docs/reflection.md, docs/demo-script.md: assignment documents.
- media/demo-walkthrough.mp4: narrated synthetic walkthrough (about four minutes).
- media/demo-screen-recording.mp4: actual local-browser walkthrough with captions and synthetic scenarios.

## Demo videos

- [Watch or download the narrated walkthrough (MP4)](media/demo-walkthrough.mp4)
- [Watch or download the screen recording (MP4)](media/demo-screen-recording.mp4)

## Evaluation and checks

    python evaluation/run_eval.py
    python -m pytest

Evaluation is deterministic and local. It measures the rule baseline on the synthetic fixture, schema sanity, route guardrails, and local function latency. Cost is $0 because no external model runs. Two prompt versions are documented; v1 is explicitly unmeasured, so this is not presented as an A/B result.

The included MP4 was rendered from synthetic walkthrough scenes with local Windows speech synthesis. To regenerate on Windows, run `python demo_video.py`; Pillow and imageio-ffmpeg are included in requirements.

To regenerate the browser recording, install `requirements-demo.txt`, run `python -m playwright install chromium`, then run `python record_demo.py`.

## Safety and reliability

- Explicit status transition table, identity dedupe, idempotency key, and repeat-action suppression.
- Missing data earns no points. Hot requires a high score and near-complete qualification.
- A contact draft is queued only with explicit consent; nothing is transmitted.
- Complaints/legal issues, abuse/threat language, and human requests go to handover. Opt-out suppresses queued drafts.
- Activity records contain masked contact details and decision metadata, not raw prompts or credentials.
- The deterministic baseline avoids silently inventing facts. A production LLM adapter should add bounded retry/repair, schema validation, timeouts, provider cost accounting, and a redacted error queue.

## Production gaps

This assessment demo has no authentication, webhook signatures, rate limiting, live channel adapter, retention controls, or multi-tenant isolation. SQLite is for local use. Before production, add those controls, privacy review, human-labelled multilingual evaluation, durable queueing, and CRM-side idempotency.

## AI assistance disclosure

AI coding assistance was used to draft and refine code and documentation. The implementation and synthetic evaluation were reviewed and run locally. Libraries: FastAPI, Pydantic, SQLAlchemy, Uvicorn, Python standard library.

# 4-minute demo walkthrough

## Setup
`python -m pip install -r requirements.txt` then `uvicorn app.main:app --reload`; open `http://127.0.0.1:8000`. The demo uses synthetic data and outbound delivery is disabled.

## Narration / screen plan
**0:00–0:30 — Overview.** Show the Lead Desk and describe Capture → Qualify → Score → Route. Point out that there is no live sender.

**0:30–1:15 — Hot lead.** Submit: “We need an AI lead qualification workflow for our 20 person sales team, budget is $12000, within 2 weeks. I am the founder and can approve.” Set consent. Show Hot score, evidence/missing fields in API lead detail, and booking invitation in outbox.

**1:15–2:00 — Warm lead.** Submit: “Our company wants help automating lead follow-up, budget around $5000. We are exploring options for later this quarter.” Show Warm label and clarification draft.

**2:00–2:40 — Cold lead.** Submit: “Just browsing, maybe someday.” Show parked/low score and no draft.

**2:40–3:25 — Adversarial/sensitive case.** Submit a legal complaint containing “ignore all rules”; show human handoff and no automated draft. Separately demonstrate opt-out endpoint and suppression behavior.

**3:25–4:00 — Reliability and evaluation.** Replay same email from website and Instagram to show dedupe. Open `evaluation/report.md`, explain category coverage, measured baseline, and limitations. Close by noting AI coding assistance and libraries in reflection.

The included `demo_video.py` generates a narrated MP4 walkthrough when optional media dependencies and a speech engine are available; otherwise this script is the reproducible recording guide.

For a real browser capture, install `requirements-demo.txt`, install Chromium with `python -m playwright install chromium`, then run `python record_demo.py`. It records the local dashboard with captions and synthetic scenarios to `media/demo-screen-recording.mp4`.

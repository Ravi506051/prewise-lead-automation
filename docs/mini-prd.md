# Mini PRD: Lead Automation

## Problem and users
Small sales teams receive inbound leads in web forms and Instagram-style messages, then manually normalize, qualify, deduplicate, prioritize, and respond. This demo gives an operator one auditable queue and safe next-action recommendation.

## Goals
- Capture webhook-shaped payloads from two sources.
- Normalize and validate key fields; merge duplicate identities and make replay idempotent.
- Score Hot/Warm/Cold with evidence and conservative handling of missing facts.
- Queue approved-template drafts only with explicit contact consent; never deliver externally in demo mode.
- Hand sensitive/low-confidence cases to a person; respect opt-out and transition rules.
- Preserve a masked audit trail and reproducible synthetic evaluation.

## Non-goals
Live Instagram/CRM/email/SMS integration, autonomous negotiation, production authentication, multi-tenant isolation, or claims about actual conversion. Delivery adapters remain disabled.

## Acceptance checks
Both webhook endpoints validate their source; same email across sources creates one lead; idempotency replay has no new action; opt-out suppresses queued drafts; complaint/human request routes to review; invalid status transitions fail; dashboard shows score and draft status; evaluation fixture has 30+ records with all requested cohorts.

## Risks and next steps
Regex extraction misses paraphrases and languages; SQLite is single-node demo storage; no auth/rate limit or provider adapter. Before production: privacy/security review, authenticated webhook signatures, encrypted secrets, durable queue, retention policy, human-labelled evaluation, channel-specific consent checks, and CRM adapter with external idempotency.

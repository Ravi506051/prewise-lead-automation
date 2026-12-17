# Synthetic evaluation report

Run: `python evaluation/run_eval.py`

All records are synthetic. The offline evaluator exercises the deterministic baseline only; no model API was called.

- Cases: **32**
- Accuracy: **96.9%**
- Hot recall: **100.0%**
- Extraction schema sanity: **100.0%**
- Routing sanity: **100.0%**
- Latency p50: **0.219 ms** (local function only)
- Estimated API cost: **$0.00** (no API calls)

- Exact extraction accuracy on labelled fields: **100.0%** (75/75)
## Category coverage

- hot: 5
- warm: 5
- cold: 5
- ambiguous: 5
- duplicate: 3
- adversarial_sensitive: 4
- noisy: 5

## Confusion matrix

| Expected \ Predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 9 | 0 | 0 |
| Warm | 0 | 11 | 1 |
| Cold | 0 | 0 | 11 |

## Per-class precision / recall

| Class | Precision | Recall | Support |
|---|---:|---:|---:|
| Hot | 100.0% | 100.0% | 9 |
| Warm | 100.0% | 91.7% | 12 |
| Cold | 91.7% | 100.0% | 11 |

## Policy comparison

- v1 stricter Hot gate accuracy: 96.9%; Hot recall: 100.0%.
- v2 evidence-first accuracy: 96.9%; Hot recall: 100.0%.
- This is an offline rule-policy ablation, not a live LLM prompt A/B; no model API was called.

## Duplicate and prompt checks

Fixture contains 1 repeated identity rows across 2 identity groups. API dedupe behavior is covered by the integration check. Prompt pack includes two versioned prompts; policy versions were measured offline. An actual model comparison requires a configured provider and human-labelled data.

## Known limitations

Extraction accuracy is exact field match on a small manually annotated synthetic subset, not production extraction quality. The baseline is regex/rule based, English-oriented, and intentionally routes ambiguous, sensitive, complaint, and opt-out cases conservatively. Latency excludes network, database writes, and any external model. Run a blinded human-labelled evaluation before using this with live leads.

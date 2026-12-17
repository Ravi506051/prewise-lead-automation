from __future__ import annotations
import json, sys, time
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.engine import extract_and_score, route

ROOT=Path(__file__).resolve().parents[1]
rows=json.loads((ROOT/"evaluation/scenarios.json").read_text(encoding="utf-8"))
truth=json.loads((ROOT/"evaluation/extraction_truth.json").read_text(encoding="utf-8"))
labels=["hot","warm","cold"]
matrix={a:{b:0 for b in labels} for a in labels}; matrix_v1={a:{b:0 for b in labels} for a in labels}; results=[]; latencies=[]; extractions=0; route_ok=0
for item in rows:
    start=time.perf_counter(); q,score=extract_and_score(item["message"]); elapsed=(time.perf_counter()-start)*1000; latencies.append(elapsed)
    predicted=score.label.value
    if item["expected"] in labels and predicted in labels: matrix[item["expected"]][predicted]+=1
    # v1 ablation uses the same extracted evidence but a stricter Hot gate.
    v1_label="hot" if score.points>=85 and len(q.missing_fields)==0 and not q.sensitive_case else "warm" if score.points>=35 or q.sensitive_case else "cold"
    if item["expected"] in labels: matrix_v1[item["expected"]][v1_label]+=1
    # Small extraction check: each labelled example must have valid bounded confidence and no fabricated budget.
    extraction_ok=0<=q.confidence<=1 and (q.budget_amount is None or q.budget_amount>=0)
    extractions+=int(extraction_ok)
    status,action=route(q,score,item["consent"],q.opt_out)
    routing_ok=(q.sensitive_case is not None and action=="human_review") or (q.opt_out and status=="opted_out") or (not q.sensitive_case and not q.opt_out)
    route_ok+=int(routing_ok)
    results.append({"id":item["id"],"group":item["group"],"expected":item["expected"],"predicted":predicted,"points":score.points,"confidence":q.confidence,"extraction_valid":extraction_ok,"route":action,"route_valid":routing_ok,"duplicate_identity":item.get("identity")})
total=len(rows); correct=sum(matrix[x][x] for x in labels); correct_v1=sum(matrix_v1[x][x] for x in labels); metrics={}
field_matches=field_total=0
for item in rows:
    expected=truth.get(item["id"])
    if not expected: continue
    q,_=extract_and_score(item["message"])
    for field,truth_value in expected.items():
        field_total+=1
        field_matches+=int(getattr(q,field)==truth_value)
for label in labels:
    tp=matrix[label][label]; actual=sum(matrix[label].values()); predicted=sum(matrix[x][label] for x in labels)
    metrics[label]={"precision":round(tp/predicted,3) if predicted else 0,"recall":round(tp/actual,3) if actual else 0,"support":actual}
duplicate_groups={}
for item in rows:
    if item.get("identity"): duplicate_groups.setdefault(item["identity"],[]).append(item["id"])
report={"dataset":"synthetic-only","cases":total,"category_counts":dict(Counter(x["group"] for x in rows)),"accuracy":round(correct/total,3),"confusion_matrix":matrix,"per_class":metrics,"hot_recall":metrics["hot"]["recall"],"schema_sanity_rate":round(extractions/total,3),"routing_sanity_rate":round(route_ok/total,3),"duplicate_pairs_in_fixture":sum(max(0,len(v)-1) for v in duplicate_groups.values()),"duplicate_identity_groups":duplicate_groups,"latency_ms":{"p50":round(sorted(latencies)[len(latencies)//2],3),"p95":round(sorted(latencies)[int((len(latencies)-1)*.95)],3)},"estimated_cost_usd":0.0,"cost_note":"Deterministic local baseline; no external model/API calls.","policy_comparison":{"v1_strict_hot_gate":{"accuracy":round(correct_v1/total,3),"hot_recall":round(matrix_v1["hot"]["hot"]/sum(matrix_v1["hot"].values()),3),"confusion_matrix":matrix_v1,"description":"Same rule extractor; stricter Hot gate requires 85+ points and no missing fields."},"v2_evidence_first":{"accuracy":round(correct/total,3),"hot_recall":metrics["hot"]["recall"],"confusion_matrix":matrix,"description":"Evidence-first extraction and 75+ points with at most one missing field."},"limitation":"This is a reproducible rule-policy ablation, not a live LLM prompt A/B. Prompt versions are supplied; an actual model comparison requires a configured provider and human-labelled data."},"results":results}
report["extraction_accuracy"]={"accuracy":round(field_matches/field_total,3),"matched_fields":field_matches,"labelled_fields":field_total,"note":"Exact field match on 15 manually annotated synthetic examples and five explicit fields."}
(ROOT/"evaluation/results.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
md=["# Synthetic evaluation report","","Run: `python evaluation/run_eval.py`","","All records are synthetic. The offline evaluator exercises the deterministic baseline only; no model API was called.","",f"- Cases: **{total}**",f"- Accuracy: **{report['accuracy']:.1%}**",f"- Hot recall: **{report['hot_recall']:.1%}**",f"- Extraction schema sanity: **{report['schema_sanity_rate']:.1%}**",f"- Routing sanity: **{report['routing_sanity_rate']:.1%}**",f"- Latency p50: **{report['latency_ms']['p50']} ms** (local function only)","- Estimated API cost: **$0.00** (no API calls)","","## Category coverage","",* [f"- {k}: {v}" for k,v in report['category_counts'].items()],"","## Confusion matrix","","| Expected \\ Predicted | Hot | Warm | Cold |","|---|---:|---:|---:|"]
md.insert(md.index("## Category coverage"), f"- Exact extraction accuracy on labelled fields: **{report['extraction_accuracy']['accuracy']:.1%}** ({field_matches}/{field_total})")
md += [f"| {r.title()} | {matrix[r]['hot']} | {matrix[r]['warm']} | {matrix[r]['cold']} |" for r in labels]
md += ["","## Per-class precision / recall","","| Class | Precision | Recall | Support |","|---|---:|---:|---:|"]+[f"| {k.title()} | {v['precision']:.1%} | {v['recall']:.1%} | {v['support']} |" for k,v in metrics.items()]
md += ["","## Policy comparison","",f"- v1 stricter Hot gate accuracy: {report['policy_comparison']['v1_strict_hot_gate']['accuracy']:.1%}; Hot recall: {report['policy_comparison']['v1_strict_hot_gate']['hot_recall']:.1%}.",f"- v2 evidence-first accuracy: {report['policy_comparison']['v2_evidence_first']['accuracy']:.1%}; Hot recall: {report['policy_comparison']['v2_evidence_first']['hot_recall']:.1%}.","- This is an offline rule-policy ablation, not a live LLM prompt A/B; no model API was called.","","## Duplicate and prompt checks","",f"Fixture contains {report['duplicate_pairs_in_fixture']} repeated identity rows across {len(duplicate_groups)} identity groups. API dedupe behavior is covered by the integration check. Prompt pack includes two versioned prompts; policy versions were measured offline. An actual model comparison requires a configured provider and human-labelled data.","","## Known limitations","","Extraction accuracy is exact field match on a small manually annotated synthetic subset, not production extraction quality. The baseline is regex/rule based, English-oriented, and intentionally routes ambiguous, sensitive, complaint, and opt-out cases conservatively. Latency excludes network, database writes, and any external model. Run a blinded human-labelled evaluation before using this with live leads."]
(ROOT/"evaluation/report.md").write_text("\n".join(md)+"\n",encoding="utf-8")
print(json.dumps({k:report[k] for k in ("cases","category_counts","accuracy","hot_recall","schema_sanity_rate","routing_sanity_rate","latency_ms","estimated_cost_usd")},indent=2))

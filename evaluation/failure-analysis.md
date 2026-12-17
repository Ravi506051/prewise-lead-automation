# Failure analysis

## Observed fixture error

The 32-case run has one classification mismatch: X02 (“STOP contacting me”) is labelled Warm in the fixture because it belongs to the sensitive/opt-out cohort, while the intent score is Cold (25 points). The operational route is still correct: `opt_out=true` takes priority and suppresses outreach. This shows that the class label describes qualification intent while the route describes safety; they are separate outputs. A larger labelled set should either define opt-out cases outside the buying-intent class metric or set a dedicated safety label.

During tuning, W01's “later this quarter” timeline plus budget initially produced Hot without a stated decision maker. The Hot gate now requires an explicit decision-maker signal, so unclear authority stays Warm even when the point total is high.

## Extraction corrections during review

- “Human sales team” initially matched the human-request guardrail. The matcher was narrowed to explicit requests to talk to a human/person/representative; a normal business phrase no longer triggers a handoff.
- Month and quarter phrases were added to timeline extraction after the annotated “this month” and “later this quarter” examples exposed a gap.
- Complaint and human-request patterns can overlap. The route remains handoff even when the displayed single `sensitive_case` value records only the first matching category.

## Residual risks

The baseline is English regex/rule logic and can miss paraphrases, indirect consent, sarcasm, and mixed-language text. Adversarial handling is a prompt/data boundary plus explicit phrase rules, not a security proof. The synthetic data is small and authored for this demo. Use human review, expand a blinded dataset, and measure false negatives before deployment.

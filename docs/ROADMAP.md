# Intelligent Data Consolidation roadmap and prioritized backlog

| Stage / priority | User story | Acceptance criteria |
|---|---|---|
| MVP / delivered | Import synthetic records | Bad input gives a validation error. Reimporting identical rows reuses history. |
| MVP / delivered | Compare and resolve records | Three methods share blocked candidates. Conflicting groups stay separate after manual and automatic decisions. |
| MVP / delivered | Audit golden profiles | Each winning value links to its contributing row. Overrides include a reason and UTC time. |
| MVP / delivered | Compare outcomes | Test entities are absent from training. Unblocked negatives and missed positives enter the confusion matrix. |
| Pilot / implemented | Authenticate and authorize reviewers | Production mode requires OIDC and an assigned role. Viewer writes are denied. Manual events include the issuer and subject. Live provider integration requires staging verification. |
| Delivered / Operations epic | As an Operations Analyst, I want workload metrics and scenario inputs | Display candidate-denominated rates, backlog and measured resolution time. Changes to volume, time or cost update estimates. |
| Delivered / Decision policy epic | As a Product Owner, I want to compare proposed cutoffs | Show held-out precision, recall, automation and transitive incorrect links. Preview has no write side effect. |
| Delivered / AI governance epic | As a Risk Analyst, I want evidence-bound guidance | Invalid evidence or actions fall back locally. Log actor, version and cited signals. Steward controls the decision. |
| Pilot / P0 | Validate policy on unfamiliar portfolios | Freeze a second labeled holdout. Publish precision by source and queue demand at agreed operating points. |
| Pilot / P1 | Recover from mistaken exclusions | Require a second approver, retain prior events and preview affected clusters before reversal. |
| Pilot / P1 | Distinguish parents from legal subsidiaries | Store jurisdiction-scoped legal identifiers and explicit parent relationships. Test shared-brand adversarial fixtures. |
| Scale / P2 | Process incremental source updates | Reprocess only affected blocks. Reconcile changed master IDs against a durable crosswalk. |
| Scale / P2 | Monitor operational service levels | Measure queue age and reviewer time from actual events. Alert on an agreed aging threshold. |

Verify live sign-in and independently validate the matching policy before a multi-user pilot. Prioritize larger-scale performance work once measured volumes identify a bottleneck.

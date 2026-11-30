# Intelligent Data Consolidation Platform PRD

## Problem and outcome

A relationship manager looking up a company can see different names, addresses and subsidiary records across source systems. A wrong consolidation can hide a real counterparty. The MVP gives a steward a reviewable company view with evidence for each chosen attribute.

| Persona | Task | Success condition |
|---|---|---|
| Operations Analyst | Size workload and estimate labor impact | Explain backlog, automation, handling-time and cost assumptions |
| Data Steward | Resolve uncertain matches | Inspect evidence and submit a traceable human decision |
| Product Owner | Prioritize adoption, efficiency and risk controls | Compare operating points and agree on release criteria |
| Risk Analyst | Review incorrect links and reconstruct advice or decisions | Trace evidence, prompt version, actor, time and override reason |
| Relationship Manager | Find a client and its contributing records | Search a golden name and trace its source rows |

## Discovery hypotheses

The problem statement is a portfolio hypothesis. Interview an operations lead about case arrival and handling time, shadow a steward through a sample queue, and ask a risk partner to classify false-merge severity. Confirm whether manual handling, queue age and merge reversals are captured today. Test the assumptions that verified source IDs are available, stewards can review exceptions and risk owners will set a false-link tolerance. These are proposed discovery activities and assumptions.

## Workflow

- **As-is hypothesis.** An analyst exports source files, compares rows by hand, asks a steward to resolve exceptions and reconciles approved changes. Timing and handoff assumptions require validation.
- **To-be prototype.** Import validated data, apply matching policy, route exceptions, inspect optional advice, save a steward decision, publish golden lineage and inspect the audit trail.

## Business objectives and pilot criteria

The steward needs an evidence comparison with company names, record IDs, verified conflicts, missing fields and a clear approval action. Advice must identify the response mode, cite observed signals, explain remaining uncertainty and leave a separate audit event. Threshold experiments use validation entities. Compare locked policies once on a separate final split, including blocking loss and incorrect links after clustering.

| Objective | Proposed pilot success criteria |
|---|---|
| Reduce manual effort | Measure baseline handling time and compare minutes per reviewed case in a time-boxed pilot. Proposed target is a 20% reduction. |
| Protect legal identity | Zero verified-conflict bypasses in UAT. Risk approves a false-link budget using independent labelled data before policy rollout. |
| Keep decisions auditable | Every sampled human decision has actor and timestamp. Every sampled override has a rationale. Every requested explanation has a version and cited signals. |
| Keep review manageable | Agree a backlog age limit and daily staffing capacity with Operations before launch. Track both alongside volume. |

Targets are proposals. Current evidence comes from the synthetic application, controlled fixtures and explicit scenarios.

## MVP scope and acceptance

- Validate and normalize a synthetic CSV while retaining original values. Invalid rows fail the entire import.
- Block plausible pairs and offer three scoring methods with configurable review and auto-match cutoffs.
- Enforce cluster-wide identity and rejection guards. Mandatory override rationale persists across restarts.
- Build golden attributes using explicit tie-break rules. Every populated winner points to one source row.
- Display live operational metrics and separate held-out pair evaluation. Include blocking misses in recall.
- Deliver eight local dashboard pages and a repeatable interview demo.

## KPI definitions

| KPI | Definition | Decision supported |
|---|---|---|
| Auto-match precision | True positive / predicted positive held-out pairs | Exposure to false merges |
| Recall | True positive / all true held-out pairs | Fragmentation, including blocking misses |
| F1 | Harmonic mean of precision and recall | Compare models at a common cutoff |
| Open review rate | Unresolved review pairs / candidate pairs | Steward workload |
| Record reduction | 1 − golden count / input count | Consolidation achieved |
| Completeness | Populated business cells / six times record count | Availability of source and golden attributes |

A production pilot would agree a precision floor and review capacity with control owners before selecting thresholds. Revenue, cost savings, reviewer speed and production accuracy are unmeasured.

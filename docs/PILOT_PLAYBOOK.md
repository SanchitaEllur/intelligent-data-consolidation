# Intelligent Data Consolidation pilot playbook

## Proposed sprint plan

| Sprint | Goal | Review evidence |
|---|---|---|
| 1 | Establish workload baseline and validate decision thresholds | Walk through the queue with Operations. Risk signs off on severity definitions and test thresholds. |
| 2 | Validate advice in steward workflows and rehearse rollout | Compare unaided and assisted sample reviews. Review rejected outputs, run UAT and rehearse recovery. |

Use backlog refinement to size sliceable stories and identify governance dependencies. Review the working increment with Operations and Risk. Capture any feedback when sessions occur. In the retrospective, agree an owner for one process improvement.

## UAT and release readiness

| Scenario | Expected outcome |
|---|---|
| Change monthly volume and minutes on Overview | Labor estimates recalculate. Observed candidate counts stay tied to the selected portfolio. |
| Compare two automatic cutoffs | Review demand and held-out errors are shown independently. Saved policy stays intact. |
| Request advice on an ambiguous candidate | The steward sees attributable evidence. An advice event appears before any separate approval. |
| Exercise conflicting IDs and an indirect rejected bridge | Cluster protection holds, including for reasoned overrides. |
| Send a structured response with an invented claim in a test | Validator rejects it. Local guidance renders and no merge is recorded. |
| Exercise offline mode and restore a snapshot | Local advice remains available and both advice and decision history can be inspected after restoration. |

- [ ] Risk and Product agree pilot thresholds with an independent labelled set.
- [ ] Operations confirms staffing, exception ownership and handling-time collection.
- [ ] Run automated tests and repeat UAT in the target environment with each role.
- [ ] Verify sign-in, backup/restore and rollback. Record sign-off owners before rollout.

## Post-launch monitoring proposal

| Signal | Cadence and owner | Action |
|---|---|---|
| Candidate volume, automation, backlog and queue age | Daily, Operations | Investigate growth by source. Assign an owner to aging cases. |
| Confirmed incorrect links and conflicts blocked | Weekly, Risk and Steward | Inspect sampled golden clusters. Pause a policy change when errors exceed the agreed tolerance. |
| Median handling minutes and rework | Weekly, Operations | Compare against the pre-pilot baseline. Keep modeled savings separate from observed times. |
| Advice fallback rate and rubric failures | Per release and weekly, Product | Segment by prompt version and provider. Revert the prompt or use local guidance if failure exceeds the agreed limit. |
| Resolution processing time | Per release, Engineering | Measure on representative workload and examine run-to-run variation. |

Queue age, handling time and production false-link rates require additional instrumented workflows or sampling.

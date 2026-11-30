# Intelligent Data Consolidation decisions, trade-offs and limitations

## Validation-selected matching study

Run `python model_study.py` to reproduce. The fixture is unchanged. The research model fits 200 entities, uses the original 120 benchmark entities for validation, and reserves 80 entities from the former operational training partition for final evaluation **under the newly fitted study model**. Thus this is a retrospective split of a familiar fixture. It is independent of the study fit and cutoff choice, with no claim of external validation. Cross-split pairs are excluded. Blocking misses count as false negatives for every method.

Scan cutoffs 0.02–1.00 on validation. Require zero observed false positive pairs and incorrect cluster links, maximize true positive pairs, and prefer the higher cutoff within each method on ties. Across methods, break ties by lower backlog and then higher automation. Review cutoff is 0.50, or 0.01 below the automatic cutoff if lower. Precision and recall use all final pairs. Automation uses blocked candidates. The replay enforces the same guards and includes transitive links in its error count.

| Method | Final recall at common 0.95 | Locked cutoff | Final precision / recall / F1 | Candidate automation | Review backlog | Incorrect cluster links |
|---|---:|---:|---|---:|---:|---:|
| Deterministic | 59.9% | 1.00 | 100% / 59.9% / 0.749 | 10.5% | 0 | 0 |
| Fuzzy | 48.8% | 0.83 | 100% / 72.8% / 0.843 | 12.7% | 241 | 0 |
| Logistic regression | 29.6% | 0.57 | 100% / 77.8% / 0.875 | 13.6% | 3 | 0 |

Deterministic rules confidently accept exact name and address or an exact verified ID. The logistic model has no dedicated exact-name-and-address interaction. At 0.95, all 48 ML true positives had verified ID agreement, compared with 3 of 105 eligible true matches below the cutoff. Their average name similarities were 97.8% and 92.4%. The ID agreement coefficient was +5.05. The eligible final candidates scored 0.5–0.7 averaged 0.606 for 41 matches in 41 cases. Brier score was 0.0439 on eligible candidates. The reliability table is conditional on blocking and conflict exclusion. These small bins do not establish calibration on new populations.

Blocking recall was 96.6% on validation and 94.4% on final data, with 9 of 162 final duplicate pairs missed. Recommend **ML at 0.57 for a controlled synthetic pilot** using this fitted study model. It had the highest tested recall and automation under the observed error constraint. Its small backlog also reflects a narrow review band, leaving 36 true pairs outside automatic matches. Keep deterministic matching as the transparent baseline. Validate independent labelled data and review-band capacity before changing the operating policy. Zero observed errors in this fixture cannot establish a production risk ceiling.

## AI governance

| Risk | Mitigation and validation |
|---|---|
| Invented evidence | Accept only allowed action codes and observed evidence keys. Render values and guidance on the server. Test unsupported claims and malformed responses. |
| Automation bias and unsafe merges | Audit advice separately from decisions. Require an authorized human decision through the existing workflow. Run hard cluster checks and use UAT to measure reviewer overreliance. |
| Data egress and provider failures | Send numeric signals only on explicit demo requests. Production uses local guidance. Invalid or unavailable responses fall back to local rules. |
| Prompt regression | Change the version identifier when changing the prompt or response contract. Run labelled cases and adversarial controls. Evaluate broader cases before drawing conclusions about the provider. |
| Overstated savings | Treat hours and labor value as estimates. Delivery cost, rework and control overhead require pilot measurements. |

| Decision | Benefit | Cost or limitation |
|---|---|---|
| Operate at legal-company level | A shared brand alone does not establish identity | Unknown identifiers or legal distinctions leave uncertainty. Similar observations can still represent separate entities. |
| Block by name prefix, exact address or ID | Reduces comparisons, retains multiple paths to a candidate | Common prefixes create dense blocks. Missing all keys can hide duplicates. CSVs are limited to 1,500 rows. |
| Compare rules, fuzzy weights and logistic regression | Stewards can inspect each signal or coefficient contribution | ML confidence is an estimate learned on synthetic data. Calibration on real inputs is unknown. |
| Hard vetoes across full clusters | A missing-ID bridge cannot connect incompatible verified evidence | Incorrect trusted fields can fragment an entity. Rejections are permanent in the MVP. |
| Greedy score-ordered unions | Deterministic rebuilds and simple explanations | Ordering can change a borderline cluster. Derived golden IDs can change as membership changes. |
| Registry first, then freshness, then row completeness | Predictable field-level survivorship | An older registry value may beat a newer CRM update. A filled cell can still be inaccurate. |
| One fixed entity-disjoint holdout | Reproducible evaluation without row-level leakage | Selecting a threshold after inspecting test results biases a subsequent performance claim. Use a validation split for tuning. |
| Single-instance SQLite with OIDC and role assignments | Attributed decisions, transactional updates and verified snapshots for a shared team | Host-level administrators control local files. Independent audit retention, tenant isolation and distributed processing require additional infrastructure. |

The reference fixture uses one identifier namespace and simplified business-unit labels. Legal suffixes vary between source renderings. Production identity governance requires jurisdiction-aware identifiers, explicit legal hierarchies and stewardship for contradictory evidence. The comparator measures candidate decisions before human review and transitive clustering. Record reduction alone cannot establish correctness. This independent portfolio exercise uses no bank systems, client data or proprietary policies.

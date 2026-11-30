# Intelligent Data Consolidation architecture and data flow

```mermaid
flowchart LR
    G[Seeded synthetic generator] --> R[Raw source rows]
    C[Synthetic CSV] --> V[Schema validation]
    V --> R
    R --> DB[(SQLite snapshots)]
    R --> N[Normalize business fields]
    N --> B[Candidate blocks]
    B --> F[Pair features]
    G --> T[Separate entity labels]
    T --> S[Entity-disjoint split]
    S --> M[Train logistic regression]
    F --> M
    F --> P[Rules and model scores]
    M --> P
    S --> E[Held-out all-pairs benchmark]
    P --> E
    P --> U[Constrained clustering]
    DB --> U
    U --> H[Golden values and lineage]
    H --> UI[Streamlit dashboard]
    E --> UI
    UI --> D[Review or policy transaction]
    D --> DB
```

**Record layer.** records.py owns generation, validation, normalization and quality summaries. The fingerprint hashes canonical column order and record-ID-sorted source rows.

**Scoring layer.** matching.py unions pairs sharing a verified ID, address or five-character name prefix. It computes eight interpretable features once per candidate. A seeded entity split controls training and evaluation.

**Resolution layer.** master.py installs negative constraints first, replays manual edges, then tries automatic links by descending score with deterministic ties. Each union checks both groups' trusted values and rejected neighbors. Rebuilding can separate an earlier automatic cluster after a rejection. A contradictory chain of explicit approvals must be corrected before accepting an inconsistent decision.

**State layer.** storage.py serializes writes with BEGIN IMMEDIATE. A revision check catches stale write requests. A valid decision and its event commit together. Source snapshots are immutable. Derived clusters use the smallest member ID as their display anchor.

**Interface.** app.py caches the fixture, scoring and revisions of resolved views. All eight pages share a selected portfolio and persisted policy. report.py reproduces the default numerical claims outside Streamlit.

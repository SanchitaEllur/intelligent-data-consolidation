# Intelligent Data Consolidation Platform

Intelligent Data Consolidation is a local Client 360 product case study. Reconcile synthetic records from a customer relationship management system (CRM), a vendor and a registry into traceable company profiles. Built independently for interview practice.

## Free public portfolio demo

On Streamlit Community Cloud, select your GitHub repository, its app branch (for example, `main`), and entrypoint `app.py`. Under **Advanced settings**, select **Python 3.12** and paste this into **Secrets**:

```toml
[deployment]
mode = "public_demo"
```

Under **Settings → Sharing**, choose **This app is public and searchable** for anonymous access. If the app already exists, add the same TOML under **Settings → Secrets**. No API keys, login provider or external database are needed. Each browser session starts with generated data and its own temporary decisions, policy and audit history. Uploads and live AI are unavailable. See the [deployment guide](docs/OPERATIONS.md#public-portfolio-demo-on-streamlit-community-cloud).

## Shared deployment

Use the [operations guide](docs/OPERATIONS.md) for OIDC sign-in, role assignments, persistent storage, a container recipe, backup, restore and release verification. The shared configuration targets one team using synthetic data on one application instance.

## Launch on this computer

Open PowerShell in the Intelligent Data Consolidation Platform project directory and run:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://127.0.0.1:8501 in your browser. Keep PowerShell open while using the app. Press Ctrl+C there to stop. The first visit generates the reference portfolio and fits the model.

## Fresh installation on Windows

Install Python 3.12, open PowerShell in the project directory, then run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## First walkthrough

1. Start on **Overview**. Compare source count, golden count and open review work.
2. In **Data Sources**, download the synthetic CSV. Edit a copy and import it to create a separate portfolio. Select portfolios in the sidebar.
3. In **Data Quality**, inspect a normalized name alongside its source spelling.
4. In **Entity Matching**, expand the policy and change the review or automatic cutoff. Inspect a pair's individual score contributions.
5. In **Review Queue**, compare both records, save a decision and check **Audit Logs**. A rejection becomes a permanent exclusion for that portfolio. An override needs a reason and still obeys identity constraints.
6. In **Golden Records**, select a company and trace a value to its contributing record.
7. In **Model Performance**, compare methods on the held-out reference entities. Every uploaded portfolio uses the model trained on the reference training split.

## Product controls

- **Operating model and policy.** The app fits its operating ML model on 280 reference entities. Each portfolio stores its own method and cutoffs. A fresh portfolio defaults to ML with a 0.50 review threshold and a 0.95 automatic threshold.
- **Validation-selected model study.** Open its panel in **Model Performance** or run `.\.venv\Scripts\python.exe model_study.py`. The separately fitted 200/120/80-entity research model supports a synthetic pilot at 0.57 (77.8% final recall, zero observed incorrect cluster links). Validate a cutoff against the target model before applying it to an operating policy. See the [evaluation rationale](docs/DECISIONS.md).

- **Overview** shows measured candidate routing, pending reviews and the latest uncached resolution runtime. The business simulator estimates hours and labor value using editable workload assumptions.
- **Model Performance** compares cutoff scenarios on held-out synthetic entities. Pair metrics include blocking misses and the cluster replay counts incorrect links, including transitive links. The simulator does not save policy.
- **Review Queue** renders structured evidence and logs the prompt version, outcome and evidence independently from any human decision. **Model Performance** runs the six-case prompt rubric and adversarial checks. Offline results measure fallback rules. Provider evaluation is optional in demo mode.

## CSV contract

Uploads accept up to 4 MiB, 64 unique headers and 1,024 characters per field. A comparison budget rejects unusually dense imports before saving them. Explicit CSV downloads prefix spreadsheet formula-like text with an apostrophe.

Use UTF-8 and the downloaded header. All columns are required. Extra columns, including evaluation labels, are discarded. Supply unique nonempty record_id values, source from CRM/Vendor/Registry, and an ISO date updated_at. Provide at least one business attribute per row. Blank attributes are allowed. The six attributes are name, city, country, address, verified_id and legal_unit. Use synthetic data only.

verified_id represents a trusted identifier in one common namespace. legal_unit is a **verified legal distinction** within candidate families (Services or Trading in the demo). Supply it only when authoritative. A blank means unknown. Source suffix variants are noisy text in this fixture. The system cannot guarantee identity where distinguishing evidence is absent.

## Persistence and measurements

SQLite stores imported snapshots, policy changes and reviewer decisions in `state/entity360.sqlite`. Restarting preserves each portfolio. Matching and lineage are reproducible views rebuilt from those inputs. Pick an imported portfolio again after restarting. Reimporting identical data reuses its history. Ground truth is generated separately by `records.generate()` and never enters the operational feature table. Run `.\.venv\Scripts\python.exe report.py` for the default reference measurements.

## Project guide

### Optional Match Assistant

Select a pair in **Entity Matching** or **Review Queue** and click **Ask Match Assistant**. The panel marks live LLM responses and rule-based fallback, explains the evidence and uncertainty, and leaves approval to a steward or admin.

For optional live demo advice from a synced project folder, prefer process variables in PowerShell. The prompt masks the key and keeps it out of command history.

```powershell
$env:LLM_API_KEY = [pscredential]::new('Intelligent Data Consolidation', (Read-Host 'Provider API key' -AsSecureString)).GetNetworkCredential().Password
$env:LLM_BASE_URL = Read-Host 'Provider HTTPS API root'
$env:LLM_MODEL = Read-Host 'Provider model name'
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Close that PowerShell window after stopping the app. For an unsynced private checkout, you can instead copy `.env.example` to `.env` and fill in the three values in a local editor. Process variables override the file. Include your provider's API version prefix where required. HTTP is accepted only on loopback.

On the reference portfolio, open **Review Queue**, select one synthetic pair and click **Ask Match Assistant** once. **Live LLM · validated evidence selection** and an **AI advice** audit event with status `provider_validated` confirm a successful provider call. A fallback label indicates local guidance. The request sends numeric evidence only. Production uses local rules and automated tests use stubs.

- [Product requirements](docs/PRD.md), [prioritized roadmap](docs/ROADMAP.md) and [sprint, UAT and monitoring playbook](docs/PILOT_PLAYBOOK.md)
- [Architecture and data flow](docs/ARCHITECTURE.md) and [decisions and limitations](docs/DECISIONS.md)
- [Interview questions and demo](docs/INTERVIEW_PREP.md) and [résumé bullets](docs/RESUME.md)

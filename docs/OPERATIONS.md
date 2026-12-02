# Operating Intelligent Data Consolidation Platform

## Public portfolio demo on Streamlit Community Cloud

1. In Community Cloud choose **Create app**, select the GitHub repository, the branch containing this code (for example, `main`), and main file path `app.py`. Keep `requirements.txt` and `.streamlit/config.toml` at repository root. [Streamlit deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
2. In **Advanced settings**, select **Python 3.12** and add the following as the full **Secrets** configuration for a dedicated public demo. For an existing deployment use **Settings → Secrets**. An explicitly set host environment variable `ENTITY360_MODE` takes precedence, so remove any conflicting environment setting on this demo host. [Streamlit Secrets settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

   ```toml
   [deployment]
   mode = "public_demo"
   ```

3. In **Settings → Sharing**, select **This app is public and searchable**. Open the resulting URL in two independent browser sessions. Save a review decision in one and confirm it stays absent from the other session's Audit Logs. Confirm Data Sources has no upload control and Match Assistant uses its rule-based fallback. [Streamlit sharing settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app)

For a local preview, set `$env:ENTITY360_MODE = 'public_demo'` and run `.\.venv\Scripts\python.exe -m streamlit run app.py`. Remove the variable with `Remove-Item Env:ENTITY360_MODE` before starting a regular local demo.

Public visitors receive a separate in-memory SQLite workspace with the generated fixture. It ignores `ENTITY360_DB` and uses no API credentials. Decisions, thresholds and audit entries survive reruns within the same session and disappear when the session is discarded or the process restarts. Use the Golden Records table toolbar to export displayed rows from your session. Use synthetic examples only in review notes.

This is an anonymous portfolio sandbox in a shared application process. It has no per-user abuse limits, durable audit retention or production availability commitments. Community Cloud overrides Streamlit's XSRF protection setting. Use a separate authenticated production instance for a governed workspace. [Community Cloud configuration limits](https://docs.streamlit.io/deploy/streamlit-community-cloud/status)

## Supported production deployment

Run one application instance for one trusted team working on synthetic portfolios. Every admitted user can view and export every portfolio. Use a local persistent disk for SQLite, a TLS reverse proxy with WebSocket support, an OIDC provider, and restricted filesystem access for the service account. Keep the live database outside cloud-sync folders and network shares. Multiple replicas and tenant-isolated workspaces require different storage and access controls.

## Configure shared access

1. Register a confidential **OIDC web application** with your identity team. Register the exact HTTPS callback URL ending in `/oauth2callback`. Obtain the issuer, discovery URL, client ID, client secret and each operator's immutable subject identifier.
2. Copy `.streamlit/secrets.example.toml` to `.streamlit/secrets.toml` or mount an equivalent secret file. Generate a unique cookie secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Restrict this file to the service account. Keep the issuer identical to the provider's verified issuer claim.
3. Assign subjects one role each. **Viewer** can read and export. **Steward** can also import and submit decisions. **Admin** can additionally change thresholds and methods. Keep separate databases and cookie secrets for separate environments.
4. In PowerShell, from the project directory, set the variables below. Choose a service-writable absolute path on a local disk. Configure your reverse proxy to forward HTTPS traffic to the loopback listener.

   ```powershell
   $env:ENTITY360_MODE = 'production'
   $env:ENTITY360_DB = 'C:\IntelligentDataConsolidationData\workspace.sqlite'
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```

5. Visit your HTTPS hostname. Sign in as each assigned role. Verify an unlisted subject is denied, a viewer cannot save changes and the steward's audit event includes the expected issuer and subject. Restart the service after changing role assignments or credentials. Expiration is checked on each app run. Match Assistant runs locally in production mode.

Demo mode provides a local administrator on the loopback listener. Keep that listener private. Set production mode explicitly on **every** proxied instance, including loopback upstreams. Configure sign-in following the [Streamlit OIDC guide](https://docs.streamlit.io/develop/concepts/connections/authentication).

## Container option

From the repository root on a Docker host with the secret file provisioned:

```sh
docker build -t intelligent-data-consolidation:pilot .
docker volume create entity360-data
docker run --name intelligent-data-consolidation --restart unless-stopped -p 127.0.0.1:8501:8501 \
  --mount source=entity360-data,target=/var/lib/entity360 \
  --mount type=bind,src="$(pwd)/.streamlit/secrets.toml",dst=/app/.streamlit/secrets.toml,readonly \
  intelligent-data-consolidation:pilot
```

The image runs as UID 10001. Grant that identity read access to the mounted secret and write access to the data volume. The built-in health check probes Streamlit. A successful probe confirms the server is listening. Verify sign-in, a read and a reversible test workflow separately in staging. Monitor disk usage, process restarts, failed health checks, backup age and identity-provider failures.

## Backup, restore and rollback

Run from the project directory using the same Python environment. Choose new destination filenames on a local disk. On Linux the destination filesystem must support hard links.

```powershell
.\.venv\Scripts\python.exe maintenance.py backup $env:ENTITY360_DB backups\before-upgrade.sqlite
.\.venv\Scripts\python.exe maintenance.py restore backups\before-upgrade.sqlite backups\rehearsal.sqlite
```

Both commands use SQLite's online backup API and check database integrity, foreign keys and expected tables before publishing a new file. Existing destinations are protected. For disaster recovery, stop the service, set ENTITY360_DB to the restored file on durable storage, restart and compare counts and the latest audit event. Keep the original file for investigation. For a failed release, revert the application version and point it at the verified pre-upgrade snapshot. Record any decisions made after the snapshot for reconciliation.

Before upgrading an existing installation, take a backup. On first authenticated access (or first local demo visit), the schema migration labels historical events `legacy:unknown`. New manual events carry the verified identity. SQLite triggers reject ordinary updates and deletes of audit events. A host administrator can change the database, so independent audit retention needs a separate controlled destination. Set the backup schedule and retention from your team's recovery objectives; store encrypted copies off-host and rehearse restoration.

## Release evidence

Run `python -m pytest -q`, `python -m pip check` and `python report.py` in the project environment. The tests exercise authenticated claims with a simulated session, role enforcement, stale and concurrent writes, data migration, restore and the eight-page workflow. Complete a live IdP callback, TLS/WebSocket check, container smoke test if using Docker, and recovery drill on your target storage before rollout. Validate model performance and operating thresholds for the intended population before considering a broader data scope.

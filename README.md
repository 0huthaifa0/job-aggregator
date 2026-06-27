# Job Aggregator → Google Sheets

Collects computer-science / data-science job postings from multiple sources and
appends new ones to a Google Sheet that doubles as your application tracker.

- **Reliable API sources:** Remotive, RemoteOK, Adzuna, Greenhouse & Lever company boards.
- **Best-effort scrapers** (may break — isolated so they never sink a run):
  LinkedIn, Indeed, Wellfound, Y Combinator "Work at a Startup".
- **Append-only sheet writer:** dedupes by job URL and never overwrites your
  `Status` / `Notes` columns, so your manual edits survive every run.
- **Hands-off automation:** runs daily in the cloud via GitHub Actions.

## Sheet columns

```
Date Added | Source | Title | Company | Location | Remote | Salary | Posted | URL | Status | Notes
```

`Status` and `Notes` are yours to fill in (e.g. "Applied", "Interview"). The
script only ever **appends** new rows.

## Quick start (local)

```bash
pip install -r requirements-dev.txt          # or requirements.txt for runtime only

# 1. See what would be collected — no credentials, nothing written:
python -m src.main --dry-run

# 2. Try a single source:
python -m src.main --dry-run --source remotive

# 3. List all source names:
python -m src.main --list-sources
```

Edit [`config.yaml`](config.yaml) to change search terms, locations, target
companies (for Greenhouse/Lever), and to toggle sources on/off.

## One-time setup for writing to Google Sheets

1. **Create the sheet.** Make a Google Sheet. Copy its ID from the URL:
   `https://docs.google.com/spreadsheets/d/<THIS_IS_THE_ID>/edit`.
2. **Create a service account.**
   - In the [Google Cloud Console](https://console.cloud.google.com/), create
     (or pick) a project.
   - Enable the **Google Sheets API** and the **Google Drive API**.
   - Create a **Service Account**, then add a **JSON key** and download it.
3. **Share the sheet** with the service account's email
   (`...@...iam.gserviceaccount.com`) as an **Editor**.
4. **Adzuna keys (optional but recommended).** Register for free at
   [developer.adzuna.com](https://developer.adzuna.com/) to get an `app_id` and
   `app_key`. Without them, the Adzuna source is skipped automatically.

### Run locally against the sheet

```bash
# PowerShell
$env:SHEET_ID = "<your-sheet-id>"
$env:GOOGLE_APPLICATION_CREDENTIALS = "C:\path\to\service_account.json"
$env:ADZUNA_APP_ID = "..."      # optional
$env:ADZUNA_APP_KEY = "..."     # optional
python -m src.main
```

Credentials are resolved in this order: `GCP_SA_KEY` (raw JSON, used in CI) →
`GOOGLE_APPLICATION_CREDENTIALS` / `SERVICE_ACCOUNT_FILE` (path) →
`./service_account.json`.

## Cloud automation (GitHub Actions)

The workflow in [`.github/workflows/scrape.yml`](.github/workflows/scrape.yml)
runs daily and can be triggered manually from the **Actions** tab.

Add these **repository secrets** (Settings → Secrets and variables → Actions):

| Secret | Value |
| --- | --- |
| `GCP_SA_KEY` | The **entire contents** of the service-account JSON file |
| `SHEET_ID` | Your Google Sheet ID |
| `ADZUNA_APP_ID` | Adzuna app id (optional) |
| `ADZUNA_APP_KEY` | Adzuna app key (optional) |

> **Never commit** the service-account JSON or your sheet ID. `.gitignore`
> already excludes `service_account.json` and `.env`.

## Running tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Source parsers are tested against recorded fixtures in `tests/fixtures/`, so the
suite runs offline and stays stable.

## Adding a new source

1. Create `src/sources/<name>.py` with a class subclassing `JobSource`, set a
   unique `name`, and decorate it with `@register`.
2. Implement `_parse(...)` (pure, testable) and `fetch(config) -> list[Job]`.
3. Import it in `src/sources/__init__.py` and add a toggle under `sources:` in
   `config.yaml`.
4. Add a fixture + parser test in `tests/`.

## Caveats

LinkedIn and Indeed actively block automated access; their scrapers are
best-effort and may return nothing or need occasional repair. The reliable API
sources keep flowing regardless — that's by design.

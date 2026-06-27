from src.models import SHEET_COLUMNS, Job
from src.sheets import SheetWriter


class FakeWorksheet:
    """Minimal stand-in for a gspread worksheet."""

    def __init__(self, values=None):
        # values includes the header row when present.
        self.values = [list(r) for r in (values or [])]
        self.appended = []  # rows passed to append_rows, in order

    def get_all_values(self):
        return [list(r) for r in self.values]

    def append_rows(self, rows, value_input_option="RAW"):
        for r in rows:
            self.appended.append(list(r))
            self.values.append(list(r))


def make_job(url, title="Data Scientist"):
    return Job(
        source="remotive",
        title=title,
        company="Acme",
        location="Remote",
        remote=True,
        url=url,
        posted_date="2026-06-01",
        salary=None,
        description_snippet=None,
        fetched_at="2026-06-26",
    )


def test_ensure_header_written_when_sheet_empty():
    ws = FakeWorksheet([])
    SheetWriter(ws).append_new([])
    assert ws.values[0] == SHEET_COLUMNS


def test_header_not_duplicated_when_present():
    ws = FakeWorksheet([SHEET_COLUMNS])
    SheetWriter(ws).append_new([])
    assert ws.values.count(SHEET_COLUMNS) == 1


def test_appends_only_new_jobs():
    existing_url = "https://example.com/jobs/1"
    ws = FakeWorksheet([SHEET_COLUMNS, make_job(existing_url).to_row()])
    jobs = [make_job(existing_url), make_job("https://example.com/jobs/2")]

    appended = SheetWriter(ws).append_new(jobs)

    assert appended == 1
    assert len(ws.appended) == 1
    assert "https://example.com/jobs/2" in ws.appended[0]


def test_dedup_ignores_tracking_params_on_existing_rows():
    ws = FakeWorksheet([SHEET_COLUMNS, make_job("https://example.com/jobs/1").to_row()])
    jobs = [make_job("https://example.com/jobs/1?utm_source=newsletter")]

    appended = SheetWriter(ws).append_new(jobs)

    assert appended == 0
    assert ws.appended == []


def test_dedup_within_incoming_batch():
    ws = FakeWorksheet([SHEET_COLUMNS])
    jobs = [
        make_job("https://example.com/jobs/9"),
        make_job("https://example.com/jobs/9/"),  # same after normalization
    ]
    appended = SheetWriter(ws).append_new(jobs)
    assert appended == 1


def test_existing_rows_never_modified():
    existing = make_job("https://example.com/jobs/1").to_row()
    existing[SHEET_COLUMNS.index("Status")] = "Applied"  # user edit
    ws = FakeWorksheet([SHEET_COLUMNS, existing])

    SheetWriter(ws).append_new([make_job("https://example.com/jobs/2")])

    # The pre-existing row (with its user-entered Status) is untouched.
    assert ws.values[1] == existing
    assert ws.values[1][SHEET_COLUMNS.index("Status")] == "Applied"

from src.models import Job, SHEET_COLUMNS


def make_job(**overrides):
    base = dict(
        source="remotive",
        title="Data Scientist",
        company="Acme",
        location="Remote",
        remote=True,
        url="https://example.com/jobs/123",
        posted_date="2026-06-01",
        salary="$120k",
        description_snippet="Do data science.",
        fetched_at="2026-06-26",
    )
    base.update(overrides)
    return Job(**base)


def test_to_row_matches_column_order():
    row = make_job().to_row()
    assert len(row) == len(SHEET_COLUMNS)
    by_col = dict(zip(SHEET_COLUMNS, row))
    assert by_col["Date Added"] == "2026-06-26"
    assert by_col["Source"] == "remotive"
    assert by_col["Title"] == "Data Scientist"
    assert by_col["Company"] == "Acme"
    assert by_col["Location"] == "Remote"
    assert by_col["Remote"] == "Yes"
    assert by_col["Salary"] == "$120k"
    assert by_col["Posted"] == "2026-06-01"
    assert by_col["URL"] == "https://example.com/jobs/123"
    # Status and Notes are user-owned — always written blank.
    assert by_col["Status"] == ""
    assert by_col["Notes"] == ""


def test_remote_renders_yes_no_or_blank():
    assert make_job(remote=True).to_row()[SHEET_COLUMNS.index("Remote")] == "Yes"
    assert make_job(remote=False).to_row()[SHEET_COLUMNS.index("Remote")] == "No"
    assert make_job(remote=None).to_row()[SHEET_COLUMNS.index("Remote")] == ""


def test_none_optional_fields_render_blank():
    job = make_job(salary=None, posted_date=None, description_snippet=None)
    by_col = dict(zip(SHEET_COLUMNS, job.to_row()))
    assert by_col["Salary"] == ""
    assert by_col["Posted"] == ""


def test_dedup_key_strips_tracking_params_and_trailing_slash():
    a = make_job(url="https://Example.com/jobs/123/")
    b = make_job(url="https://example.com/jobs/123?utm_source=x&ref=y")
    assert a.dedup_key == b.dedup_key


def test_dedup_key_keeps_meaningful_query_params():
    a = make_job(url="https://example.com/job?id=1")
    b = make_job(url="https://example.com/job?id=2")
    assert a.dedup_key != b.dedup_key

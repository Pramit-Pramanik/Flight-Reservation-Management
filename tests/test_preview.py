from flight_reservation.export_preview import export


def test_public_export_contains_data_but_never_reservation_forms(tmp_path):
    export(tmp_path)
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert page.count('class="flight-row"') == 9
    assert "Public preview" in page and "read-only" in page
    assert "static/demo.js" in page and "static/app.css" in page
    assert 'method="post"' not in page and "csrf_token" not in page

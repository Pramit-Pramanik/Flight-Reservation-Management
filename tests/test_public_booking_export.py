from flight_reservation.export_preview import export


def test_public_booking_ui_exports_browser_logic_without_backend_or_credentials(tmp_path):
    export(tmp_path)
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    admin = (tmp_path / "admin.html").read_text(encoding="utf-8")
    assert 'id="demo-booking-list"' in page and 'No real ticket or payment' in page
    assert "static/public-bookings.js" in page and "static/public-bookings.js" in admin
    assert (tmp_path / "static" / "public-bookings.js").is_file()
    assert 'method="post"' not in page and "csrf_token" not in page
    assert not (tmp_path / ".local").exists()

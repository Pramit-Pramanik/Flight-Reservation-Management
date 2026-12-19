from flight_reservation.export_preview import export


def test_public_export_contains_data_but_never_reservation_forms(tmp_path):
    export(tmp_path)
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert page.count('class="flight-row"') == 9
    assert "Demo bookings" in page and "this browser only" in page
    assert "static/demo.js" in page and "static/app.css" in page
    assert 'method="post"' not in page and "csrf_token" not in page

def test_public_motion_has_an_accessible_icon_and_packaged_script(tmp_path):
    export(tmp_path)
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert 'id="flight-motion" aria-label="Pause flight animation"' in page
    assert "data-pause" in page and "data-play" in page
    assert "static/flight-motion.js" in page
    assert (tmp_path / "static" / "flight-motion.js").is_file()

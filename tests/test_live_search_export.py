from flight_reservation.export_preview import export


def test_public_flight_search_is_separate_and_exports_no_provider_credentials(tmp_path):
    export(tmp_path)
    home = (tmp_path / "index.html").read_text(encoding="utf-8")
    search = (tmp_path / "live.html").read_text(encoding="utf-8")
    script = (tmp_path / "static" / "live-flights.js").read_text(encoding="utf-8")
    assert 'href="live.html"' in home
    assert "See fares on KAYAK" in search and "does not take payment" in search
    assert all(f'id="live-{field}"' in search for field in ("origin", "destination", "outbound", "return", "adults"))
    assert "https://www.kayak.co.in/flights/" in script
    assert "fetch(" not in script and "api-key" not in script

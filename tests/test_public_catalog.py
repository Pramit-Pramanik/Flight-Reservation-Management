import json

from flight_reservation.export_preview import export


def test_demo_catalog_and_admin_export_do_not_include_private_admin(tmp_path):
    export(tmp_path)
    catalog = json.loads((tmp_path / "static" / "catalog.json").read_text(encoding="utf-8"))
    assert len(catalog["flights"]) == 9
    assert len(catalog["airlines"]) == 3
    assert all(set(row) == {"id", "destination", "airline", "seats", "price"} for row in catalog["flights"])
    assert all(isinstance(row["price"], (int, float)) for row in catalog["flights"])
    admin = (tmp_path / "admin.html").read_text(encoding="utf-8")
    assert "flightdesk-demo" in admin
    assert "public-admin.js" in admin
    assert "csrf_token" not in admin
    main = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert 'href="admin.html"' in main and 'name="travelers"' in main
    assert 'method="post"' not in main

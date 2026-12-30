import pytest
import app


@pytest.mark.parametrize("query", ["from=2025-02-29", "to=20240101", "from=2026-03-02&to=2026-03-01&csv=1"])
def test_invalid_log_dates(query):
    with app.app.test_request_context("/api/logs?" + query):
        assert app.app.make_response(app.logs()).status_code == 400

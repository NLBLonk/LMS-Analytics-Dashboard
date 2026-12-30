import pytest
import app


@pytest.mark.parametrize("period", [7, 14, 30, 84])
def test_empty_calendar_keeps_chart_shape(period):
    result = app.history("empty", None, None, period)
    assert result["labels"] == []
    assert result["series"] == [[], [], [], []]

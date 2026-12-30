import pytest
from app import csv_cell


@pytest.mark.parametrize("value", ["  =1+1", "\titem", "\rtext", "\ntext", "+1", "-2", "@name", "＝1"])
def test_export_as_text(value):
    assert csv_cell(value) == "'" + value


@pytest.mark.parametrize("value", [-5, None, "Đã ghi danh", "", "2026-01-01"])
def test_plain_cell(value):
    assert csv_cell(value) == value

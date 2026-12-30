import pytest
from import_quiz_questions import layouts


@pytest.mark.parametrize("row", ["1,2", "1,2,3,4,5,6", "1,x,3,4,5,1,a,b,c,6", "1,2,3,4,5,x,a,b,c,6"])
def test_invalid_csv_reports_line_without_echoing_fields(tmp_path, row):
    path = tmp_path / "attempts.csv"
    path.write_text("header\n" + row, encoding="utf8")
    with pytest.raises(ValueError, match="dòng 2") as error:
        layouts(path)
    assert row not in str(error.value)

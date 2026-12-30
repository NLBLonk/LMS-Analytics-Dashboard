import csv

from import_names import full_name, matched_names


def test_match(tmp_path):
    data = tmp_path / "users.csv"
    with data.open("w", encoding="utf-8-sig", newline="") as f:
        f.write('"1","manual","0')
        writer = csv.writer(f, quoting=csv.QUOTE_ALL)
        for uid, login in [(3, "sv03"), (4, "other"), (5, "gv05"), (5, "gv05")]:
            writer.writerow([uid, "email", 0, 0, 1, login, "", "", "An", "Nguyễn Văn", 0, 0, 0, "", 0])
    assert matched_names(data, {3: "sv03", 4: "sv04", 5: "gv05"}) == {3: "Nguyễn Văn An"}
    assert full_name("  Trần   Thị ", "Bình") == "Trần Thị Bình"
    assert full_name("An", "") is None
    assert full_name("An", "abc@sample.edu") is None

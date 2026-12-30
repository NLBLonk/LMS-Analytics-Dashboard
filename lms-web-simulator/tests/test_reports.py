"""Check packaged reports without running desktop BI tools or contacting MariaDB."""
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

REPORTS = Path(__file__).resolve().parents[2] / "dashboards"
pytestmark = pytest.mark.skipif(
    not REPORTS.is_dir() and not (REPORTS.parent / ".github").is_dir(),
    reason="Standalone simulator checkout",
)
PAGES = [
    "Tổng quan", "Ghi danh", "Bài tập", "Quiz",
    "Điểm số", "Giảng viên", "Sinh viên", "Lớp học phần",
]


def test_power_bi_pages():
    with ZipFile(REPORTS / "LMS-PowerBI.pbix") as archive:
        assert archive.testzip() is None
        root = "Report/definition/pages"
        order = json.loads(archive.read(f"{root}/pages.json"))["pageOrder"]
        titles = [
            json.loads(archive.read(f"{root}/{key}/page.json"))["displayName"]
            for key in order
        ]
        assert titles == PAGES


def test_tableau_dashboards():
    with ZipFile(REPORTS / "LMS-Tableau.twbx") as archive:
        assert archive.testzip() is None
        workbooks = [name for name in archive.namelist() if name.endswith(".twb")]
        assert len(workbooks) == 1
        root = ElementTree.fromstring(archive.read(workbooks[0]))
        titles = [item.get("name") for item in root.findall("./dashboards/dashboard")]
        assert titles == [f"{i:02d} {title}" for i, title in enumerate(PAGES, 1)]

<div align="center">

# LMS Analytics Dashboard

### Learning Management System Analytics & Visualization

![Power BI](https://img.shields.io/badge/Power_BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![Tableau](https://img.shields.io/badge/Tableau-E97627?style=for-the-badge&logo=tableau&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-4479A1?style=for-the-badge&logo=mysql&logoColor=white)

</div>

[![LMS simulator tests](https://github.com/NLBLonk/LMS-Analytics-Dashboard/actions/workflows/simulator.yml/badge.svg?branch=main)](https://github.com/NLBLonk/LMS-Analytics-Dashboard/actions/workflows/simulator.yml)

## Explore the reports

[Read the eight-page dashboard guide](./docs/dashboard-guide.md) for indicator examples, interpretation tips and a worked example.

Both [Power BI](./dashboards/LMS-PowerBI.pbix) and [Tableau](./dashboards/LMS-Tableau.twbx) cover eight areas of LMS activity. Start with the system overview, then use the instructor, student and course section pages to examine individual records.

| Page | Analysis |
|---|---|
| 01 · Tổng quan | System activity and participation |
| 02 · Ghi danh | Enrollment across courses |
| 03 · Bài tập | Assignment submissions and deadlines |
| 04 · Quiz | Quiz attempts and results |
| 05 · Điểm số | Academic performance across courses |
| 06 · Giảng viên | Instructor activity |
| 07 · Sinh viên | Student activity and results |
| 08 · Lớp học phần | Enrollment and performance by course section |

### Check a report update

Before sharing reports or screenshots, follow the [data handling checklist](./docs/data-handling.md). From the repository root, run the following after installing the simulator dependencies.

```bash
cd lms-web-simulator
.venv/bin/python -m pytest -q tests/test_reports.py
```

On Windows, use `.venv\Scripts\python.exe -m pytest -q tests/test_reports.py` from the same directory. The tests verify archive integrity and the names and order of all eight pages in each workbook. Open both reports in their desktop apps to check filters, refresh connections and visual results.

## Data flow

```mermaid
flowchart LR
    A[Python and Flask simulator] -->|Demo mode| B[(SQLite sample data)]
    A -->|Database mode| C[(MariaDB)]
    C --> D[Power BI]
    C --> E[Tableau]
```

Demo mode uses synthetic data on your computer. It does not refresh the BI reports. To refresh a report, configure its database connection separately. Keep credentials in your local environment and remove student identifiers before sharing screenshots.

## Repository Structure

| Directory | Description |
|-----------|-------------|
| [dashboards](./dashboards) | Power BI and Tableau workbooks |
| [lms-web-simulator](./lms-web-simulator) | Web-based LMS simulation |
| [screenshots](./screenshots) | Reserved for dashboard previews |
| [docs](./docs) | Project documentation |

## Getting Started

### Power BI

1. Install Microsoft Power BI Desktop.
2. Open [LMS-PowerBI.pbix](./dashboards/LMS-PowerBI.pbix).
3. Configure the data source if required.

### Tableau

1. Install Tableau Desktop.
2. Open [LMS-Tableau.twbx](./dashboards/LMS-Tableau.twbx).
3. Explore the interactive dashboards.

### Run the demo on macOS

From the repository root, with Python 3.14 installed, run the following commands in Terminal.

```bash
cd lms-web-simulator
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
USE_MARIADB=false python -m pytest -q
./run-demo.sh
```

For subsequent runs, execute `./run-demo.sh` from `lms-web-simulator/`. The launcher binds to localhost and selects SQLite even when the project environment uses MariaDB. Use `APP_PORT=52844 ./run-demo.sh` if the default port is busy.

Open [the local demo](http://127.0.0.1:52843/) and press Ctrl+C in Terminal to stop it. The [CI workflow](./.github/workflows/simulator.yml) runs the SQLite tests on pull requests targeting main and pushes to main.

### Windows and database setup

Follow the [installation guide](./lms-web-simulator/README.md)
to configure and run the simulation environment.

## Contributors

| Name | GitHub |
|------|--------|
| Nguyễn Lê Bảo Long | [@NLBLonk](https://github.com/NLBLonk) |
| Phạm Thái Ngọc Duy | [@Ngocduy1310](https://github.com/Ngocduy1310) |
| Cil Ha Ly Gơs | — |

## Dashboard development

[Phạm Thái Ngọc Duy (PTND)](https://github.com/Ngocduy1310) and [Nguyễn Lê Bảo Long](https://github.com/NLBLonk) built the Power BI and Tableau dashboards together. Duy handled most of the dashboard development.

## Academic Information

**Faculty of Information Technology**
Dalat University, Vietnam
2026

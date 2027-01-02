# Reading the LMS dashboards

[Power BI workbook](../dashboards/LMS-PowerBI.pbix) · [Tableau workbook](../dashboards/LMS-Tableau.twbx) · [Setup](../README.md#getting-started)

Nguyễn Lê Bảo Long and [Phạm Thái Ngọc Duy (PTND)](https://github.com/Ngocduy1310) built the dashboards together. Duy did most of the dashboard development.

## Before comparing results

Open the same page in each workbook. In Tableau, set **Ngày chốt** (reporting cutoff). Check the date range, term, section and last data refresh in both tools before comparing numbers. Clear earlier selections between questions. The page names below match both reports. The specific indicator examples come from Tableau.

## Choose a page

| Page | What to check | How to interpret it |
| --- | --- | --- |
| 01 · Tổng quan | Compare active students, on-time submissions and completed quizzes. | When one trend falls, open the corresponding activity page to see which classes contributed. |
| 02 · Ghi danh | Compare enrollment records with distinct students and classes per student. | A student enrolled in several sections contributes several records. Check unstaffed classes separately. |
| 03 · Bài tập | Compare submission and on-time rates, then look at assignments with zero submissions. | Check the due date against the cutoff before treating an empty assignment as missed. |
| 04 · Quiz | Read attempts alongside completion, score distribution and seconds per question. | Check repeat attempts before interpreting a high attempt count as broad participation. |
| 05 · Điểm số | Inspect the score distribution and sections with many students below 5. | Check class size and pending grades before comparing sections. |
| 06 · Giảng viên | Compare pending quiz grading with students and sections per instructor. | Use workload and grading time together to identify where extra grading support may help. |
| 07 · Sinh viên | Review students missing at least three assignments, then check quiz activity and current grades. | Verify enrollment dates and missing records before contacting a student. Keep individual results private. |
| 08 · Lớp học phần | Compare enrolled sections, sections without activity and weekly submissions. | Check how the section uses the LMS before flagging it for cleanup. Some classes only distribute materials. |

## Example investigation

If on-time submissions fall on **Tổng quan**, open **Bài tập** and compare the overall submission rate with the on-time rate. If submissions remain steady, inspect **Trễ bao lâu** for late work. If both rates fall, check **Lớp học phần** for a drop in weekly submissions and **Ghi danh** for a change in enrollment. Record the cutoff, section and both rates so another analyst can repeat the comparison.

Before sharing an example, follow the [data handling checklist](data-handling.md).

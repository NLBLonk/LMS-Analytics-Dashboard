# Sharing LMS reports safely

Use synthetic records for demos. Keep original Moodle exports and database backups outside the checkout or in a local `private-data/` directory. Use `.env.example` for configuration keys and put secrets in `.env`.

Before committing, run `git diff --cached --name-only`. Check that a raw export is ignored with `git check-ignore -v private-data/dlu_quiz_attempts_cntt.csv`.

## Before publishing

- Check Power BI imported tables, hidden pages, filters and drill-through views for names, student IDs, emails and grades.
- Inspect Tableau extracts and packaged files as well as the visible dashboards. Remove stored credentials and private server addresses.
- Reopen a sanitized copy and check each page before taking screenshots. Review tooltips, labels and browser tabs too.

Ignore rules apply to untracked files only. If sensitive data was already committed, restrict access, notify the data owner and coordinate cleanup of earlier revisions. Rotate exposed credentials.

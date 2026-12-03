# Final Project: Test the CampusNotes App

You are hired to run a small penetration test on CampusNotes, a web app built
with weaknesses on purpose. Find the problems, prove them, and explain how to
fix them.

**Read [RULES.md](RULES.md) before you start.**

## Schedule (1 week)

- Day 1: start the app and finish task 1.
- Days 2 to 3: tasks 2 to 6. Take screenshots as you go.
- Days 4 to 5: write your fixes and report.
- Day 7: submit.

## Start the lab

You need Python 3.9 or newer. Replace `yourid` with your school user name.

    STUDENT_ID=yourid python3 app.py

On Windows PowerShell:

    $env:STUDENT_ID="yourid"; python app.py

With Docker instead: `STUDENT_ID=yourid docker compose up --build`

Then open http://127.0.0.1:8000. Restarting the app resets it.

## Your tasks

Each task hides a flag that looks like `FLAG{name_123abc}`. Flags are unique to
your student ID.

| # | Flag | Goal |
|---|------|------|
| 1 | recon | Find a page the site owner did not want listed. |
| 2 | sqli | Sign in as `admin` without knowing the password. |
| 3 | idor | Read a note that belongs to someone else. |
| 4 | cookie | Get into the staff area as a normal student. |
| 5 | traversal | Download a file outside the public folder. |
| 6 | (no flag) | Show that the search page runs your script (XSS). |

Treat this as a black-box test: attack through the browser first. You may use
browser developer tools, `curl`, or Burp Suite Community. **Do not read
`app.py` to find answers.** You may read it after task 6, to write your fixes.

## What to hand in

1. Your report, using [REPORT_TEMPLATE.md](REPORT_TEMPLATE.md), exported to PDF.
2. A 5 minute check-in where you repeat one finding your instructor picks.

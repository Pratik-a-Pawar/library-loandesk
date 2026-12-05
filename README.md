# Library LoanDesk

Flask web app for secure web development. Members request books and manage their own pending requests. Librarians then approve or reject them. All data is synthetic.

## Features & Security Objectives

Members request books and manage their own pending requests. Librarians review the queue and approve or reject them. Each security requirement below has tests you can run on their own.

| ID    | Objective                                              | Response when violated                 | Run its tests                             |
| ----- | ------------------------------------------------------ | -------------------------------------- | ----------------------------------------- |
| SR-01 | Signed-out visitors cannot reach loan pages            | 302 redirect to sign in                | `python -m pytest -q -k sr01`             |
| SR-02 | Members reach only their own requests                  | 404                                    | `python -m pytest -q -k sr02`             |
| SR-03 | Only librarians decide requests                        | 403                                    | `python -m pytest -q -k sr03`             |
| SR-04 | Every state-changing form needs a valid CSRF token     | 400                                    | `python -m pytest -q -k sr04`             |
| SR-05 | Loan notes are limited to 500 characters               | form error, nothing saved              | `python -m pytest -q -k sr05`             |
| SR-06 | Passwords are stored only as salted hashes             | stored value never equals the password | `python -m pytest -q -k sr06`             |
| SR-07 | Only pending requests can be edited or deleted         | 409, row unchanged                     | `python -m pytest -q -k sr07`             |
| SR-08 | Security-relevant actions are recorded in an audit log | event row written, no password stored  | `python -m pytest -q tests/test_audit.py` |

Full requirement wording and test evidence are in `docs/requirements.md`.

## Project Skeleton

Tracked files only. The `.env`, `.venv` and local database stay out of Git.

```text
library-loandesk/
  loandesk/
    __init__.py       app factory, routes and the seed-demo command
    extensions.py     shared Flask extensions
    forms.py          login, new request and note forms with length limits
    audit.py          record() writes one audit event for each action
    models.py         User, Book, Loan and AuditEvent tables
    security.py       Decorator that returns 403 unless the user has the given role
    seed.py           synthetic demo users and books
    templates/        Jinja pages for the catalogue, login, loans and review
    static/           style.css, basic page styling
  tests/              pytest suite, one file per area, plus conftest.py fixtures
  docs/               requirements.md and design.md
  .env.example        settings template with a placeholder key
  requirements.txt    runtime dependencies
  requirements-dev.txt  test and Bandit tools
```

## Setup

Tested on Windows 11 with PowerShell and Python 3.12. All data is synthetic.

1. Clone the repo and enter it.

```powershell
git clone https://github.com/Pratik-a-Pawar/library-loandesk.git
cd library-loandesk
```

2. Create a virtual environment and install the dependencies.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

3. Create your own `.env` from the template and set a real secret key.

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Paste the printed value after `SECRET_KEY=` in `.env`. Never commit this file.

4. Load the demo data and start the app.

```powershell
python -m flask --app loandesk seed-demo
python -m flask --app loandesk run
```

Open http://127.0.0.1:5000 in a browser.

If Windows Smart App Control blocks a SQLAlchemy `.pyd` file, rebuild it as pure Python, then retry step 4.

```powershell
$env:DISABLE_SQLALCHEMY_CEXT = "1"
python -m pip install --no-binary sqlalchemy --force-reinstall --no-deps SQLAlchemy==2.1.9
```

## Usage

Start the app (Setup, step 4) and open http://127.0.0.1:5000. Every demo account uses the password `Dummy-Pass-123`. It is fake and only meant for a local copy.

| Account       | Role      | What it can do                                                       |
| ------------- | --------- | -------------------------------------------------------------------- |
| `member_a`    | member    | Request a book, then edit or delete the request while it is pending. |
| `librarian_1` | librarian | Open the review queue and approve or reject pending requests.        |

Member flow:

1. Sign in at `/login`.
2. Open `/loans/new`, pick a book, add a note of up to 500 characters and submit.
3. Open `/loans` to see your requests. A pending request can be edited or deleted. Once a librarian decides it, it is locked.

Librarian flow:

1. Sign in as `librarian_1`.
2. Open `/review` and approve or reject a pending request.

A member who opens `/review` gets a 403 error. Signing out is a POST request with a CSRF token, so a link cannot sign you out.

## Security Improvements

Each row names a control, the weakness it closes and where to find it.

| Control                                      | Weakness it closes                                      | Where in the code                                                                                                                                      |
| -------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Sign-in required on loan pages               | Anonymous access to loan data                           | `@login_required` on the loan routes in `loandesk/__init__.py`                                                                                         |
| Ownership check on view, edit and delete     | One member reading or changing another member's request | `user_id=current_user.id` query filter, then `abort(404)` if no row matches, in `loan_detail`, `edit_loan` and `delete_loan` in `loandesk/__init__.py` |
| Role check on the review queue and decisions | A member acting as a librarian                          | `role_required` in `loandesk/security.py`, applied in `loandesk/__init__.py`                                                                           |
| CSRF token on every state-changing form      | Cross-site request forgery                              | `CSRFProtect` in `loandesk/extensions.py`                                                                                                              |
| 500-character limit on loan notes            | Oversized or malformed input                            | `LoanForm` and `NoteForm` in `loandesk/forms.py`                                                                                                       |
| Salted password hashes                       | Stolen passwords if the database leaks                  | `set_password` in `loandesk/models.py`                                                                                                                 |
| Status check before edit and delete          | Changing a request a librarian already decided          | `abort(409)` in `edit_loan` and `delete_loan` in `loandesk/__init__.py`                                                                                |
| Secret key kept in an untracked `.env`       | A secret leaking through Git                            | `.env.example`, `.gitignore` and the `SECRET_KEY` check in `create_app`                                                                                |
| Audit log of security-relevant actions       | Attacks or misuse leaving no trace                      | `record()` in `loandesk/audit.py`, called from the routes in `loandesk/__init__.py`; `AuditEvent` in `loandesk/models.py`                              |

## Testing & Findings

Tools: pytest 8.4.1 with the Flask test client, and Bandit 1.9.4 for static analysis. Both are in `requirements-dev.txt`.

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m bandit -r loandesk
```

Results on 5 Dec 2026: 82 tests passed. Bandit reported no open findings.

Findings:

- Bandit flagged the demo password in `loandesk/seed.py` as B105 (hardcoded password). It is a synthetic value for local demo accounts, so I accepted it with `# nosec B105` and a comment explaining why.
- A test showed that `/review` returned 403 to everyone, librarians included, because of how the decorators were stacked. I fixed it, and Bandit had not flagged it. This is why I use tests and static analysis together.

Limits: all data is synthetic, tests use an in-memory database and the Flask test client, and this is not a penetration test. Bandit reads code only, so it cannot find logic flaws. The audit log has no page in the app to read it, it lives in the same database as the loan data, and CSRF 400 errors and 409 conflicts are not logged.

## Contributions and References

What I designed and wrote:

- In docs/, the role table and security requirements SR-01 to SR-08 (requirements.md), and the Level 0 data flow diagram with its flow table (design.md).
- The code in loandesk/: the app factory and routes, the User, Book and Loan models, the forms, the role_required check, the seed command, the seven templates and one stylesheet.
- The 82 pytest tests in tests/, each tied to a requirement, and the triage of the one Bandit finding (B105 in seed.py, a synthetic demo password).
- This README, the test evidence and the screenshots.
- One decision I made myself: A couple of months ago, I borrowed a book from NCI Library, "'threat modeling' designing for security" and thought I can build an application around this real-life situation of mine.

Sources I used:

- 100 Days of Code: The Complete Python Pro Bootcamp, Dr. Angela Yu, Udemy (my own paid access).
- Apna College, Python full course (YouTube): https://www.youtube.com/watch?v=ERCMXc8x7mc
- CodeWithHarry, Python full course (YouTube): https://www.youtube.com/watch?v=UrsmFxEIp5k

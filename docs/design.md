# Library LoanDesk design

## Level 0 data flow diagram

```mermaid
flowchart LR
    subgraph B1["Trust boundary 1: the user's machine (untrusted)"]
        member["Member browser"]
        librarian["Librarian browser"]
    end
    flask("Flask app: routes, login, role and ownership checks")
    subgraph B2["Trust boundary 2: data at rest"]
        db[("SQLite: users, books, loans")]
    end
    member -- "F1: credentials, loan note, CSRF token" --> flask
    flask -- "F2: session cookie, pages, error messages" --> member
    librarian -- "F3: credentials, loan ID, decision, CSRF token" --> flask
    flask -- "F4: session cookie, review pages, decision result, error messages" --> librarian
    flask -- "F5: lookup IDs, loan notes, status updates" --> db
    db -- "F6: user, book and loan records, write results" --> flask
    style B1 stroke-dasharray: 5 5
    style B2 stroke-dasharray: 5 5
```

## Flows

| Flow | From to                    | Data                                                          | Crosses    | Guarded by                                                           |
| ---- | -------------------------- | ------------------------------------------------------------- | ---------- | -------------------------------------------------------------------- |
| F1   | Member browser to Flask    | credentials, loan note, CSRF token                            | Boundary 1 | SR-01, SR-04, SR-05                                                  |
| F2   | Flask to Member browser    | session cookie, pages, error messages                         | Boundary 1 | SR-02 for loan request data                                          |
| F3   | Librarian browser to Flask | credentials, loan ID, decision, CSRF token                    | Boundary 1 | SR-01, SR-03, SR-04                                                  |
| F4   | Flask to Librarian browser | session cookie, review pages, decision result, error messages | Boundary 1 | Librarian-only review access in the permissions table                |
| F5   | Flask to SQLite            | lookup IDs, loan notes, status updates                        | Boundary 2 | Parameterised queries and server-side permission checks              |
| F6   | SQLite to Flask            | user, book and loan records, write results                    | Boundary 2 | Queries scoped to the requested operation and the user's permissions |

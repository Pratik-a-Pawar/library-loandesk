# LoanDesk requirements

## Who can do what

| Action                      | Visitor (not logged in) | Member                    | Librarian             |
| --------------------------- | ----------------------- | ------------------------- | --------------------- |
| Log in                      | Allow                   | Allow                     | Allow                 |
| View the catalogue          | Allow                   | Allow                     | Allow                 |
| Request a book              | Deny                    | Allow                     | Deny                  |
| Read loan requests          | Deny                    | Own requests only         | Allow                 |
| Edit the note on a request  | Deny                    | Own pending requests only | Deny                  |
| Delete a request            | Deny                    | Own pending requests only | Deny                  |
| Approve or reject a request | Deny                    | Deny                      | Pending requests only |

Deny by default. Allow an action only when the table explicitly permits it and all listed conditions are met.

## Security requirements

Each requirement describes an outcome that can be checked with a pass or fail result.

| ID    | Category                 | Requirement                                                                                                                                                                 | How I will test it                                                                                                                                                                                                                                                                                                                                                         | Status  |
| ----- | ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| SR-01 | Login                    | The app shall redirect a signed-out visitor to the sign-in page with HTTP 302 when they open any loan-request page or submit any loan-request form with a valid CSRF token. | While signed out, open the loan request list, detail, new-request form and edit form. Expect HTTP 302 to the sign-in page each time. Still signed out, submit each loan-request form with a valid CSRF token from the same session. Expect HTTP 302 to the sign-in page for each submission and confirm that no loan record was created, changed or deleted.               | Planned |
| SR-02 | Ownership                | The app shall return HTTP 404 when a member tries to view, edit or delete another member's loan request.                                                                    | Sign in as member A. View member B's pending request, then submit an edit and a deletion separately using valid form tokens. Expect 404 each time. Re-read B's record and confirm it still exists with its original values.                                                                                                                                                | Planned |
| SR-03 | Librarian-only decisions | The app shall return HTTP 403 when a member submits an otherwise valid approval or rejection for a pending request.                                                         | As a member, try approving and rejecting your own pending request in separate tests. Use a valid form token each time. Expect 403 and confirm the stored status is still pending.                                                                                                                                                                                          | Planned |
| SR-04 | Form protection          | The app shall return HTTP 400 for any state-changing form submission with a missing or invalid CSRF token, including sign-in and sign-out.                                  | Test sign-in with valid credentials, sign-out while signed in, and each loan-changing form as an authorised user. For each form, omit the token once and submit an invalid token once. Expect HTTP 400 each time. Confirm failed sign-in leaves the visitor signed out, failed sign-out leaves the user signed in, and rejected loan forms leave stored records unchanged. | Planned |
| SR-05 | Input validation         | The server shall reject a create or edit submission if its loan note exceeds 500 characters.                                                                                | Submit an otherwise valid form with a 500-character note and confirm it saves. Repeat with 501 characters. Expect a note-field error and confirm no new record was created or existing note changed. Check both forms.                                                                                                                                                     | Planned |

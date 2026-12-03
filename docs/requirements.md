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

| ID    | Category                 | Requirement                                                                                                                                                                                                                      | How I will test it                                                                                                                                                                                                                                                                                                                                                         | Status   |
| ----- | ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| SR-01 | Login                    | The app shall redirect a signed-out visitor to the sign-in page with HTTP 302 when they open any loan-request page or submit any loan-request form with a valid CSRF token.                                                      | While signed out, open the loan request list, detail, new-request form and edit form. Expect HTTP 302 to the sign-in page each time. Still signed out, submit each loan-request form with a valid CSRF token from the same session. Expect HTTP 302 to the sign-in page for each submission and confirm that no loan record was created, changed or deleted.               | Verified |
| SR-02 | Ownership                | The app shall return HTTP 404 when a member tries to view, edit or delete another member's loan request.                                                                                                                         | Sign in as member A. View member B's pending request, then submit an edit and a deletion separately using valid form tokens. Expect 404 each time. Re-read B's record and confirm it still exists with its original values.                                                                                                                                                | Verified |
| SR-03 | Librarian-only decisions | The app shall return HTTP 403 when a member submits an otherwise valid approval or rejection for a pending request.                                                                                                              | As a member, try approving and rejecting your own pending request in separate tests. Use a valid form token each time. Expect 403 and confirm the stored status is still pending.                                                                                                                                                                                          | Verified |
| SR-04 | Form protection          | The app shall return HTTP 400 for any state-changing form submission with a missing or invalid CSRF token, including sign-in and sign-out.                                                                                       | Test sign-in with valid credentials, sign-out while signed in, and each loan-changing form as an authorised user. For each form, omit the token once and submit an invalid token once. Expect HTTP 400 each time. Confirm failed sign-in leaves the visitor signed out, failed sign-out leaves the user signed in, and rejected loan forms leave stored records unchanged. | Verified |
| SR-05 | Input validation         | The server shall reject a create or edit submission if its loan note exceeds 500 characters.                                                                                                                                     | Submit an otherwise valid form with a 500-character note and confirm it saves. Repeat with 501 characters. Expect a note-field error and confirm no new record was created or existing note changed. Check both forms.                                                                                                                                                     | Verified |
| SR-06 | Credential storage       | The app shall store every user password only as a salted hash and never as plain text.                                                                                                                                           | Create two dummy accounts with the same password. Read both stored password values from the database. Expect neither to equal the password, and expect the two stored values to differ from each other.                                                                                                                                                                    | Verified |
| SR-07 | Request lifecycle        | The app shall allow a member to edit the note on or delete their own loan request only while its status is `pending`. For an `approved` or `rejected` request, the app shall return HTTP 409 and leave the stored row unchanged. | As a member, edit the note on your own pending request and confirm the new note is saved. Then delete the request and confirm its row is removed. Attempt both actions on your own approved and rejected requests, using a valid CSRF token for each submission. Expect HTTP 409 for all four attempts and confirm both rows still exist with their original values.       | Verified |

### Test evidence (2 Dec 2026, `python -m pytest -q`: 76 passed)

- SR-01: test_sr01_signed_out_page_redirects_to_sign_in, test_sr01_signed_out_form_redirects_and_changes_nothing
- SR-02: test_sr02_other_members_request_is_hidden_with_valid_token
- SR-03: test_sr03_member_decision_is_forbidden_with_valid_token
- SR-04: test_sr04_login_with_bad_token_stays_signed_out, test_sr04_logout_with_bad_token_stays_signed_in, test_sr04_loan_form_with_bad_token_changes_nothing, test_sr04_new_loan_with_bad_token_creates_nothing
- SR-05: test_sr05_edit_note_length_boundary, test_sr05_edit_too_long_note_shows_field_error, test_sr05_new_note_length_boundary, test_sr05_new_too_long_note_shows_field_error
- SR-06: test_sr06_same_password_gives_different_stored_hashes
- SR-07: test_sr07_pending_request_can_be_edited, test_sr07_pending_request_can_be_deleted, test_sr07_decided_request_is_locked

Static scan: Bandit 1.9.4 on `loandesk`, no open findings. One accepted: B105, the synthetic demo password in `seed.py`.

Limits: tests use synthetic data, an in-memory database and the Flask test client. They are not a penetration test.

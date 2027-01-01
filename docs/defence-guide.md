# Independent practice and demonstration

The lecturer permits AI tools when preparing work, but independent assessment must be completed without AI. Use this sheet **before** the assessment, not during it.

## Demonstrate the application

1. Start the server using the README command.
2. Open the dashboard and create an example ticket: VPN error, Network, High, Open.
3. Edit it to In progress; filter by status and verify the row and counters.
4. Resolve it, refresh the page, then restart the server; verify the ticket still exists.
5. Open /docs and try GET /api/tickets. Return to the app and delete your demo ticket.

## Understand the implementation

- A frontend click sends an HTTP request with JSON. FastAPI checks the request and opens the SQLite database.
- POST creates a new row; GET reads it; PUT updates existing fields; DELETE removes it.
- SQLite stores data on disk. A browser refresh or server restart does not remove rows.
- A parameter placeholder `?` passes a value separately from SQL text, which prevents it from becoming executable SQL.
- FastAPI returns HTTP 422 when input violates its schema and 404 when an ID does not exist.
- The web client is responsible for presentation, search and counters; the database is the truth.
- The /docs page is generated from the Python route definitions and shows request/response data.

## Practice without AI

Try making each change, running the tests and showing the working result yourself.

1. Add a new category called Printer. Update the Python type, SQL schema (use a fresh test database), and HTML select.
2. Add a read endpoint returning a count of unresolved tickets. Use SQL COUNT(*) with an appropriate WHERE clause.
3. Change the UI default priority to Low and explain the difference between the browser default and backend validation.
4. Add a test proving a missing description returns 422.
5. Locate the cause of an incorrect filter or status using the browser network panel and API docs.

Keep the real submission database intact; use a separate temporary database for schema practice. If any change fails, read the traceback and revert the experimental change.

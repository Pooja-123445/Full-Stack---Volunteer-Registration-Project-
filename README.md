# Full-Stack Volunteer Registration Project

> Status update: a runnable local prototype now exists; the initial project-status note below records the state before this prototype was added.

## Project status

This repository is currently an empty starting point. Its name indicates a volunteer-registration project, but there is no application code, database setup, or documented feature list yet.

## Next steps

1. Define who will register and what information the registration process needs.
2. Decide whether the project needs volunteer profiles, opportunity listings, or an administrative view.
3. Select a frontend, backend, and data store, then add the implementation.
4. Document setup, privacy considerations for submitted data, tests, and deployment once they exist.

## Current working prototype

The repository now includes a small full-stack registration demo. A Python standard-library server validates form submissions, stores registrations in SQLite, prevents duplicate email addresses, and serves a local dashboard of registrations.

## Run locally

Requires Python 3.10 or newer. From the repository root:

```bash
python server.py
```

Open <http://127.0.0.1:8000>. Registration data is stored in `data/volunteers.sqlite3`; set `VOLUNTEER_DB_PATH` to use another local path.

## Tests and privacy

Run the backend tests with:

```bash
python -m unittest discover -s tests
```

The server binds to `127.0.0.1` and is a local demo, not a production deployment. It stores names and email addresses, so use test data and do not expose it to the public internet without adding authentication, consent, retention, and data-protection controls.

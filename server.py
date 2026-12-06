#!/usr/bin/env python3
"""Local-only volunteer registration demo using Python's standard library."""

import json
import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"
DATABASE_PATH = Path(os.environ.get("VOLUNTEER_DB_PATH", ROOT / "data" / "volunteers.sqlite3"))
MAX_BODY_BYTES = 8192
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_registration(payload):
    if not isinstance(payload, dict):
        raise ValueError("Submit a valid registration form.")

    name = payload.get("name")
    email = payload.get("email")
    interest = payload.get("interest")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
        raise ValueError("Name must contain between 1 and 80 characters.")
    if not isinstance(email, str) or len(email.strip()) > 254 or not EMAIL_PATTERN.fullmatch(email.strip()):
        raise ValueError("Enter a valid email address.")
    if not isinstance(interest, str) or not 1 <= len(interest.strip()) <= 500:
        raise ValueError("Tell us briefly how you would like to help (up to 500 characters).")

    return {
        "name": name.strip(),
        "email": email.strip().lower(),
        "interest": interest.strip(),
    }


def connect(database_path=DATABASE_PATH):
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=5)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def database(database_path=DATABASE_PATH):
    connection = connect(database_path)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize_database(database_path=DATABASE_PATH):
    with database(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS volunteers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                interest TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


def register_volunteer(payload, database_path=DATABASE_PATH, now=None):
    registration = validate_registration(payload)
    created_at = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    with database(database_path) as connection:
        cursor = connection.execute(
            "INSERT INTO volunteers (name, email, interest, created_at) VALUES (?, ?, ?, ?)",
            (registration["name"], registration["email"], registration["interest"], created_at),
        )
        return {
            "id": cursor.lastrowid,
            **registration,
            "created_at": created_at,
        }


def list_volunteers(database_path=DATABASE_PATH):
    with database(database_path) as connection:
        rows = connection.execute(
            "SELECT id, name, email, interest, created_at FROM volunteers ORDER BY id DESC"
        ).fetchall()
    return [dict(row) for row in rows]


class RequestHandler(BaseHTTPRequestHandler):
    server_version = "VolunteerDemo/1.0"

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            return self.send_json(200, {"status": "ok"})
        if path == "/api/volunteers":
            try:
                return self.send_json(200, {"volunteers": list_volunteers()})
            except sqlite3.Error:
                return self.send_json(500, {"error": "Could not load registrations."})

        filename = {"/": "index.html", "/styles.css": "styles.css", "/app.js": "app.js"}.get(path)
        if not filename:
            return self.send_json(404, {"error": "Not found."})
        file_path = WEB_ROOT / filename
        try:
            content = file_path.read_bytes()
        except OSError:
            return self.send_json(500, {"error": "The application file could not be loaded."})
        content_type = "text/html; charset=utf-8" if filename.endswith(".html") else (
            "text/javascript; charset=utf-8" if filename.endswith(".js") else "text/css; charset=utf-8"
        )
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        if urlparse(self.path).path != "/api/volunteers":
            return self.send_json(404, {"error": "Not found."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.send_json(400, {"error": "Invalid request size."})
        if length < 1 or length > MAX_BODY_BYTES:
            return self.send_json(413, {"error": "Request must be between 1 and 8192 bytes."})
        if "application/json" not in self.headers.get("Content-Type", "").lower():
            return self.send_json(415, {"error": "Send the form as JSON."})

        try:
            payload = json.loads(self.rfile.read(length))
            volunteer = register_volunteer(payload)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return self.send_json(400, {"error": "Request body must contain valid JSON."})
        except ValueError as error:
            return self.send_json(400, {"error": str(error)})
        except sqlite3.IntegrityError:
            return self.send_json(409, {"error": "That email address is already registered."})
        except sqlite3.Error:
            return self.send_json(500, {"error": "Could not save the registration."})
        return self.send_json(201, {"volunteer": volunteer})

    def log_message(self, format_string, *args):
        print(f"{self.address_string()} - {format_string % args}")


def main():
    initialize_database()
    server = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT", "8000"))), RequestHandler)
    print(f"Volunteer Registration is running at http://127.0.0.1:{server.server_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

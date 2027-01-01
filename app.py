"""A small REST API and browser client for a helpdesk ticket board."""
import os
import sqlite3
from pathlib import Path
from typing import Literal
from contextlib import contextmanager
from fastapi import FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

ROOT = Path(__file__).resolve().parent
Category = Literal["Network", "Accounts", "Hardware", "Software", "Other"]
Priority = Literal["Low", "Medium", "High"]
Status = Literal["Open", "In progress", "Resolved"]

class TicketInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=1000)
    category: Category = "Other"
    priority: Priority = "Medium"
    status: Status = "Open"

    @field_validator("title", "description", mode="before")
    @classmethod
    def clean_text(cls, value):
        return value.strip() if isinstance(value, str) else value

def create_app(database: str | Path | None = None) -> FastAPI:
    db_path = Path(database or os.getenv("HELPDESK_DB", str(ROOT / "tickets.db")))
    db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connection():
        conn = sqlite3.connect(db_path, timeout=5)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    with connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL CHECK(length(title) BETWEEN 1 AND 100),
                description TEXT NOT NULL CHECK(length(description) BETWEEN 1 AND 1000),
                category TEXT NOT NULL CHECK(category IN ('Network','Accounts','Hardware','Software','Other')),
                priority TEXT NOT NULL CHECK(priority IN ('Low','Medium','High')),
                status TEXT NOT NULL CHECK(status IN ('Open','In progress','Resolved')),
                created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
            )
        """)

    api = FastAPI(title="Helpdesk Ticket Manager", version="1.0.0")

    def get_existing(conn, ticket_id: int):
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Ticket not found")
        return dict(row)

    @api.get("/api/tickets")
    def list_tickets(status: Status | None = None):
        with connection() as conn:
            if status is None:
                rows = conn.execute("SELECT * FROM tickets ORDER BY id DESC")
            else:
                rows = conn.execute("SELECT * FROM tickets WHERE status = ? ORDER BY id DESC", (status,))
            return [dict(row) for row in rows]

    @api.get("/api/tickets/{ticket_id}")
    def read_ticket(ticket_id: int):
        with connection() as conn:
            return get_existing(conn, ticket_id)

    @api.post("/api/tickets", status_code=201)
    def create_ticket(ticket: TicketInput):
        with connection() as conn:
            cursor = conn.execute(
                "INSERT INTO tickets (title, description, category, priority, status) VALUES (?, ?, ?, ?, ?)",
                (ticket.title, ticket.description, ticket.category, ticket.priority, ticket.status),
            )
            return get_existing(conn, cursor.lastrowid)

    @api.put("/api/tickets/{ticket_id}")
    def update_ticket(ticket_id: int, ticket: TicketInput):
        with connection() as conn:
            get_existing(conn, ticket_id)
            conn.execute(
                "UPDATE tickets SET title=?, description=?, category=?, priority=?, status=? WHERE id=?",
                (ticket.title, ticket.description, ticket.category, ticket.priority, ticket.status, ticket_id),
            )
            return get_existing(conn, ticket_id)

    @api.delete("/api/tickets/{ticket_id}", status_code=204)
    def delete_ticket(ticket_id: int):
        with connection() as conn:
            get_existing(conn, ticket_id)
            conn.execute("DELETE FROM tickets WHERE id=?", (ticket_id,))
        return Response(status_code=204)

    @api.get("/", include_in_schema=False)
    def index():
        return FileResponse(ROOT / "static" / "index.html")

    api.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
    return api

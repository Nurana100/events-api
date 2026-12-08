import datetime
import sqlite3

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr, Field

app = FastAPI()


def connect():
    conn = sqlite3.connect("events.db", timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def find_event(conn, event_id):
    return conn.execute(
        """
        SELECT e.*, (SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.id) AS registered
        FROM events e WHERE e.id = ?
        """,
        (event_id,),
    ).fetchone()


conn = connect()
conn.executescript(
    """
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        date TEXT NOT NULL,
        capacity INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS registrations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        UNIQUE (event_id, email)
    );
    """
)
conn.close()


class EventIn(BaseModel):
    name: str = Field(min_length=1)
    date: datetime.date
    capacity: int = Field(gt=0)


class RegistrationIn(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr


@app.post("/events", status_code=201)
def create_event(event: EventIn):
    conn = connect()
    try:
        cur = conn.execute(
            "INSERT INTO events (name, date, capacity) VALUES (?, ?, ?)",
            (event.name, str(event.date), event.capacity),
        )
        return {
            "id": cur.lastrowid,
            "name": event.name,
            "date": str(event.date),
            "capacity": event.capacity,
        }
    finally:
        conn.close()


@app.post("/events/{event_id}/registrations", status_code=201)
def register(event_id: int, person: RegistrationIn):
    email = person.email.lower()
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        event = find_event(conn, event_id)
        if event is None:
            raise HTTPException(404, "Event not found")
        if event["registered"] >= event["capacity"]:
            raise HTTPException(409, "Event is full")
        try:
            conn.execute(
                "INSERT INTO registrations (event_id, name, email) VALUES (?, ?, ?)",
                (event_id, person.name, email),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Email already registered for this event")
        conn.execute("COMMIT")
        return {"event_id": event_id, "name": person.name, "email": email}
    finally:
        conn.close()


@app.get("/events/{event_id}")
def get_event(event_id: int):
    conn = connect()
    try:
        event = find_event(conn, event_id)
    finally:
        conn.close()
    if event is None:
        raise HTTPException(404, "Event not found")
    return {
        "id": event["id"],
        "name": event["name"],
        "date": event["date"],
        "capacity": event["capacity"],
        "registered": event["registered"],
        "remaining": event["capacity"] - event["registered"],
    }
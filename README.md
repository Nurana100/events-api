# Events API

REST API for managing events and attendee registrations. Built with Python, FastAPI and SQLite. It enforces event capacity, prevents duplicate registrations, and stays correct under concurrent requests.

## Run

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

The API runs at http://127.0.0.1:8000. The database file `events.db` is created automatically.
Interactive API docs are available at http://127.0.0.1:8000/docs.

## Endpoints

### POST /events

```
curl -X POST http://127.0.0.1:8000/events -H "Content-Type: application/json" -d '{"name":"Python Meetup","date":"2026-12-20","capacity":50}'
```

Response (201):

```
{"id":1,"name":"Python Meetup","date":"2026-12-20","capacity":50}
```

### POST /events/{id}/registrations

```
curl -X POST http://127.0.0.1:8000/events/1/registrations -H "Content-Type: application/json" -d '{"name":"Ali","email":"ali@example.com"}'
```

Response (201):

```
{"event_id":1,"name":"Ali","email":"ali@example.com"}
```

Errors: 404 event not found, 409 event is full, 409 email already registered, 422 invalid input.

### GET /events/{id}

```
curl http://127.0.0.1:8000/events/1
```

Response (200):

```
{"id":1,"name":"Python Meetup","date":"2026-12-20","capacity":50,"registered":1,"remaining":49}
```

Error: 404 event not found.

## Questions

**1. What happens if two people try to take the last spot at the same time?**

Without any protection, both requests could check the event at the same moment, both see one free spot, and both get registered, so the event would be overbooked. To avoid this, my code starts the registration with `BEGIN IMMEDIATE`, which locks the database for writing before it checks the capacity. The second request has to wait until the first one is finished, and then it sees that the event is full and gets a 409 error. There is also a UNIQUE rule on (event_id, email) in the database, so the same email can't get in twice even if two identical requests arrive together.

**2. What problem would appear with 100,000 people registering within one minute?**

The first problem would be the database, because SQLite lets only one request write at a time. That is about 1,700 registrations per second all waiting in line for the same lock, so many of them would be slow or fail with "database is locked" errors. I would switch to PostgreSQL and keep a counter on the event, updated with one atomic statement like `UPDATE events SET registered = registered + 1 WHERE id = ? AND registered < capacity`, so the database itself never lets the number go over the capacity. I would also put a queue (for example Redis) in front so the requests are handled in order, add rate limiting, and run several copies of the API behind a load balancer.

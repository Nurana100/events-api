\# Events API



A simple REST API for event registration, built with Python, FastAPI and SQLite.



\## Run



```

python -m venv venv

venv\\Scripts\\activate

pip install -r requirements.txt

uvicorn main:app --reload

```



The API runs at http://127.0.0.1:8000. The database file `events.db` is created automatically.



\## Endpoints



\### POST /events



```

curl -X POST http://127.0.0.1:8000/events -H "Content-Type: application/json" -d '{"name":"Python Meetup","date":"2026-12-20","capacity":50}'

```



Response (201):



```

{"id":1,"name":"Python Meetup","date":"2026-12-20","capacity":50}

```



\### POST /events/{id}/registrations



```

curl -X POST http://127.0.0.1:8000/events/1/registrations -H "Content-Type: application/json" -d '{"name":"Ali","email":"ali@example.com"}'

```



Response (201):



```

{"event\_id":1,"name":"Ali","email":"ali@example.com"}

```



Errors: 404 event not found, 409 event is full, 409 email already registered, 422 invalid input.



\### GET /events/{id}



```

curl http://127.0.0.1:8000/events/1

```



Response (200):



```

{"id":1,"name":"Python Meetup","date":"2026-12-20","capacity":50,"registered":1,"remaining":49}

```



Error: 404 event not found.



\## Questions



\*\*1. What happens if two people try to take the last spot at the same time?\*\*



Without protection, both requests could read "1 spot left" and both insert, so the event would be overbooked. In my code, the registration starts with `BEGIN IMMEDIATE`, which takes the database write lock before the capacity check. The second request waits until the first one finishes, then sees the event is full and gets a 409. A UNIQUE constraint on (event\_id, email) also prevents duplicate emails even if two identical requests arrive at once.



\*\*2. What problem would appear with 100,000 people registering within one minute?\*\*



The first bottleneck would be the database. SQLite allows only one writer at a time, so about 1,700 requests per second would queue up and time out. I would move to PostgreSQL and make the capacity check a single atomic statement, such as `UPDATE events SET registered = registered + 1 WHERE id = ? AND registered < capacity`. I would also put a queue (for example Redis) in front so requests are processed in order, add rate limiting, and run several API instances behind a load balancer.


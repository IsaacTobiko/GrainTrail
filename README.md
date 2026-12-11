# GrainTrail

Follow your grain from the border to the buyer.

GrainTrail is a deal tracker for maize brokers and buyers at the Kenya and Tanzania border. Brokers log each deal, add trucks to it, and track every load from the border to the buyer. Built with FastAPI and Next.js.

## Why it exists

At border yards, maize moves fast and on trust. A load stopped over moisture, missing papers or overloading can wipe out a broker's whole margin. Buyers wait for hours without knowing where their truck is. GrainTrail gives every deal one shared record that all sides can trust.

## Status

Work in progress. It runs locally and is not hosted.

Built:

- One phone number flow for login and sign up, with limits on code requests and wrong guesses
- Roles: broker, buyer, seller, transporter
- Deals with stages: negotiating, agreed, in transit, delivered, paid, cancelled
- Brokers add a seller or buyer to a deal by phone number
- Loads (trucks) on a deal, with the status flow ordered, loading, weighed, cleared, in transit, delivered, closed, and a driver assigned by phone number
- Stopped loads with a reason and estimated cost
- An audit log of logins, sign ups, deal changes and load changes, with a history route for the broker
- A broker dashboard, a transporter dashboard and a deal page
- Screens that fit phones, laptops and big screens
- Automated tests for auth, deals, loads, settings, rate limits, input security and the audit log
- Docker Compose setup
- A daily security check script

## Tech stack

| Layer    | Tools                                     |
| -------- | ----------------------------------------- |
| Frontend | Next.js, TypeScript, Tailwind CSS         |
| Backend  | FastAPI, SQLAlchemy, Alembic, Pydantic    |
| Data     | PostgreSQL                                |
| Auth     | Phone number OTP, JWT in httpOnly cookies |
| Tooling  | Docker Compose, pytest                    |

## Architecture

```
Next.js  ->  FastAPI  ->  PostgreSQL
```

## What's simulated

- SMS codes print in the server log. No real text messages are sent.

## Security

Login:

- Login and sign up share one flow. Every number gets the same answer, so nobody can check which numbers have accounts.
- OTP limits: 3 codes per number per 10 minutes, and 5 wrong guesses per code
- Per IP limits: 10 code requests and 20 code checks per minute (kept in memory)
- Registering does not log the user in
- The sign up token lasts 10 minutes and cannot be used as a login token
- A strict script policy runs in report only mode, so we can see what a stricter policy would block before we enforce it

Sessions:

- Short lived JWTs (30 minutes) in httpOnly cookies
- The cookie is `SameSite=Lax`, so other sites cannot post with it
- The cookie `Secure` flag is off by default for localhost. Set `COOKIE_SECURE=true` over HTTPS.

Input and output:

- No raw SQL. All queries use SQLAlchemy with bound values.
- Pydantic validation on all input
- Input rules: fixed maize types, plate number format, no angle brackets in names or stop reasons
- Security headers on the API and the web app (CSP, no framing, no content sniffing)
- CORS allows only the web app address

Access and secrets:

- Role checks on deals and loads
- Audit log: who did what and when. Entries are only added, never edited or deleted by the API.
- `SECRET_KEY` must be at least 32 characters. The app will not start with a shorter key.
- Docker will not start without a `SECRET_KEY`. There is no default.
- Secrets kept in environment files, never committed

## Project structure

```
backend/    FastAPI app, models, routers, tests
frontend/   Next.js app
scripts/    Daily security check
docs/       Design documents
```

Full design: [docs/DESIGN.md](docs/DESIGN.md)

## Run locally

You need Python 3.12 or newer, Node.js 20 or newer, and PostgreSQL 16 or newer.

Create the database:

```bash
sudo -u postgres psql -c "CREATE USER graintrail WITH PASSWORD 'graintrail';"
sudo -u postgres psql -c "CREATE DATABASE graintrail OWNER graintrail;"
```

Backend:

```bash
git clone git@github.com:IsaacTobiko/GrainTrail.git
cd GrainTrail/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env`. The `SECRET_KEY` must be at least 32 characters. Make one with `python3 -c "import secrets; print(secrets.token_hex(32))"`.

```
DATABASE_URL=postgresql+psycopg://graintrail:graintrail@localhost:5432/graintrail
SECRET_KEY=paste-your-key-here
```

Then run the migrations and start the API:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

Frontend, in a second terminal:

```bash
cd frontend
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
npm install
npm run dev
```

The app runs on http://localhost:3000 and the API docs on http://localhost:8000/docs.

Login codes are not sent as SMS yet. They print in the terminal where the API runs.

## Run with Docker

```bash
git clone git@github.com:IsaacTobiko/GrainTrail.git
cd GrainTrail
echo "SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')" > .env
docker compose up --build
```

The `.env` file in the project root holds the key for Docker. It is ignored by git.

The app runs on http://localhost:3000 and the API docs on http://localhost:8000/docs. Login codes print in the `api` service logs. Stop everything with `docker compose down`.

## Tests

Tests use a separate database:

```bash
sudo -u postgres psql -c "CREATE DATABASE graintrail_test OWNER graintrail;"
cd backend
source .venv/bin/activate
pytest -q
```

## Security check

Run the daily check from the project root:

```bash
./scripts/security-check.sh
```

It scans the Python and Node packages for known holes, looks for secret files in git, and runs the tests.

## Author

Isaac Tobiko
[GitHub](https://github.com/IsaacTobiko) | [LinkedIn](https://linkedin.com/in/isaactobiko/)

## License

All rights reserved.
